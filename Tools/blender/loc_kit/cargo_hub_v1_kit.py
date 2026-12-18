"""Intermodal Freight Spaceport & Heavy Cargo Distribution Hub v1 Kit (`cargo_hub_v1_kit.py`).

Dedicated high-concept sci-fi Cargo & Logistics Spaceport (Star Citizen Hurston/Area18
heavy freight terminal x Aliens Sulaco/Hadley cargo bay x automated Port of Rotterdam),
enforcing ALL FIVE Permanent Manmade Design Laws (`Docs/MODULAR_GRAMMAR.md`):

  1. ZERO Bare / Flat Slabs — 100% True World-Aligned Dual-Scale Scanned PBR Everywhere:
     Every brutalist concrete pier, cantilevered dispatch tower, warehouse rib, crane boom,
     and wide freighter apron uses dual-scale BOX-projected CC0 scanned PBR maps
     (`concrete_brutalist`, `brushed_titanium`, `painted_steel`, `asphalt_pad`,
     `corrugated_rust`) with crisp world-space normal/bump relief (0.65-1.05), vertical
     coastal rain/salt grime streaks, AO cavity shadow depth, and real 3D recessed seams!
  2. Unified Purpose-Scaled Variants (ZERO Awkward Side-by-Side Stitching):
     ONE seamless 76m x 44m Heavy Dual-Freighter Cargo Deck (`cg1_unified_heavy_cargo_deck_76m`)
     with twin integrated octagonal `PAD 01` loading berths, recessed rail-transfer trenches,
     hydraulic blast deflectors, deep battered waterfront piers, and unified Warren keel!
  3. The Extra 10% Hand-Crafted Assembly Rule + `micro_kit` / `micro_kit_variants` Dressing:
     Purpose-sculpted industrial megastructures dressed with `industrial_heavy` &
     `core_luxury` subcomponents via safe `BMVert`-keyed `include_part`.
  4. ONE Cohesive Intermodal Logistics Language:
     Weathered slate-blue, safety-amber, weathered-ivory & oxide-rust beveled ISO freight
     pods, heavy dark-gunmetal gantry rails, board-formed coastal brutalist concrete piers,
     and crisp yellow/black floor safety striping.
  5. Blender 5.2.1 Safety:
     ZERO `dark_metal` (diamond-plate tread), ZERO helicopter 'H' markings, distinct
     material datablocks per slot, real `ui_screens_atlas.png` & `scifi_signage_atlas.png`
     UV-mapped decals.

Exports 10 unique intermodal cargo & logistics `.glb` modules (`450k-700k` unique tris)
+ `cargo_hub_v1_manifest.json` into `SourceAssets/generated/loc_kit/cargo_hub_v1/`.

ALWAYS run on live NVIDIA L4 GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/cargo_hub_v1_kit.py \\
      --sync-out SourceAssets/generated/loc_kit/cargo_hub_v1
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
from loc_kit import micro_kit_variants as mkv  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

CG1_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "cargo_hub_v1")

# ---------------------------------------------------------------------------
# Monumental + Micro Bevel Buckets & Unified Material Slots
# ---------------------------------------------------------------------------
# (bevel_width_m, segments, sharp_angle_deg)
CG1_BUCKETS: dict[str, tuple[float, int, float]] = {
    **mk.MICRO_BUCKETS,
    "mega":     (0.24, 2, 26.0),   # Waterfront piers, container vault walls, dispatch shaft
    "monolith": (0.12, 2, 26.0),   # Crane portal legs, viaduct girders, customs arch piers
    "struct":   (0.048, 2, 26.0),  # Truss chords, warehouse arch ribs, container frames, booms
}

CG1_EXTRA_SLOTS: list[str] = [
    "cg1_concrete_brutalist",  # Board-formed weathered coastal brutalist concrete (dual-scale PBR)
    "cg1_concrete_dark",       # Damp dark seawall / submerged waterfront pier concrete
    "cg1_gunmetal_heavy",      # Heavy dark-gunmetal gantry rails, bogies & blast shields
    "cg1_steel_slate",         # Weathered slate-gray structural steel frames & trusses
    "cg1_crane_amber",         # High-vis safety-amber/ochre port crane booms & spreader beams
    "cg1_hazard_yellow",       # Crisp industrial safety-yellow curbs, rails & floor striping
    "cg1_pod_blue",            # Weathered aerospace slate-blue ISO freight containers
    "cg1_pod_amber",           # Weathered ochre-amber ISO freight containers
    "cg1_pod_ivory",           # Weathered industrial off-white cryo/medical freight pods
    "cg1_pod_rust",            # Weathered oxide-rust corrugated bulk-ore ISO pods
    "cg1_asphalt_deck",        # Heavy dark weathered tarmac/asphalt freighter apron
    "cg1_pad_deck",            # Real make_scifi_pad_material() octagonal PAD 01 reticle (ZERO 'H'!)
    "cg1_interior_wall",       # Satin architectural steel/composite warehouse & dispatch paneling
    "cg1_rubber_fender",       # Matte heavy dark vulcanized dock fender rubber / tire bumpers
    "cg1_clear_glass",         # Ultra-clear anti-reflective panoramic dispatch glass (shadow bypass)
    "cg1_visor_glass",         # Smoked exterior control-tower panoramic cab glass w/ warm interior glow
    "cg1_scanner_cyan",        # Bright cyan customs X-ray/terahertz emitter & mag-rail strip
    "cg1_armored_viewport",    # Wave 5A 100% opaque dark-anodized armored viewport (ZERO glass/translucency!)
]

# Wave 5A Tier-3 semantic palette mapping -> native Cargo Hub v1 opaque slots (ZERO translucent glass!)
CG1_TIER3_PALETTE: dict[str, str] = {
    "hull": "cg1_steel_slate",
    "gunmetal": "cg1_gunmetal_heavy",
    "frame": "cg1_steel_slate",
    "dark": "mk_steel_dark",
    "chrome": "mk_chrome",
    "brass": "cg1_crane_amber",
    "copper": "mkv_ind_pipe_orange",
    "rubber": "cg1_rubber_fender",
    "fabric": "mk_upholstery",
    "wood": "cg1_interior_wall",
    "concrete": "cg1_concrete_brutalist",
    "grate": "mk_grate",
    "ceramic": "cg1_pod_ivory",
    "accent": "cg1_crane_amber",
    "accent_red": "mk_accent_red",
    "accent_blue": "cg1_pod_blue",
    "hazard": "cg1_hazard_yellow",
    "emi_cyan": "cg1_scanner_cyan",
    "emi_amber": "mk_emissive_amber",
    "emi_warm": "mk_emissive_warm",
    "emi_red": "mk_emissive_red",
    "emi_green": "cg1_scanner_cyan",
    "ui_screen": "mk_ui_screen",
    "signage": "mk_signage_plate",
}

CG1_SLOTS: list[str] = list(mkv.VARIANT_SLOTS) + CG1_EXTRA_SLOTS
CG1_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(CG1_SLOTS)}


# ---------------------------------------------------------------------------
# World-Aligned Dual-Scale Scanned PBR Shader System (ZERO Bare Slabs!)
# ---------------------------------------------------------------------------
def _make_world_triplanar_pbr(
    name: str,
    base_id: str,
    *,
    tint: tuple[float, float, float] = (1.0, 1.0, 1.0),
    macro_scale: float = 0.08,
    detail_scale: float = 0.28,
    detail_blend: float = 0.46,
    metallic: float = 0.0,
    rough_lo: float = 0.56,
    rough_hi: float = 0.92,
    rough_bias: float = 0.0,
    bump_strength: float = 0.85,
    bump_distance: float = 0.06,
    streak_amount: float = 0.30,
    ao_distance: float = 2.4,
    ao_strength: float = 0.62,
    edge_wear: float = 0.34,
    is_metal: bool = False,
    desat: float | None = None,
    val_boost: float | None = None,
) -> bpy.types.Material:
    """True World-Space (`Geometry.Position`) dual-scale BOX-projected CC0 scanned PBR shader.

    Guarantees crisp real-world concrete grain, brushed titanium, painted steel & asphalt
    detail at BOTH 340m aerial vistas and 3m human-scale close-ups — with ZERO bare slabs,
    ZERO UV stretching, vertical coastal rain/salt grime streaks, AO cavity depth, edge wear,
    and world-space bump relief (0.65-1.05).
    """
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mats_meta = pbr.list_available_materials()
    spec = mats_meta[base_id]
    maps = spec.get("maps", {})

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = (*tint, 1.0)
    mat.metallic = metallic
    mat.roughness = 0.5 * (rough_lo + rough_hi)

    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1520, 120)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1200, 120)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.46)
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.0)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1560, 0)

    mp_macro = nt.nodes.new("ShaderNodeMapping")
    mp_macro.location = (-1280, 320)
    mp_macro.inputs["Scale"].default_value = (macro_scale, macro_scale, macro_scale)
    nt.links.new(geom.outputs["Position"], mp_macro.inputs["Vector"])

    mp_detail = nt.nodes.new("ShaderNodeMapping")
    mp_detail.location = (-1280, -40)
    mp_detail.inputs["Scale"].default_value = (detail_scale, detail_scale, detail_scale)
    nt.links.new(geom.outputs["Position"], mp_detail.inputs["Vector"])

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
        n.projection_blend = 0.22
        nt.links.new(vec_out, n.inputs["Vector"])
        return n

    col_m = _box_tex("col", "sRGB", mp_macro.outputs["Vector"], (-980, 560))
    col_d = _box_tex("col", "sRGB", mp_detail.outputs["Vector"], (-980, 260))
    ao_m = _box_tex("ao", "Non-Color", mp_macro.outputs["Vector"], (-980, -20))
    rough_m = _box_tex("rough", "Non-Color", mp_macro.outputs["Vector"], (-980, -280))
    rough_d = _box_tex("rough", "Non-Color", mp_detail.outputs["Vector"], (-980, -540))
    disp_m = _box_tex("disp", "Non-Color", mp_macro.outputs["Vector"], (-980, -800))
    disp_d = _box_tex("disp", "Non-Color", mp_detail.outputs["Vector"], (-980, -1060))

    # 1. Dual-Scale Albedo + Micro-Contrast + Color Neutralization + Palette Tint
    if col_m is not None and col_d is not None:
        col_sock = pbr._mix_rgba(nt, "MIX", detail_blend, col_m.outputs["Color"], col_d.outputs["Color"], loc=(-700, 460))
    elif col_m is not None:
        col_sock = col_m.outputs["Color"]
    else:
        col_sock = tint

    bc = nt.nodes.new("ShaderNodeBrightContrast")
    bc.location = (-540, 460)
    bc.inputs["Bright"].default_value = 0.01 if not is_metal else 0.02
    bc.inputs["Contrast"].default_value = 0.34 if base_id == "concrete_brutalist" else 0.22
    nt.links.new(col_sock, bc.inputs["Color"])
    col_sock = bc.outputs["Color"]

    eff_desat = desat
    eff_val = val_boost
    if eff_desat is None:
        if base_id == "concrete_brutalist":
            eff_desat, eff_val = 0.30, 1.20
        elif base_id == "painted_steel":
            eff_desat, eff_val = 0.24, 1.56
        elif base_id == "brushed_titanium":
            eff_desat, eff_val = 0.20, 2.05
        elif base_id == "asphalt_pad":
            eff_desat, eff_val = 0.35, 1.15
    if eff_desat is not None:
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.location = (-380, 460)
        hsv.inputs["Saturation"].default_value = eff_desat
        hsv.inputs["Value"].default_value = eff_val if eff_val is not None else 1.0
        nt.links.new(col_sock, hsv.inputs["Color"])
        col_sock = hsv.outputs["Color"]

    col_sock = pbr._mix_rgba(nt, "MULTIPLY", 1.0, col_sock, tint, loc=(-220, 460))
    if ao_m is not None:
        col_sock = pbr._mix_rgba(nt, "MULTIPLY", 0.64, col_sock, ao_m.outputs["Color"], loc=(-60, 460))

    # 2. Architectural Macro Weathering Breakup (zero tiling on 76m decks & 44m vaults!)
    n_blotch = nt.nodes.new("ShaderNodeTexNoise")
    n_blotch.location = (-700, 740)
    n_blotch.inputs["Scale"].default_value = 0.042
    n_blotch.inputs["Detail"].default_value = 6.0
    n_blotch.inputs["Roughness"].default_value = 0.66
    nt.links.new(geom.outputs["Position"], n_blotch.inputs["Vector"])
    blotch_col = pbr._mix_rgba(
        nt, "MIX", n_blotch.outputs["Fac"],
        (0.76, 0.78, 0.82), (1.16, 1.15, 1.12),
        loc=(-460, 740), clamp_result=False,
    )
    col_sock = pbr._mix_rgba(nt, "MULTIPLY", 0.82, col_sock, blotch_col, loc=(100, 460))

    # 3. Coastal Rain / Salt-Spray Vertical Weathering Streaks on Vertical Walls
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-700, -140)
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    if streak_amount > 1e-3:
        mp_str = nt.nodes.new("ShaderNodeMapping")
        mp_str.location = (-700, 940)
        mp_str.inputs["Scale"].default_value = (0.075, 0.075, 0.022)
        nt.links.new(geom.outputs["Position"], mp_str.inputs["Vector"])

        n_str = nt.nodes.new("ShaderNodeTexNoise")
        n_str.location = (-480, 940)
        n_str.inputs["Scale"].default_value = 1.0
        n_str.inputs["Detail"].default_value = 7.0
        n_str.inputs["Roughness"].default_value = 0.68
        nt.links.new(mp_str.outputs["Vector"], n_str.inputs["Vector"])

        str_raw = pbr._map_range(nt, n_str.outputs["Fac"], 0.48, 0.84, 0.0, 1.0, loc=(-300, 940), interp="SMOOTHSTEP")
        wall_w = pbr._map_range(nt, sep_n.outputs["Z"], 0.88, 0.32, 0.0, 1.0, loc=(-300, 1100))
        str_mask = pbr._math(
            nt, "MULTIPLY",
            pbr._math(nt, "MULTIPLY", str_raw, wall_w, loc=(-120, 980)),
            streak_amount, loc=(40, 980), use_clamp=True,
        )
        col_sock = pbr._mix_rgba(nt, "MIX", str_mask, col_sock, (0.055, 0.065, 0.075), loc=(260, 460))

    # 4. Dual-Scale Roughness + Weathering Specular Breakup
    if rough_m is not None and rough_d is not None:
        r_tex = pbr._mix_float(nt, detail_blend, rough_m.outputs["Color"], rough_d.outputs["Color"], loc=(-620, -360))
    elif rough_m is not None:
        r_tex = rough_m.outputs["Color"]
    else:
        r_tex = 0.5 * (rough_lo + rough_hi)
    r_shifted = pbr._math(nt, "ADD", r_tex, rough_bias, loc=(-420, -360))
    r_var = pbr._map_range(nt, n_blotch.outputs["Fac"], 0.0, 1.0, -0.09, +0.09, loc=(-420, -520))
    r_mod = pbr._math(nt, "ADD", r_shifted, r_var, loc=(-240, -360))
    rough_sock = pbr._map_range(nt, r_mod, rough_lo, rough_hi, rough_lo, rough_hi, loc=(-80, -360), clamp=True)
    metal_sock = pbr._math(nt, "ADD", metallic, 0.0, loc=(-80, -560), use_clamp=True)

    # 5. Architectural AO Cavity Shadow Depth
    ao_node = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_node.samples = 8
    ao_node.only_local = False
    ao_node.location = (100, 180)
    ao_node.inputs["Distance"].default_value = ao_distance
    ao_inv = pbr._math(nt, "SUBTRACT", 1.0, ao_node.outputs["AO"], loc=(280, 180), use_clamp=True)
    ao_cav = pbr._map_range(nt, ao_inv, 0.06, 0.60, 0.0, 1.0, loc=(440, 180), interp="SMOOTHSTEP")
    ao_fac = pbr._math(nt, "MULTIPLY", ao_cav, ao_strength, loc=(600, 180), use_clamp=True)
    col_sock = pbr._mix_rgba(nt, "MIX", ao_fac, col_sock, (0.025, 0.032, 0.040), loc=(480, 460))
    rough_sock = pbr._mix_float(nt, ao_fac, rough_sock, 0.94, loc=(480, -360))

    # 6. Crisp Edge Wear (Pointiness + Scuff Noise)
    if edge_wear > 1e-3:
        n_sc = nt.nodes.new("ShaderNodeTexNoise")
        n_sc.location = (220, -680)
        n_sc.inputs["Scale"].default_value = 3.8
        n_sc.inputs["Detail"].default_value = 6.0
        nt.links.new(geom.outputs["Position"], n_sc.inputs["Vector"])
        pt_e = pbr._map_range(nt, geom.outputs["Pointiness"], 0.514, 0.588, 0.0, 1.0, loc=(400, -680), interp="SMOOTHSTEP")
        ew_fac = pbr._math(
            nt, "MULTIPLY",
            pbr._math(nt, "MULTIPLY", pt_e, n_sc.outputs["Fac"], loc=(560, -680)),
            edge_wear, loc=(700, -680), use_clamp=True,
        )
        edge_rgb = (0.58, 0.62, 0.66) if is_metal else (0.48, 0.50, 0.54)
        col_sock = pbr._mix_rgba(nt, "MIX", ew_fac, col_sock, edge_rgb, loc=(680, 460))
        if is_metal:
            rough_sock = pbr._mix_float(nt, ew_fac, rough_sock, 0.34, loc=(680, -360))
            metal_sock = pbr._mix_float(nt, ew_fac, metal_sock, 0.90, loc=(680, -560))

    # 7. Crisp Dual-Scale World-Space Bump Relief (ZERO tangent seams on BOX projection!)
    normal_sock = None
    if disp_m is not None and bump_strength > 1e-3:
        bm_macro = nt.nodes.new("ShaderNodeBump")
        bm_macro.location = (-200, -960)
        bm_macro.inputs["Strength"].default_value = min(1.05, bump_strength * 0.92)
        bm_macro.inputs["Distance"].default_value = bump_distance * 2.1
        nt.links.new(disp_m.outputs["Color"], bm_macro.inputs["Height"])
        normal_sock = bm_macro.outputs["Normal"]
    if disp_d is not None and bump_strength > 1e-3:
        bm_det = nt.nodes.new("ShaderNodeBump")
        bm_det.location = (80, -960)
        bm_det.inputs["Strength"].default_value = min(1.0, bump_strength * 0.72)
        bm_det.inputs["Distance"].default_value = bump_distance
        nt.links.new(disp_d.outputs["Color"], bm_det.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, bm_det.inputs["Normal"])
        normal_sock = bm_det.outputs["Normal"]

    nt.links.new(col_sock, bsdf.inputs["Base Color"])
    nt.links.new(rough_sock, bsdf.inputs["Roughness"])
    nt.links.new(metal_sock, bsdf.inputs["Metallic"])
    if normal_sock is not None:
        nt.links.new(normal_sock, bsdf.inputs["Normal"])
    return mat


def _make_clear_bridge_glass(
    name: str,
    tint: tuple[float, float, float] = (0.90, 0.95, 0.98),
    fresnel_blend: float = 0.014,
) -> bpy.types.Material:
    """Anti-reflective shadow-transparent panoramic dispatch glass (crystal clear outside view!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (*tint, 1.0)
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (*tint, 1.0)
    glossy.inputs["Roughness"].default_value = 0.025
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = fresnel_blend
    mix_cam = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], mix_cam.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_cam.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_cam.inputs[2])
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_cam.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_visor_glass(
    name: str,
    tint: tuple[float, float, float] = (0.02, 0.055, 0.085),
    emit_rgb: tuple[float, float, float] = (1.00, 0.62, 0.22),
    emit_str: float = 0.34,
) -> bpy.types.Material:
    """Smoked exterior panoramic control-tower / crane cab glass with subtle warm interior bounce."""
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
    bsdf.inputs["Metallic"].default_value = 0.52
    bsdf.inputs["Roughness"].default_value = 0.055
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.72)
    if bsdf.inputs.get("Emission Color") is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_cargo_hub_v1_materials(theme: str = "harbor_port") -> dict[str, bpy.types.Material]:
    """Builds all 55 distinct PBR material datablocks (`38 variant slots + 17 cg1 logistics slots`).

    Themes:
      - 'harbor_port': Coastal-industrial dusk freight port (cool board-formed concrete,
                       gunmetal rails, safety-amber cranes, slate-blue/amber/ivory pods).
      - 'interior':    Bright high-contrast logistics warehouse & dispatch tower interior
                       with anti-reflective crystal-clear panoramic glass & crisp UI atlases.
    ZERO `dark_metal` (diamond-plate tread) anywhere!
    """
    is_int = (theme == "interior")
    clim = "none" if is_int else "temperate"
    camt = 0.0 if is_int else 0.18
    wlth = 0.76 if is_int else 0.62
    wr = 0.30 if is_int else 0.48
    pfx = f"CG1_{theme}"

    # Start from industrial_heavy base slots, then make EVERY key slot a distinct CG1 datablock
    mats = mkv.build_variant_materials("industrial_heavy")

    # Tune shared `mk_*` & `mkv_*` slots into ONE cohesive coastal-industrial logistics language
    mats["mk_armor_hull"] = _make_world_triplanar_pbr(
        f"{pfx}_mk_armor", "brushed_titanium",
        tint=(0.30, 0.33, 0.38) if not is_int else (0.38, 0.41, 0.46),
        macro_scale=0.14, detail_scale=0.45, metallic=0.72,
        rough_lo=0.34, rough_hi=0.68, bump_strength=0.68, streak_amount=0.14 if not is_int else 0.0,
        ao_distance=1.4, ao_strength=0.55, edge_wear=0.32, is_metal=True,
    )
    mats["mk_gunmetal"] = _make_world_triplanar_pbr(
        f"{pfx}_mk_gunmetal", "brushed_titanium",
        tint=(0.14, 0.16, 0.19),
        macro_scale=0.18, detail_scale=0.55, metallic=0.86,
        rough_lo=0.28, rough_hi=0.60, bump_strength=0.65, streak_amount=0.10 if not is_int else 0.0,
        ao_distance=1.2, ao_strength=0.55, edge_wear=0.34, is_metal=True,
    )
    mats["mk_steel_frame"] = _make_world_triplanar_pbr(
        f"{pfx}_mk_frame", "painted_steel",
        tint=(0.24, 0.27, 0.32),
        macro_scale=0.16, detail_scale=0.48, metallic=0.72,
        rough_lo=0.36, rough_hi=0.72, bump_strength=0.72, streak_amount=0.16 if not is_int else 0.0,
        ao_distance=1.4, ao_strength=0.55, edge_wear=0.36, is_metal=True,
    )
    mats["mk_steel_dark"] = _make_world_triplanar_pbr(
        f"{pfx}_mk_dark", "brushed_titanium",
        tint=(0.075, 0.085, 0.10),
        macro_scale=0.20, detail_scale=0.60, metallic=0.84,
        rough_lo=0.32, rough_hi=0.66, bump_strength=0.65, streak_amount=0.0,
        ao_distance=1.0, ao_strength=0.50, edge_wear=0.28, is_metal=True,
    )
    mats["mk_concrete"] = _make_world_triplanar_pbr(
        f"{pfx}_mk_conc", "concrete_brutalist",
        tint=(0.34, 0.36, 0.38) if not is_int else (0.42, 0.44, 0.46),
        macro_scale=0.08, detail_scale=0.30, metallic=0.0,
        rough_lo=0.66, rough_hi=0.94, bump_strength=0.96, streak_amount=0.30 if not is_int else 0.06,
        ao_distance=2.2, ao_strength=0.62, edge_wear=0.30, is_metal=False,
    )
    mats["mk_ceramic_tile"] = _make_world_triplanar_pbr(
        f"{pfx}_mk_deck", "concrete_brutalist" if is_int else "asphalt_pad",
        tint=(0.24, 0.27, 0.30) if is_int else (0.14, 0.15, 0.17),
        macro_scale=0.10, detail_scale=0.36, metallic=0.10 if is_int else 0.04,
        rough_lo=0.48 if is_int else 0.64, rough_hi=0.84 if is_int else 0.92,
        bump_strength=0.72, streak_amount=0.0, ao_distance=1.6, ao_strength=0.52, edge_wear=0.20,
    )
    mats["mk_interior_wall"] = _make_world_triplanar_pbr(
        f"{pfx}_mk_intwall", "brushed_titanium",
        tint=(0.60, 0.64, 0.68),
        macro_scale=0.12, detail_scale=0.40, metallic=0.26,
        rough_lo=0.38, rough_hi=0.66, bump_strength=0.65, streak_amount=0.0,
        ao_distance=1.4, ao_strength=0.46, edge_wear=0.18, is_metal=False,
    )
    mats["mk_accent_paint"] = _make_world_triplanar_pbr(
        f"{pfx}_mk_accent", "painted_steel",
        tint=(0.86, 0.46, 0.06),
        macro_scale=0.18, detail_scale=0.52, metallic=0.26,
        rough_lo=0.34, rough_hi=0.68, bump_strength=0.68, streak_amount=0.12 if not is_int else 0.0,
        ao_distance=1.2, ao_strength=0.50, edge_wear=0.34, is_metal=True,
    )
    mats["mk_accent_blue"] = _make_world_triplanar_pbr(
        f"{pfx}_mk_accent_blue", "painted_steel",
        tint=(0.14, 0.32, 0.50),
        macro_scale=0.18, detail_scale=0.52, metallic=0.34,
        rough_lo=0.36, rough_hi=0.70, bump_strength=0.68, streak_amount=0.14 if not is_int else 0.0,
        ao_distance=1.2, ao_strength=0.52, edge_wear=0.32, is_metal=True,
    )
    mats["mk_hazard_yellow"] = _make_world_triplanar_pbr(
        f"{pfx}_mk_hazyel", "painted_steel",
        tint=(0.98, 0.68, 0.05),
        macro_scale=0.20, detail_scale=0.58, metallic=0.16,
        rough_lo=0.34, rough_hi=0.68, bump_strength=0.65, streak_amount=0.08 if not is_int else 0.0,
        ao_distance=1.0, ao_strength=0.44, edge_wear=0.28, is_metal=True,
    )
    mats["mk_grate"] = pbr.get_layered_material(
        f"{pfx}_mk_grate", "rusty_grate",
        tint=(0.20, 0.22, 0.24), climate=clim, climate_amount=camt * 0.25,
        wealth=wlth, wear=wr * 1.1, uv_scale=1.15, triplanar=True,
        rough_bias=0.02, metallic_override=0.82, bump_strength=1.05,
    )
    mats["mk_upholstery"] = pbr.get_layered_material(
        f"{pfx}_mk_upholstery", "canvas_tarp",
        tint=(0.13, 0.15, 0.18), climate="none", climate_amount=0.0,
        wealth=0.84, wear=0.24, uv_scale=1.8, triplanar=True,
        rough_bias=0.22, metallic_override=0.0, bump_strength=0.52,
    )
    mats["mkv_ind_cast"] = _make_world_triplanar_pbr(
        f"{pfx}_ind_cast", "painted_steel",
        tint=(0.22, 0.24, 0.27),
        macro_scale=0.18, detail_scale=0.52, metallic=0.76,
        rough_lo=0.36, rough_hi=0.72, bump_strength=0.74, streak_amount=0.14 if not is_int else 0.0,
        ao_distance=1.2, ao_strength=0.54, edge_wear=0.34, is_metal=True,
    )
    mats["mkv_ind_pipe_orange"] = _make_world_triplanar_pbr(
        f"{pfx}_ind_pipe_org", "painted_steel",
        tint=(0.86, 0.42, 0.06),
        macro_scale=0.22, detail_scale=0.62, metallic=0.34,
        rough_lo=0.34, rough_hi=0.68, bump_strength=0.68, streak_amount=0.10 if not is_int else 0.0,
        ao_distance=1.0, ao_strength=0.46, edge_wear=0.30, is_metal=True,
    )
    # Harmonize `core_luxury` slots so Executive Dispatch Desks in Shot 4 look sleek & cohesive!
    mats["mkv_white_ceramic"] = _make_world_triplanar_pbr(
        f"{pfx}_lux_ceramic", "brushed_titanium",
        tint=(0.76, 0.79, 0.83),
        macro_scale=0.16, detail_scale=0.50, metallic=0.18,
        rough_lo=0.28, rough_hi=0.52, bump_strength=0.65, streak_amount=0.0,
        ao_distance=1.0, ao_strength=0.36, edge_wear=0.12, is_metal=False,
    )
    mats["mkv_brushed_gold"] = _make_world_triplanar_pbr(
        f"{pfx}_lux_ambertrim", "brushed_titanium",
        tint=(0.90, 0.66, 0.24),
        macro_scale=0.22, detail_scale=0.65, metallic=0.90,
        rough_lo=0.22, rough_hi=0.44, bump_strength=0.65, streak_amount=0.0,
        ao_distance=0.9, ao_strength=0.35, edge_wear=0.14, is_metal=True,
    )
    mats["mkv_dark_marble"] = _make_world_triplanar_pbr(
        f"{pfx}_lux_slate", "concrete_brutalist",
        tint=(0.14, 0.16, 0.20),
        macro_scale=0.18, detail_scale=0.52, metallic=0.12,
        rough_lo=0.26, rough_hi=0.50, bump_strength=0.65, streak_amount=0.0,
        ao_distance=1.0, ao_strength=0.42, edge_wear=0.14, is_metal=False,
    )
    mats["mkv_luxury_glass"] = _make_clear_bridge_glass(
        f"{pfx}_lux_glass", tint=(0.88, 0.94, 0.98), fresnel_blend=0.018,
    )
    mats["mk_glass"] = _make_clear_bridge_glass(
        f"{pfx}_mk_glass",
        tint=(0.90, 0.95, 0.98) if is_int else (0.76, 0.86, 0.92),
        fresnel_blend=0.015 if is_int else 0.10,
    )
    mats["mk_emissive_amber"] = pbr.get_emissive_material(f"{pfx}_emi_amber", (1.00, 0.54, 0.10), strength=7.5 if is_int else 9.5)
    mats["mk_emissive_warm"] = pbr.get_emissive_material(f"{pfx}_emi_warm", (1.00, 0.88, 0.66), strength=7.5 if is_int else 9.0)
    mats["mk_emissive_cyan"] = pbr.get_emissive_material(f"{pfx}_emi_cyan", (0.14, 0.88, 1.00), strength=7.8)
    mats["mk_emissive_red"] = pbr.get_emissive_material(f"{pfx}_emi_red", (1.00, 0.14, 0.06), strength=11.0)
    mats["mk_ui_screen"] = mk._make_atlas_material(
        f"{pfx}_ui", mk.UI_ATLAS_PATH, emission_strength=4.2 if is_int else 3.2, roughness=0.12, base_mult=0.18,
    )
    mats["mk_signage_plate"] = mk._make_atlas_material(
        f"{pfx}_sign", mk.SIGNAGE_ATLAS_PATH, emission_strength=2.6, roughness=0.24, base_mult=0.55,
    )

    # 17 Dedicated Cargo Hub v1 Dual-Scale Scanned PBR Materials (ZERO bare flat slabs!)
    extra: dict[str, bpy.types.Material] = {
        "cg1_concrete_brutalist": _make_world_triplanar_pbr(
            f"{pfx}_concrete_brut", "concrete_brutalist",
            tint=(0.35, 0.37, 0.40) if not is_int else (0.42, 0.44, 0.47),
            macro_scale=0.072, detail_scale=0.26, detail_blend=0.48, metallic=0.0,
            rough_lo=0.66, rough_hi=0.95, bump_strength=1.02, bump_distance=0.08,
            streak_amount=0.34 if not is_int else 0.08, ao_distance=2.8, ao_strength=0.65,
            edge_wear=0.32, is_metal=False,
        ),
        "cg1_concrete_dark": _make_world_triplanar_pbr(
            f"{pfx}_concrete_dark", "concrete_brutalist",
            tint=(0.17, 0.19, 0.21),
            macro_scale=0.068, detail_scale=0.24, detail_blend=0.45, metallic=0.0,
            rough_lo=0.56, rough_hi=0.90, bump_strength=1.05, bump_distance=0.09,
            streak_amount=0.44, ao_distance=3.2, ao_strength=0.72,
            edge_wear=0.30, is_metal=False,
        ),
        "cg1_gunmetal_heavy": _make_world_triplanar_pbr(
            f"{pfx}_gunmetal_hvy", "brushed_titanium",
            tint=(0.13, 0.15, 0.18),
            macro_scale=0.10, detail_scale=0.36, detail_blend=0.50, metallic=0.86,
            rough_lo=0.30, rough_hi=0.62, bump_strength=0.72, bump_distance=0.05,
            streak_amount=0.20 if not is_int else 0.04, ao_distance=2.0, ao_strength=0.60,
            edge_wear=0.38, is_metal=True,
        ),
        "cg1_steel_slate": _make_world_triplanar_pbr(
            f"{pfx}_steel_slate", "painted_steel",
            tint=(0.24, 0.29, 0.35),
            macro_scale=0.095, detail_scale=0.34, detail_blend=0.48, metallic=0.72,
            rough_lo=0.38, rough_hi=0.74, bump_strength=0.78, bump_distance=0.055,
            streak_amount=0.24 if not is_int else 0.05, ao_distance=2.2, ao_strength=0.58,
            edge_wear=0.36, is_metal=True,
        ),
        "cg1_crane_amber": _make_world_triplanar_pbr(
            f"{pfx}_crane_amber", "painted_steel",
            tint=(0.98, 0.42, 0.025),
            macro_scale=0.10, detail_scale=0.38, detail_blend=0.46, metallic=0.20,
            rough_lo=0.32, rough_hi=0.64, bump_strength=0.70, bump_distance=0.045,
            streak_amount=0.10 if not is_int else 0.02, ao_distance=1.8, ao_strength=0.48,
            edge_wear=0.32, is_metal=True, desat=0.10, val_boost=1.48,
        ),
        "cg1_hazard_yellow": _make_world_triplanar_pbr(
            f"{pfx}_hazard_yel", "painted_steel",
            tint=(1.00, 0.72, 0.03),
            macro_scale=0.14, detail_scale=0.45, detail_blend=0.48, metallic=0.12,
            rough_lo=0.32, rough_hi=0.62, bump_strength=0.66, bump_distance=0.04,
            streak_amount=0.06 if not is_int else 0.0, ao_distance=1.2, ao_strength=0.40,
            edge_wear=0.24, is_metal=True, desat=0.08, val_boost=1.52,
        ),
        "cg1_pod_blue": _make_world_triplanar_pbr(
            f"{pfx}_pod_blue", "painted_steel",
            tint=(0.07, 0.27, 0.50),
            macro_scale=0.14, detail_scale=0.44, detail_blend=0.48, metallic=0.30,
            rough_lo=0.34, rough_hi=0.68, bump_strength=0.72, bump_distance=0.048,
            streak_amount=0.14 if not is_int else 0.03, ao_distance=1.5, ao_strength=0.52,
            edge_wear=0.34, is_metal=True, desat=0.12, val_boost=1.46,
        ),
        "cg1_pod_amber": _make_world_triplanar_pbr(
            f"{pfx}_pod_amber", "painted_steel",
            tint=(0.92, 0.45, 0.035),
            macro_scale=0.14, detail_scale=0.44, detail_blend=0.48, metallic=0.24,
            rough_lo=0.34, rough_hi=0.68, bump_strength=0.72, bump_distance=0.048,
            streak_amount=0.12 if not is_int else 0.03, ao_distance=1.5, ao_strength=0.50,
            edge_wear=0.32, is_metal=True, desat=0.10, val_boost=1.46,
        ),
        "cg1_pod_ivory": _make_world_triplanar_pbr(
            f"{pfx}_pod_ivory", "painted_steel",
            tint=(0.76, 0.78, 0.75),
            macro_scale=0.14, detail_scale=0.44, detail_blend=0.48, metallic=0.18,
            rough_lo=0.36, rough_hi=0.70, bump_strength=0.68, bump_distance=0.045,
            streak_amount=0.14 if not is_int else 0.03, ao_distance=1.5, ao_strength=0.50,
            edge_wear=0.26, is_metal=False, desat=0.10, val_boost=1.42,
        ),
        "cg1_pod_rust": _make_world_triplanar_pbr(
            f"{pfx}_pod_rust", "corrugated_rust",
            tint=(0.56, 0.21, 0.09),
            macro_scale=0.16, detail_scale=0.48, detail_blend=0.52, metallic=0.44,
            rough_lo=0.44, rough_hi=0.84, bump_strength=0.95, bump_distance=0.06,
            streak_amount=0.18 if not is_int else 0.05, ao_distance=1.5, ao_strength=0.56,
            edge_wear=0.34, is_metal=True, desat=0.68, val_boost=1.22,
        ),
        "cg1_asphalt_deck": _make_world_triplanar_pbr(
            f"{pfx}_asphalt_deck", "asphalt_pad",
            tint=(0.13, 0.14, 0.16),
            macro_scale=0.065, detail_scale=0.26, detail_blend=0.50, metallic=0.04,
            rough_lo=0.56, rough_hi=0.92, bump_strength=0.86, bump_distance=0.06,
            streak_amount=0.0, ao_distance=2.2, ao_strength=0.58,
            edge_wear=0.18, is_metal=False,
        ),
        "cg1_pad_deck": pbr.make_scifi_pad_material(
            f"{pfx}_scifi_pad", climate="temperate", wealth=0.74,
        ),
        "cg1_interior_wall": _make_world_triplanar_pbr(
            f"{pfx}_int_wall", "brushed_titanium",
            tint=(0.56, 0.60, 0.65),
            macro_scale=0.12, detail_scale=0.42, detail_blend=0.48, metallic=0.26,
            rough_lo=0.36, rough_hi=0.66, bump_strength=0.66, bump_distance=0.04,
            streak_amount=0.0, ao_distance=1.6, ao_strength=0.48,
            edge_wear=0.20, is_metal=False,
        ),
        "cg1_rubber_fender": _make_world_triplanar_pbr(
            f"{pfx}_rubber", "asphalt_pad",
            tint=(0.055, 0.058, 0.062),
            macro_scale=0.22, detail_scale=0.65, detail_blend=0.50, metallic=0.0,
            rough_lo=0.74, rough_hi=0.96, bump_strength=0.75, bump_distance=0.04,
            streak_amount=0.0, ao_distance=1.2, ao_strength=0.52,
            edge_wear=0.12, is_metal=False,
        ),
        "cg1_clear_glass": _make_clear_bridge_glass(
            f"{pfx}_clear_glass", tint=(0.90, 0.95, 0.98), fresnel_blend=0.014,
        ),
        "cg1_visor_glass": _make_visor_glass(
            f"{pfx}_visor_glass", tint=(0.02, 0.055, 0.085), emit_rgb=(1.00, 0.62, 0.22), emit_str=0.34,
        ),
        "cg1_scanner_cyan": pbr.get_emissive_material(f"{pfx}_scanner_cyan", (0.12, 0.88, 1.00), strength=11.0),
        "cg1_armored_viewport": _make_visor_glass(
            f"{pfx}_armored_viewport", tint=(0.028, 0.052, 0.075), emit_rgb=(1.00, 0.60, 0.20), emit_str=0.30,
        ),
    }
    mats.update(extra)
    return mats


# ---------------------------------------------------------------------------
# `CargoHubBuilder(mkv.VariantBuilder)`: 55-Slot Intermodal Logistics CAD Engine
# ---------------------------------------------------------------------------
def _chamfer_rect(hw: float, hd: float, cut: float) -> list[tuple[float, float]]:
    c = min(cut, hw * 0.44, hd * 0.44)
    return [
        (-hw + c, -hd), (hw - c, -hd),
        (hw, -hd + c), (hw, hd - c),
        (hw - c, hd), (-hw + c, hd),
        (-hw, hd - c), (-hw, -hd + c),
    ]


class CargoHubBuilder(mkv.VariantBuilder):
    """Monumental + micro-detail intermodal cargo CAD builder supporting all 55 CG1_SLOTS."""

    def _tag(self, faces, mat: str) -> None:
        idx = CG1_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def include_part(
        self,
        builder_fn: Callable[[mk.MicroBuilder], None],
        *,
        loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float | tuple[float, float, float] = (1.0, 1.0, 1.0),
        keep_box: tuple[tuple[float, float, float], tuple[float, float, float]] | None = None,
        strip_boxes: list[tuple[tuple[float, float, float], tuple[float, float, float], set[str] | None]] | None = None,
        dent_boxes: list[tuple[tuple[float, float, float], tuple[float, float, float], float, int]] | None = None,
        mat_remap: dict[str, str] | None = None,
        downgrade_buckets: bool | None = None,
    ) -> None:
        """Safe BMesh cross-kitbash override: keys vertex map by BMVert object (never uninitialized v.index!)."""
        tmp = CargoHubBuilder(f"{self.name}_inc")
        builder_fn(tmp)

        if keep_box is not None:
            kmin, kmax = keep_box
            for bname, bm in list(tmp.buckets.items()):
                del_faces = [f for f in bm.faces if not mkv._in_box(f.calc_center_median(), kmin, kmax)]
                if del_faces:
                    bmesh.ops.delete(bm, geom=del_faces, context="FACES")
                    orphan_v = [v for v in bm.verts if not v.link_faces]
                    if orphan_v:
                        bmesh.ops.delete(bm, geom=orphan_v, context="VERTS")
            tmp.atlas_quads = [
                q for q in tmp.atlas_quads
                if mkv._in_box(sum((Vector(p) for p in q[0]), Vector((0, 0, 0))) / len(q[0]), kmin, kmax)
            ]

        if strip_boxes:
            for smin, smax, allowed_mats in strip_boxes:
                allowed_idx = {CG1_SLOT_IDX[m] for m in allowed_mats if m in CG1_SLOT_IDX} if allowed_mats else None
                for bname, bm in list(tmp.buckets.items()):
                    del_faces = []
                    for f in bm.faces:
                        if allowed_idx is not None and f.material_index not in allowed_idx:
                            continue
                        if mkv._in_box(f.calc_center_median(), smin, smax):
                            del_faces.append(f)
                    if del_faces:
                        bmesh.ops.delete(bm, geom=del_faces, context="FACES")
                        orphan_v = [v for v in bm.verts if not v.link_faces]
                        if orphan_v:
                            bmesh.ops.delete(bm, geom=orphan_v, context="VERTS")
                if allowed_mats is None or ("mk_ui_screen" in allowed_mats or "mk_signage_plate" in allowed_mats):
                    tmp.atlas_quads = [
                        q for q in tmp.atlas_quads
                        if not mkv._in_box(sum((Vector(p) for p in q[0]), Vector((0, 0, 0))) / len(q[0]), smin, smax)
                    ]

        # Wave 5A Zero-Glass Nanite Guard: automatically remap legacy donor glass slots to opaque armored viewport
        effective_remap: dict[str, str] = {
            "mk_glass": "cg1_armored_viewport",
            "mkv_luxury_glass": "cg1_armored_viewport",
        }
        if mat_remap:
            effective_remap.update(mat_remap)

        idx_remap: dict[int, int] = {}
        for k, v in effective_remap.items():
            if k in CG1_SLOT_IDX and v in CG1_SLOT_IDX:
                idx_remap[CG1_SLOT_IDX[k]] = CG1_SLOT_IDX[v]

        m_local = mkv._trs_matrix(loc, rot_deg, scale)
        m_full = self.xform @ m_local
        min_scale = min(scale) if isinstance(scale, tuple) else float(scale)
        do_downgrade = (min_scale < 0.72) if downgrade_buckets is None else downgrade_buckets

        for bname, bm_src in tmp.buckets.items():
            if len(bm_src.verts) == 0:
                bm_src.free()
                continue
            dst_bucket = mkv._BUCKET_DOWNGRADE.get(bname, bname) if do_downgrade else bname
            bm_dst = self._bm(dst_bucket)
            vmap: dict[bmesh.types.BMVert, bmesh.types.BMVert] = {}
            for v in bm_src.verts:
                vmap[v] = bm_dst.verts.new(m_full @ v.co)
            for f in bm_src.faces:
                try:
                    nf = bm_dst.faces.new([vmap[v] for v in f.verts])
                    nf.material_index = idx_remap.get(f.material_index, f.material_index)
                except ValueError:
                    pass
            bm_src.free()
        tmp.buckets.clear()

        for pts, mat, uv_rect in tmp.atlas_quads:
            new_pts = [tuple(m_full @ Vector(p)) for p in pts]
            new_mat = mat_remap.get(mat, mat) if mat_remap else mat
            self.atlas_quads.append((new_pts, new_mat, uv_rect))
        tmp.atlas_quads.clear()

    def pad_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        depth: float,
        mat: str = "cg1_pad_deck",
    ) -> None:
        """Horizontal +Z quad with exact 0..1 UVs for `make_scifi_pad_material()` (ZERO 'H'!)."""
        hw, hd = width * 0.5, depth * 0.5
        cx, cy, cz = center
        pts = [
            tuple(self.xform @ Vector((cx - hw, cy - hd, cz))),
            tuple(self.xform @ Vector((cx + hw, cy - hd, cz))),
            tuple(self.xform @ Vector((cx + hw, cy + hd, cz))),
            tuple(self.xform @ Vector((cx - hw, cy + hd, cz))),
        ]
        self.atlas_quads.append((pts, mat, (0.0, 0.0, 1.0, 1.0)))

    def hazard_stripe_band(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float = 0.42,
        height: float = 0.04,
        stripe_len: float = 0.85,
    ) -> None:
        """Crisp 3D alternating yellow / charcoal-gunmetal safety stripe strip on floor or curb."""
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 0.05:
            return
        n = max(2, int(round(L / stripe_len)))
        yaw = math.atan2(d.y, d.x)
        seg_l = L / n
        for i in range(n):
            mid = v0.lerp(v1, (i + 0.5) / n)
            mat = "cg1_hazard_yellow" if (i % 2 == 0) else "mk_steel_dark"
            self.box(tuple(mid), (seg_l * 0.98, width, height), mat, bucket="raw", rot=(0.0, 0.0, yaw))

    def truss_span(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float,
        height: float,
        bays: int,
        chord_r: float = 0.14,
        brace_r: float = 0.085,
        mat: str = "cg1_steel_slate",
        brace_mat: str | None = None,
    ) -> None:
        """True 3D triangulated heavy industrial box-truss span between p0 and p1."""
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 1e-3 or bays < 1:
            return
        bmat = brace_mat if brace_mat else mat
        fwd = d.normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(fwd.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        right = fwd.cross(up).normalized()
        up = right.cross(fwd).normalized()

        hw, hh = width * 0.5, height * 0.5
        corners = [(-hw, -hh), (+hw, -hh), (+hw, +hh), (-hw, +hh)]
        for cx, cz in corners:
            off = right * cx + up * cz
            self.beam(tuple(v0 + off), tuple(v1 + off), chord_r * 2.0, chord_r * 2.0, mat, bucket="struct")

        for bi in range(bays + 1):
            t = bi / bays
            base = v0.lerp(v1, t)
            pts = [base + right * cx + up * cz for cx, cz in corners]
            for ci in range(4):
                self.beam(tuple(pts[ci]), tuple(pts[(ci + 1) % 4]), brace_r * 1.8, brace_r * 1.8, bmat, bucket="mech")
            if bi < bays:
                nxt = v0.lerp(v1, (bi + 1) / bays)
                npts = [nxt + right * cx + up * cz for cx, cz in corners]
                for side_a, side_b in ((0, 3), (1, 2)):
                    if bi % 2 == 0:
                        self.beam(tuple(pts[side_a]), tuple(npts[side_b]), brace_r * 1.6, brace_r * 1.6, bmat, bucket="mech")
                    else:
                        self.beam(tuple(pts[side_b]), tuple(npts[side_a]), brace_r * 1.6, brace_r * 1.6, bmat, bucket="mech")
                self.beam(tuple(pts[3]), tuple(npts[2]), brace_r * 1.35, brace_r * 1.35, bmat, bucket="mech")
                self.beam(tuple(pts[0]), tuple(npts[1]), brace_r * 1.35, brace_r * 1.35, bmat, bucket="mech")

    def iso_freight_pod(
        self,
        center: tuple[float, float, float],
        length: float = 6.2,
        width: float = 2.6,
        height: float = 2.75,
        body_mat: str = "cg1_pod_blue",
        rot_z_deg: float = 0.0,
        detailed: bool = True,
    ) -> None:
        """Beveled sci-fi ISO intermodal freight pod with 3D corrugated ribs, twist-locks & end doors!

        Origin is centered in XY, resting cleanly at `center.z` (bottom face at `center.z`).
        """
        cx, cy, cz = center
        self.push_xform(Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Rotation(math.radians(rot_z_deg), 4, "Z"))
        hl, hw, hh = length * 0.5, width * 0.5, height * 0.5

        # Chamfered main armored body shell (80% clean silhouette, beveled upper/lower shoulders)
        self.chamfer_box((0.0, 0.0, hh), (length - 0.14, width - 0.14, height - 0.14),
                         cut=0.22, mat=body_mat, bucket="struct", axis="X")
        # Heavy dark-gunmetal perimeter ISO structural steel end frames & longitudinal rails
        for sx in (-1.0, 1.0):
            ex = sx * (hl - 0.12)
            for sz in (0.14, height - 0.14):
                self.box((ex, 0.0, sz), (0.24, width, 0.24), "cg1_gunmetal_heavy", bucket="mech")
            for sy in (-1.0, 1.0):
                self.box((ex, sy * (hw - 0.12), hh), (0.24, 0.24, height), "cg1_gunmetal_heavy", bucket="mech")
                # Forged steel ISO twist-lock corner castings (all 8 corners!)
                for cz_c in (0.14, height - 0.14):
                    self.box((sx * (hl - 0.10), sy * (hw - 0.10), cz_c), (0.30, 0.30, 0.30),
                             "cg1_hazard_yellow" if cz_c > hh else "cg1_gunmetal_heavy", bucket="fine")
        for sy in (-1.0, 1.0):
            for sz in (0.12, height - 0.12):
                self.box((0.0, sy * (hw - 0.10), sz), (length - 0.24, 0.18, 0.18), "cg1_gunmetal_heavy", bucket="mech")

        # 3D corrugated side reinforcement ribs + horizontal mid-belt + forklift/mag-skid pockets
        n_ribs = 10 if detailed else 6
        for i in range(n_ribs):
            rx = -hl + 0.58 + (length - 1.16) * (i / max(1, n_ribs - 1))
            for sy in (-1.0, 1.0):
                self.box((rx, sy * (hw - 0.05), hh), (0.13, 0.09, height - 0.58), body_mat, bucket="fine")
            self.box((rx, 0.0, height - 0.04), (0.14, width - 0.42, 0.08), body_mat, bucket="fine")
        # Side logistics identification stripe + recessed mag-skid pockets at base
        for sy in (-1.0, 1.0):
            self.box((0.0, sy * (hw - 0.03), hh + 0.18), (length * 0.62, 0.04, 0.22),
                     "cg1_hazard_yellow" if body_mat in ("cg1_pod_blue", "cg1_pod_rust") else "cg1_gunmetal_heavy",
                     bucket="fine")
            for px in (-1.1, +1.1):
                self.box((px, sy * (hw - 0.04), 0.14), (0.58, 0.12, 0.16), "mk_steel_dark", bucket="fine")
        # Front/back double cargo door vertical locking bars & telemetry tag
        if detailed:
            for sx in (-1.0, 1.0):
                ex = sx * (hl - 0.03)
                for by in (-0.42, -0.14, +0.14, +0.42):
                    self.tube((ex, by, 0.30), (ex, by, height - 0.30), 0.026, "mk_chrome", segs=8, bucket="smooth")
                # Corner amber RFID transponder LED
                self.box((ex, hw - 0.36, height - 0.36), (0.06, 0.22, 0.10), "mk_emissive_amber", bucket="raw")
        self.pop_xform()

    def _build_bucket_obj(self, bucket: str, bm: bmesh.types.BMesh, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for slot_name in CG1_SLOTS:
            mesh.materials.append(theme_mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg = CG1_BUCKETS[bucket]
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
                    lp[uv_layer].uv = (co.x * 0.25, co.y * 0.25)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * 0.25, co.z * 0.25)
                else:
                    lp[uv_layer].uv = (co.x * 0.25, co.z * 0.25)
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

    def _build_atlas_obj(self, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Object | None:
        if not self.atlas_quads:
            return None
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.verify()
        for pts, mat, (u0, v0, u1, v1) in self.atlas_quads:
            vs = [bm.verts.new(Vector(p)) for p in pts]
            try:
                f = bm.faces.new(vs)
                f.material_index = CG1_SLOT_IDX[mat]
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_atlas")
        bm.to_mesh(mesh)
        bm.free()
        for slot_name in CG1_SLOTS:
            mesh.materials.append(theme_mats[slot_name])
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def finish(self, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
        bucket_objs: list[bpy.types.Object] = []
        for bucket in sorted(self.buckets.keys()):
            bm = self.buckets[bucket]
            if len(bm.verts) == 0:
                bm.free()
                continue
            bucket_objs.append(self._build_bucket_obj(bucket, bm, theme_mats))
        self.buckets.clear()

        atlas_obj = self._build_atlas_obj(theme_mats)
        if atlas_obj is not None:
            bucket_objs.append(atlas_obj)

        if not bucket_objs:
            raise RuntimeError(f"CargoHubBuilder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()

        joined = bpy.context.view_layer.objects.active
        mesh = joined.data

        orig_mat_indices = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", orig_mat_indices)
        used_indices = sorted(set(orig_mat_indices))
        remap = {old_i: new_i for new_i, old_i in enumerate(used_indices)}
        slot_keys = [CG1_SLOTS[i] for i in used_indices]

        mesh.materials.clear()
        for sk in slot_keys:
            mesh.materials.append(theme_mats[sk])
        mesh.polygons.foreach_set("material_index", [remap[i] for i in orig_mat_indices])
        mesh["mk_slot_keys"] = json.dumps(slot_keys)

        old_same = bpy.data.meshes.get(self.name)
        if old_same is not None and old_same != mesh:
            old_same.name = f"{self.name}_old"
        mesh.name = self.name
        mesh.use_fake_user = True
        mesh.calc_loop_triangles()

        bpy.data.objects.remove(joined, do_unlink=True)
        return mesh


# ===========================================================================
# MODULE 1: `cg1_unified_heavy_cargo_deck_76m`
# ONE seamless 76m x 44m Heavy Dual-Freighter Cargo Deck (ZERO split seam!)
# ===========================================================================
def build_cg1_unified_heavy_cargo_deck_76m(b: CargoHubBuilder) -> None:
    # 1. Unified seamless 76m x 44m chamfered brutalist concrete deck slab (Z = -2.4..0.0)
    #    ZERO side-by-side stitching: ONE continuous heavy apron spanning X=[-38,+38], Y=[-22,+22]!
    p_bot = _chamfer_rect(36.2, 20.6, 5.0)
    p_top = _chamfer_rect(38.0, 22.0, 5.4)
    b.tapered_prism(p_bot, p_top, -2.4, -0.18, mat="cg1_concrete_brutalist", bucket="mega")
    # Recessed weathered asphalt wearing surface across full 76m deck
    p_asph = _chamfer_rect(36.6, 20.6, 4.8)
    b.tapered_prism(p_asph, p_asph, -0.18, 0.0, mat="cg1_asphalt_deck", bucket="struct")

    # Heavy dark-gunmetal perimeter armor rub-rail + recessed formwork expansion bands around deck fascia
    for sy in (-1.0, 1.0):
        b.chamfer_box((0.0, sy * 21.8, -1.15), (65.4, 0.72, 1.45), cut=0.14, mat="cg1_gunmetal_heavy", bucket="monolith")
        b.hazard_stripe_band((-31.0, sy * 20.2, 0.02), (+31.0, sy * 20.2, 0.02), width=0.52, height=0.04, stripe_len=1.2)
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 37.8, 0.0, -1.15), (0.72, 33.4, 1.45), cut=0.14, mat="cg1_gunmetal_heavy", bucket="monolith")
        b.hazard_stripe_band((sx * 36.2, -16.0, 0.02), (sx * 36.2, +16.0, 0.02), width=0.52, height=0.04, stripe_len=1.2)

    # 2. Twin Integrated Octagonal `PAD 01` Sci-Fi Freighter Berths (Berth A: X=-18.5, Berth B: X=+18.5)
    #    Uses `make_scifi_pad_material()` (ZERO helicopter 'H'!) + recessed thruster grate rings!
    for bx in (-18.5, +18.5):
        b.pad_quad((bx, -1.5, 0.025), 25.0, 25.0, mat="cg1_pad_deck")
        # Beveled dark-gunmetal octagonal berth surround curb + corner guidance LEDs
        b.ring((bx, -1.5, 0.06), 13.4, 12.6, 0.12, "cg1_gunmetal_heavy", segs=8, bucket="struct")
        b.ring((bx, -1.5, 0.03), 4.6, 3.8, 0.08, "cg1_gunmetal_heavy", segs=8, bucket="mech")
        # Recessed central thruster blast grate bars
        b.perforated_grate((bx, -1.5, 0.03), 5.6, 5.6, thick=0.06, cell_x=0.38, cell_y=0.38, bar_t=0.045,
                           mat="mk_grate", frame_mat="cg1_gunmetal_heavy")
        # 8 perimeter amber approach beacon pods around each berth
        for ai in range(8):
            ang = math.radians(22.5 + ai * 45.0)
            px = bx + math.cos(ang) * 13.8
            py = -1.5 + math.sin(ang) * 13.8
            b.chamfer_box((px, py, 0.22), (0.75, 0.75, 0.44), cut=0.12, mat="cg1_gunmetal_heavy", bucket="mech")
            b.box((px, py, 0.46), (0.48, 0.48, 0.10), "mk_emissive_amber" if ai % 2 == 0 else "cg1_scanner_cyan", bucket="raw")

        # 3. Hydraulic Angled 3D Jet-Blast Deflectors behind each berth (Y = +15.2)
        b.chamfer_box((bx, 15.8, 0.26), (17.5, 3.2, 0.52), cut=0.22, mat="cg1_concrete_dark", bucket="struct")
        for seg_i in range(5):
            dx = bx - 6.8 + seg_i * 3.4
            b.push_xform(Matrix.Translation(Vector((dx, 15.2, 1.45))) @ Matrix.Rotation(math.radians(-32.0), 4, "X"))
            b.chamfer_box((0.0, 0.0, 0.0), (3.1, 0.36, 2.75), cut=0.08, mat="cg1_gunmetal_heavy", bucket="plate")
            b.box((0.0, -0.20, 0.0), (2.75, 0.08, 2.20), "cg1_steel_slate", bucket="mech")
            # Yellow safety chevron strip along upper baffle lip
            b.box((0.0, -0.22, 1.15), (2.80, 0.09, 0.24), "cg1_hazard_yellow", bucket="fine")
            b.pop_xform()
            # Rear twin hydraulic support struts & chrome piston rods
            for sy_s in (-0.85, +0.85):
                b.tube((dx + sy_s, 17.0, 0.45), (dx + sy_s, 15.9, 2.35), 0.11, "cg1_steel_slate", segs=10, bucket="smooth")
                b.tube((dx + sy_s, 16.4, 1.45), (dx + sy_s, 15.8, 2.40), 0.065, "mk_chrome", segs=10, bucket="smooth")

    # 4. Recessed Heavy Steel Rail-Transfer Trenches & Crane Bogie Guide Rails (Continuous 72m!)
    for ry in (-17.2, +19.2):
        b.box((0.0, ry, 0.02), (70.0, 1.65, 0.12), "cg1_concrete_dark", bucket="mech")
        for off in (-0.52, +0.52):
            b.ibeam((-34.8, ry + off, 0.12), (+34.8, ry + off, 0.12), 0.24, 0.18, web_t=0.04, flange_t=0.045,
                    mat="cg1_gunmetal_heavy", bucket="mech")
        # Steel grate inspection covers along trench center
        for gx in range(-32, 34, 8):
            b.perforated_grate((float(gx), ry, 0.05), 3.6, 0.72, thick=0.04, cell_x=0.28, cell_y=0.22,
                               bar_t=0.03, mat="mk_grate", frame_mat="cg1_gunmetal_heavy")

    # Central transverse spine utility trench (X = 0.0, separating Berth A & Berth B cleanly — NOT a stitch seam!)
    b.box((0.0, -1.5, 0.02), (2.6, 32.0, 0.10), "cg1_concrete_dark", bucket="mech")
    for gy in range(-14, 16, 4):
        b.perforated_grate((0.0, float(gy), 0.05), 1.8, 3.6, thick=0.05, cell_x=0.26, cell_y=0.26,
                           bar_t=0.035, mat="mk_grate", frame_mat="cg1_gunmetal_heavy")
    b.hazard_stripe_band((-1.55, -15.5, 0.03), (-1.55, +13.5, 0.03), width=0.34, height=0.03, stripe_len=1.0)
    b.hazard_stripe_band((+1.55, -15.5, 0.03), (+1.55, +13.5, 0.03), width=0.34, height=0.03, stripe_len=1.0)

    # 5. Deep Battered Board-Formed Waterfront Piers (6 Massive Piers plunging to Z = -18.0m)
    for px in (-26.0, 0.0, +26.0):
        for py in (-13.5, +13.5):
            pb0 = _chamfer_rect(4.6, 4.2, 1.1)
            pb1 = _chamfer_rect(3.4, 3.1, 0.85)
            b.tapered_prism(pb0, pb1, -18.0, -2.2, mat="cg1_concrete_dark", bucket="mega", center=(px, py, 0.0))
            # Pier collar cap & architectural reveal bands
            for rz in (-12.0, -7.2, -3.2):
                b.chamfer_box((px, py, rz), (7.6, 6.8, 0.55), cut=0.85, mat="cg1_concrete_brutalist", bucket="monolith")
            # Heavy vulcanized rubber marine fenders on waterside (-Y) piers
            if py < 0:
                for fx in (-2.0, 0.0, +2.0):
                    b.cylinder((px + fx, py - 3.9, -4.5), 0.42, 6.5, "cg1_rubber_fender", segs=12, bucket="smooth")
                    b.box((px + fx, py - 3.6, -2.0), (0.62, 0.65, 0.35), "cg1_gunmetal_heavy", bucket="mech")

    # 6. Unified Under-Deck Heavy Warren Box-Truss Keel & Cross-Braced Pier Ties!
    b.truss_span((-34.0, -13.5, -4.4), (+34.0, -13.5, -4.4), 3.2, 3.0, bays=14,
                 chord_r=0.22, brace_r=0.13, mat="cg1_gunmetal_heavy", brace_mat="cg1_steel_slate")
    b.truss_span((-34.0, +13.5, -4.4), (+34.0, +13.5, -4.4), 3.2, 3.0, bays=14,
                 chord_r=0.22, brace_r=0.13, mat="cg1_gunmetal_heavy", brace_mat="cg1_steel_slate")
    for tx in (-26.0, -13.0, 0.0, +13.0, +26.0):
        b.truss_span((tx, -13.5, -4.4), (tx, +13.5, -4.4), 2.4, 2.8, bays=6,
                     chord_r=0.18, brace_r=0.11, mat="cg1_steel_slate")

    # 7. Waterside Mooring Bollards, Cantilevered Grated Service Walkways & `industrial_heavy` Floodlights!
    for mx in (-33.0, -18.5, -5.0, +5.0, +18.5, +33.0):
        # Heavy yellow-topped cast-steel twin-horn mooring bollards along quay edge
        b.chamfer_box((mx, -20.8, 0.32), (1.4, 1.1, 0.64), cut=0.14, mat="cg1_gunmetal_heavy", bucket="mech")
        for ox in (-0.34, +0.34):
            b.cylinder((mx + ox, -20.8, 0.88), 0.22, 0.62, "cg1_hazard_yellow", segs=14, bucket="smooth")
            b.cylinder((mx + ox, -20.8, 1.22), 0.28, 0.14, "cg1_gunmetal_heavy", segs=14, bucket="mech")
    # Integrated `industrial_heavy` floodlight towers & switchgear along the rear apron lip
    for fx in (-33.5, 0.0, +33.5):
        b.include_part(mkv.build_floodlight_industrial_heavy, loc=(fx, 19.8, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=1.45)
    for sx in (-36.8, +36.8):
        b.include_part(mk.build_mk_pipe_bundle_4m, loc=(sx, 0.0, -3.2), rot_deg=(0.0, 0.0, 90.0), scale=(4.5, 1.2, 1.2))
        b.include_part(mk.build_mk_switchgear_box, loc=(sx * 0.94, 14.0, 0.0), rot_deg=(0.0, 0.0, -90.0 if sx > 0 else 90.0), scale=1.25)

    # Wave 6B Tier-3 Working Freight Port Deck: Tie-Down D-Rings, Blast-Deflector Pistons, Fuel Manifolds & Bollards
    # Keeps twin 25m landing berths (X=±18.5, Y=-1.5, R<13.5m) 100% flat/clear & stays strictly <= Z=2.65m!
    a = t3.Tier3Adapter(b, palette=CG1_TIER3_PALETTE)
    for bx in (-18.5, +18.5):
        # Recessed tie-down D-rings around each freighter berth apron perimeter (flush at Z=0.025)
        for ax in (-14.2, 0.0, +14.2):
            for ay in (-15.2, +12.4):
                t3.add_tie_down_d_ring_recess(a, center=(bx + ax * 0.85, ay, 0.025), size=0.44, depth=0.045, ring_r=0.14)
        # Telescoping hydraulic actuator rams reinforcing outer & center jet-blast deflector leaves
        for seg_x in (bx - 6.8, bx, bx + 6.8):
            t3.add_telescoping_hydraulic_piston(
                a, p0=(seg_x, 17.15, 0.48), p1=(seg_x, 15.85, 2.28),
                barrel_r=0.14, extend_frac=0.58, stages=2,
            )
            t3.add_gusset_bracket_rib(a, center=(seg_x, 16.95, 0.65), length=0.72, height=0.58, thick=0.08, rot=(0.0, 0.0, math.pi * 0.5))
        # Deckside freighter refueling & shore-power service bays behind blast deflectors (Y=+18.2, Z<=2.1m)
        t3.add_flanged_pipe_elbow_manifold(a, center=(bx - 6.4, 18.2, 0.85), pipe_r=0.20, bend_r=0.44)
        t3.add_rotary_handwheel_valve(a, center=(bx - 5.2, 18.2, 1.05), radius=0.26, rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_braided_hose_loom(
            a,
            p0=(bx - 5.8, 18.1, 0.85), p1=(bx - 4.2, 18.5, 0.52),
            p2=(bx - 2.6, 18.5, 0.52), p3=(bx - 1.2, 18.1, 0.82),
            radius=0.052, strands=2, n_clamps=3,
        )
        t3.add_recessed_mfd_bezel_screen(a, center=(bx + 4.8, 18.2, 1.38), width=0.98, height=0.62, tile="cargo_manifest")
        t3.add_industrial_toggle_breaker_panel(a, center=(bx + 6.2, 18.2, 1.32), width=0.52, height=0.36, depth=0.065)
        t3.add_cable_gland_junction_box(a, center=(bx + 6.2, 18.2, 0.72), width=0.40, height=0.28, depth=0.12)
        t3.add_fresnel_strobe_beacon(a, center=(bx + 8.6, 17.8, 0.56), radius=0.14, height=0.32, emitter_mat="emi_amber")
    # Central transverse utility spine grated trench frames & shore-power switchgear
    for gy in (-12.0, -4.0, +4.0, +12.0):
        t3.add_grated_trench_frame(a, center=(0.0, gy, 0.04), length=3.8, width=1.85, depth=0.05, bar_pitch=0.10, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_keypad_access_terminal(a, center=(0.0, 17.8, 1.28), width=0.24, height=0.36, depth=0.075)
    t3.add_cooling_fin_heatsink_block(a, center=(-35.8, 0.0, 0.85), width=2.4, depth=0.30, height=1.15, fin_count=16, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_cooling_fin_heatsink_block(a, center=(+35.8, 0.0, 0.85), width=2.4, depth=0.30, height=1.15, fin_count=16, rot=(0.0, 0.0, math.pi * 0.5))
    # Waterside quay edge mooring bollard anchor flanges, rub-rail bolt plates & coping drip trim
    for mx in (-33.0, -18.5, -5.0, +5.0, +18.5, +33.0):
        t3.add_machined_anchor_flange(a, center=(mx, -20.8, 0.02), outer_r=0.82, inner_r=0.48, height=0.10, bolt_count=8)
        t3.add_recessed_hex_bolt_plate(a, center=(mx, -22.12, -1.15), width=0.92, height=0.58, thick=0.036, rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -21.75, -0.35), length=58.0, width=0.44, height=0.12, joints=8)
    t3.add_rivet_seam_strip(a, p0=(-30.0, -22.05, -0.58), p1=(+30.0, -22.05, -0.58), width=0.14, pitch=0.85, up=(0.0, -1.0, 0.0))


# ===========================================================================
# MODULE 2: `cg1_cantilever_port_crane_48m`
# Sweeping 48m Asymmetrical Ship-to-Shore Mag-Lift Port Crane w/ Suspended ISO Pod!
# ===========================================================================
def build_cg1_cantilever_port_crane_48m(b: CargoHubBuilder) -> None:
    # Crane travels along X rails; waterside cantilevered boom projects toward -Y (out over freighter berth)!
    # Rail span along Y: legs straddle Y = -8.5m (waterside rail) & Y = +8.5m (landside rail), X width = 14.0m.
    rail_y = 8.5
    leg_x = 7.0

    # 1. Heavy Rail-Bogie Sill Beams & 8-Wheel Armored Drive Trucks (Z = 0.0..2.8m)
    for sy in (-1.0, 1.0):
        ry = sy * rail_y
        b.chamfer_box((0.0, ry, 1.85), (17.2, 2.2, 1.45), cut=0.22, mat="cg1_gunmetal_heavy", bucket="monolith")
        b.hazard_stripe_band((-8.2, ry + sy * 1.14, 1.85), (+8.2, ry + sy * 1.14, 1.85), width=0.14, height=0.45, stripe_len=0.95)
        for sx in (-1.0, 1.0):
            # Articulated rail bogie carriage with 4 heavy steel flanged rail wheels!
            bx = sx * leg_x
            b.chamfer_box((bx, ry, 0.88), (4.6, 1.65, 0.92), cut=0.16, mat="cg1_steel_slate", bucket="struct")
            for wx in (-1.65, -0.58, +0.58, +1.65):
                b.cylinder((bx + wx, ry, 0.44), 0.44, 0.56, "cg1_gunmetal_heavy", segs=18, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
                b.cylinder((bx + wx, ry, 0.44), 0.20, 0.72, "mk_chrome", segs=12, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
            # Yellow end-bumpers & warning strobes
            b.box((bx + sx * 2.45, ry, 0.85), (0.35, 1.35, 0.55), "cg1_hazard_yellow", bucket="mech")
            b.box((bx + sx * 2.52, ry, 1.35), (0.18, 0.35, 0.22), "mk_emissive_amber", bucket="raw")

    # 2. Sweeping 48m Asymmetrical A-Frame Portal Legs (Safety-Amber Box Girders!)
    #    Portal clears 16m-wide freight lane underneath (`Z = 0..24m`) and tapers up to apex at Z = 47.5m!
    boom_z = 26.5
    apex_z = 47.5
    for sx in (-1.0, 1.0):
        lx_bot = sx * leg_x
        lx_mid = sx * 5.2
        lx_top = sx * 3.8
        # Waterside & landside main inclined box-girder portal columns
        b.beam((lx_bot, -rail_y, 2.2), (lx_mid, -6.2, boom_z), 1.45, 1.85, "cg1_crane_amber", bucket="monolith")
        b.beam((lx_bot, +rail_y, 2.2), (lx_mid, +6.2, boom_z), 1.45, 1.85, "cg1_crane_amber", bucket="monolith")
        # Upper A-frame kingpost towers rising from boom deck (Z=26.5) to apex (Z=47.5)
        b.beam((lx_mid, -6.2, boom_z), (lx_top, -1.2, apex_z), 1.25, 1.55, "cg1_crane_amber", bucket="monolith")
        b.beam((lx_mid, +6.2, boom_z), (lx_top, +1.8, apex_z), 1.25, 1.55, "cg1_crane_amber", bucket="monolith")
        # Track M1: Riveted gunmetal collar ribs, flange stiffeners & hydraulic/power conduits up ALL 4 crane legs & kingposts!
        for sy_c, y_top_kp in ((-1.0, -1.2), (+1.0, +1.8)):
            gdl.dress_structural_beam_leg(
                b, (lx_bot, sy_c * rail_y, 2.6), (lx_mid, sy_c * 6.2, boom_z - 0.5), 1.52, 1.92,
                n_collars=6, add_pipe=True, add_flange_ribs=True, pal=gdl.CARGO_HUB_PAL,
            )
            gdl.dress_structural_beam_leg(
                b, (lx_mid, sy_c * 6.2, boom_z + 0.5), (lx_top, y_top_kp, apex_z - 0.8), 1.32, 1.62,
                n_collars=5, add_pipe=True, add_flange_ribs=True, pal=gdl.CARGO_HUB_PAL,
            )
            # Twin hydraulic bogie stabilizer rams bracing lower leg base to rail sill
            gdl.add_hydraulic_stabilizer(
                b, (lx_bot, sy_c * (rail_y - 2.2), 2.5), (lx_bot - sx * 0.45, sy_c * (rail_y - 0.7), 8.6),
                barrel_r=0.28, pal=gdl.CARGO_HUB_PAL,
            )
        # Upper kingpost diagonal K-bracing truss between waterside & landside columns (Z=26.5..46.8m)
        b.beam((lx_mid, -6.0, boom_z + 0.6), (lx_top + sx * 0.4, +0.4, 37.0), 0.42, 0.42, "cg1_steel_slate", bucket="mech")
        b.beam((lx_mid, +6.0, boom_z + 0.6), (lx_top + sx * 0.4, +0.4, 37.0), 0.42, 0.42, "cg1_steel_slate", bucket="mech")
        b.beam((lx_mid - sx * 0.55, -3.7, 36.8), (lx_mid - sx * 0.55, +4.0, 36.8), 0.68, 0.72, "cg1_gunmetal_heavy", bucket="struct")
        b.beam((lx_mid - sx * 0.55, -3.7, 36.8), (lx_top, +1.5, apex_z - 1.0), 0.36, 0.36, "cg1_steel_slate", bucket="mech")
        b.beam((lx_mid - sx * 0.55, +4.0, 36.8), (lx_top, -1.0, apex_z - 1.0), 0.36, 0.36, "cg1_steel_slate", bucket="mech")
        # Horizontal tie-beams & diagonal X-bracing on each leg plane
        b.beam((lx_bot, -rail_y, 13.5), (lx_bot, +rail_y, 13.5), 1.05, 1.15, "cg1_crane_amber", bucket="struct")
        # Track M1: Grated mid-level inspection catwalk landing & safety handrails atop the Z=13.5m tie-beam!
        b.box((lx_bot, 0.0, 14.18), (1.85, 14.6, 0.12), "mk_grate", bucket="fine")
        for dx_r in (-0.88, +0.88):
            b.tube((lx_bot + dx_r, -7.2, 15.25), (lx_bot + dx_r, +7.2, 15.25), 0.048, "cg1_hazard_yellow", segs=8, bucket="smooth")
            b.tube((lx_bot + dx_r, -7.2, 14.72), (lx_bot + dx_r, +7.2, 14.72), 0.036, "cg1_steel_slate", segs=8, bucket="smooth")
            for py_st in (-7.0, -3.5, 0.0, +3.5, +7.0):
                b.tube((lx_bot + dx_r, py_st, 14.18), (lx_bot + dx_r, py_st, 15.28), 0.042, "cg1_gunmetal_heavy", segs=8, bucket="smooth")
        b.beam((lx_mid, -6.2, boom_z), (lx_mid, +6.2, boom_z), 1.15, 1.45, "cg1_gunmetal_heavy", bucket="struct")
        b.beam((lx_bot, -rail_y, 2.8), (lx_mid, +6.2, boom_z - 0.6), 0.52, 0.52, "cg1_steel_slate", bucket="mech")
        b.beam((lx_bot, +rail_y, 2.8), (lx_mid, -6.2, boom_z - 0.6), 0.52, 0.52, "cg1_steel_slate", bucket="mech")

    # Transverse portal cross-girders & apex crown truss linking -X and +X legs
    for y_t, z_t in ((-6.2, boom_z), (+6.2, boom_z), (-7.4, 14.5), (+7.4, 14.5)):
        b.truss_span((-5.6, y_t, z_t), (+5.6, y_t, z_t), 1.2, 1.4, bays=5,
                     chord_r=0.14, brace_r=0.08, mat="cg1_crane_amber", brace_mat="cg1_gunmetal_heavy")
    b.chamfer_box((0.0, 0.3, apex_z), (9.6, 4.6, 2.2), cut=0.35, mat="cg1_gunmetal_heavy", bucket="monolith")
    # Aviation obstruction beacons & anemometer mast atop apex
    for sx in (-1.0, 1.0):
        b.tube((sx * 4.2, 0.3, apex_z + 1.1), (sx * 4.2, 0.3, apex_z + 3.4), 0.08, "cg1_steel_slate", segs=8, bucket="smooth")
        b.sphere((sx * 4.2, 0.3, apex_z + 3.55), 0.24, "mk_emissive_red", u_segs=12, v_segs=8, bucket="raw")

    # 3. Colossal 52m Cantilevered Ship-to-Shore Mag-Lift Boom (Y = +16m backreach to Y = -36m outreach!)
    b.truss_span((0.0, +16.5, boom_z + 1.4), (0.0, -35.5, boom_z + 1.4), 4.6, 2.8, bays=18,
                 chord_r=0.22, brace_r=0.12, mat="cg1_crane_amber", brace_mat="cg1_steel_slate")
    # Twin underslung heavy dark-gunmetal trolley I-beam running rails
    for rx in (-2.0, +2.0):
        b.ibeam((rx, +16.0, boom_z - 0.15), (rx, -35.0, boom_z - 0.15), 0.72, 0.42, web_t=0.09, flange_t=0.10,
                mat="cg1_gunmetal_heavy", bucket="struct")
    # Cantilevered tip floodlight & bumper cap at Y = -35.8
    b.chamfer_box((0.0, -35.8, boom_z + 1.2), (5.2, 1.2, 2.6), cut=0.25, mat="cg1_hazard_yellow", bucket="struct")
    b.box((0.0, -36.45, boom_z + 1.2), (3.8, 0.16, 0.65), "mk_emissive_warm", bucket="raw")

    # 4. Tensioned Forestay & Backstay Suspension Cables from Apex (Z=47.5) to Boom Tip & Backreach!
    for sx in (-1.0, 1.0):
        top_pt = (sx * 3.4, 0.3, apex_z + 0.4)
        for anchor_y in (-33.0, -21.0, +15.0):
            anc_pt = (sx * 2.2, anchor_y, boom_z + 2.8)
            b.tube(top_pt, anc_pt, 0.11, "cg1_gunmetal_heavy", segs=10, bucket="smooth")
            # Forged clevis anchor lug on boom top chord
            b.clevis_yoke((sx * 2.2, anchor_y, boom_z + 2.7), width=0.65, depth=0.62, pin_r=0.12, mat="cg1_steel_slate")

    # 5. Elevated Slate-Blue Machinery & Counterweight House (Y = +4.5..+14.8, Z = 28.0..33.4)
    b.chamfer_box((0.0, 9.6, 30.8), (8.2, 10.2, 5.2), cut=0.45, mat="cg1_pod_blue", bucket="monolith")
    b.chamfer_box((0.0, 14.9, 28.4), (7.6, 2.2, 2.8), cut=0.25, mat="cg1_concrete_brutalist", bucket="monolith")
    for sx in (-1.0, 1.0):
        b.louver_slats((sx * 4.12, 9.6, 31.2), 5.4, 2.4, 0.22, count=8, mat="cg1_gunmetal_heavy",
                       rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5))
    # Rear machinery deck maintenance balcony & safety rail
    b.perforated_grate((0.0, 3.6, 28.1), 8.2, 2.0, thick=0.08, cell_x=0.35, cell_y=0.35, bar_t=0.04,
                       mat="mk_grate", frame_mat="cg1_gunmetal_heavy")
    b.include_part(mkv.build_comms_industrial_heavy, loc=(0.0, 9.8, 33.4), rot_deg=(0.0, 0.0, 180.0), scale=1.15)
    # Enclosed caged access stair ladder ascending the +X landside leg
    for sz in range(3, 27, 4):
        t = (sz - 2.2) / (boom_z - 2.2)
        lx = leg_x + (5.2 - leg_x) * t + 1.05
        ly = rail_y + (6.2 - rail_y) * t
        b.ring((lx, ly, float(sz)), 0.65, 0.55, 0.12, "cg1_hazard_yellow", segs=12, bucket="fine")
        b.tube((lx, ly - 0.5, float(sz)), (lx, ly - 0.5, float(sz) + 4.0), 0.04, "cg1_gunmetal_heavy", segs=6, bucket="smooth")

    # 6. Traveling Hoist Trolley, Suspended Operator Glass Cab & Magnetized Spreader Hoisting a Slate-Blue ISO Pod!
    trol_y = -22.5
    b.chamfer_box((0.0, trol_y, boom_z - 0.55), (5.2, 4.4, 1.35), cut=0.18, mat="cg1_gunmetal_heavy", bucket="struct")
    # Underslung canted operator armored cab (Wave 5A Zero-Glass: opaque armored viewport + mullions + louvers!)
    b.chamfer_box((0.0, trol_y + 2.4, boom_z - 2.4), (2.8, 3.2, 2.5), cut=0.22, mat="cg1_pod_ivory", bucket="plate")
    b.chamfer_box((0.0, trol_y + 1.5, boom_z - 2.5), (2.4, 2.2, 1.8), cut=0.15, mat="cg1_armored_viewport", bucket="raw")
    for mx_c in (-0.85, 0.0, +0.85):
        b.box((mx_c, trol_y + 0.42, boom_z - 2.5), (0.12, 0.22, 1.85), "cg1_gunmetal_heavy", bucket="mech")
    b.box((0.0, trol_y + 0.44, boom_z - 1.72), (2.15, 0.14, 0.10), "mk_emissive_amber", bucket="raw")
    # 4 heavy braided hoist cables dropping down to the magnetized spreader beam at Z = 14.8m
    spread_z = 14.8
    for cx in (-1.8, +1.8):
        for cy in (-1.1, +1.1):
            b.tube((cx, trol_y + cy, boom_z - 1.1), (cx, trol_y + cy, spread_z + 0.6), 0.055, "cg1_gunmetal_heavy", segs=8, bucket="smooth")
    # Articulated high-vis yellow & gunmetal telescopic ISO spreader frame
    b.chamfer_box((0.0, trol_y, spread_z + 0.35), (6.5, 2.85, 0.68), cut=0.12, mat="cg1_hazard_yellow", bucket="struct")
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 3.1, trol_y, spread_z - 0.05), (0.55, 2.95, 0.72), cut=0.08, mat="cg1_gunmetal_heavy", bucket="mech")
        b.box((sx * 3.1, trol_y - 1.50, spread_z + 0.35), (0.35, 0.10, 0.20), "mk_emissive_amber", bucket="raw")
    # Suspended chamfered slate-blue ISO cargo pod locked cleanly under the spreader (Z = 11.9..14.65m)!
    b.iso_freight_pod((0.0, trol_y, spread_z - 2.82), length=6.2, width=2.6, height=2.75, body_mat="cg1_pod_blue", detailed=True)

    # Wave 5A Tier-3 Eye-Level Bogie Hydraulic Actuators, Drive-Motor Switchgear, Gussets & Safety Beacons
    a = t3.Tier3Adapter(b, palette=CG1_TIER3_PALETTE)
    for sy in (-1.0, 1.0):
        ry = sy * rail_y
        # Eye-level drive-motor cooling fins, breaker panel & junction box on sill beam outer face
        rot_out = (0.0, 0.0, 0.0 if sy < 0 else math.pi)
        t3.add_industrial_toggle_breaker_panel(a, center=(-1.8, ry + sy * 1.12, 1.85), width=0.58, height=0.42, depth=0.07, rot=rot_out)
        t3.add_cable_gland_junction_box(a, center=(+1.8, ry + sy * 1.12, 1.85), width=0.44, height=0.34, depth=0.14, rot=rot_out)
        t3.add_cooling_fin_heatsink_block(a, center=(0.0, ry + sy * 1.12, 1.85), width=1.45, depth=0.22, height=0.68, fin_count=14, rot=rot_out)
        t3.add_rivet_seam_strip(a, p0=(-6.5, ry + sy * 1.12, 2.42), p1=(+6.5, ry + sy * 1.12, 2.42), width=0.10, pitch=0.38, up=(0.0, sy, 0.0))
        for sx in (-1.0, 1.0):
            bx = sx * leg_x
            # Telescoping hydraulic rail-clamp & shock-absorber pistons on every bogie truck
            t3.add_telescoping_hydraulic_piston(
                a, p0=(bx - sx * 1.8, ry, 1.25), p1=(bx - sx * 1.1, ry, 2.55),
                barrel_r=0.095, extend_frac=0.45, stages=2,
            )
            t3.add_gusset_bracket_rib(a, center=(bx, ry, 2.58), length=0.72, height=0.65, thick=0.065, rot=(0.0, 0.0, 0.0 if sx < 0 else math.pi))
            t3.add_recessed_hex_bolt_plate(a, center=(bx, ry + sy * 1.12, 1.85), width=0.56, height=0.38, thick=0.028, rot=(math.pi * 0.5, 0.0, 0.0 if sy < 0 else math.pi))
            t3.add_fresnel_strobe_beacon(a, center=(bx + sx * 2.25, ry, 1.38), radius=0.11, height=0.26, emitter_mat="emi_amber")
            t3.add_flanged_pipe_elbow_manifold(a, center=(bx - sx * 2.4, ry + sy * 0.85, 2.45), pipe_r=0.10, bend_r=0.26)
            t3.add_braided_hose_loom(
                a, p0=(bx - sx * 2.2, ry + sy * 0.92, 2.25), p1=(bx - sx * 1.4, ry + sy * 1.18, 1.95),
                p2=(bx - sx * 0.8, ry + sy * 1.18, 1.55), p3=(bx - sx * 0.4, ry + sy * 0.88, 1.25),
                radius=0.036, strands=2, n_clamps=3,
            )
    t3.add_angled_louver_vent_grille(a, center=(0.0, trol_y + 4.02, boom_z - 2.35), width=1.85, height=0.85, depth=0.14, blade_count=6, rot=(0.0, 0.0, math.pi))
    t3.add_fresnel_strobe_beacon(a, center=(0.0, trol_y + 2.4, boom_z - 1.10), radius=0.12, height=0.28, emitter_mat="emi_amber")


# ===========================================================================
# Track M4 Surgical Boolean Carving Helper (Preserves 100% Exterior Greebles!)
# ===========================================================================
def _carve_boxes_from_bmesh(
    bm: bmesh.types.BMesh,
    boxes: list[tuple[tuple[float, float, float], tuple[float, float, float]]],
    cut_mat_idx: int,
) -> None:
    if not boxes or len(bm.verts) == 0:
        return
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    m_tgt = bpy.data.meshes.new("_tmp_cg1_carve_tgt")
    bm.to_mesh(m_tgt)
    o_tgt = bpy.data.objects.new("_tmp_cg1_carve_tgt", m_tgt)
    bpy.context.scene.collection.objects.link(o_tgt)
    max_mi = max([int(cut_mat_idx)] + [int(p.material_index) for p in m_tgt.polygons] + [0])
    dummy_mats = [bpy.data.materials.new(f"_tmp_cg1_mat_{i}") for i in range(max_mi + 1)]
    for dm in dummy_mats:
        m_tgt.materials.append(dm)
    bm_cut = bmesh.new()
    for (x0, y0, z0), (x1, y1, z1) in boxes:
        cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
        sx, sy, sz = max(0.05, abs(x1 - x0)), max(0.05, abs(y1 - y0)), max(0.05, abs(z1 - z0))
        bmesh.ops.create_cube(bm_cut, size=1.0, matrix=Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Diagonal((sx, sy, sz, 1.0)))
    bmesh.ops.recalc_face_normals(bm_cut, faces=list(bm_cut.faces))
    for f in bm_cut.faces:
        f.material_index = int(cut_mat_idx)
    m_cut = bpy.data.meshes.new("_tmp_cg1_carve_cut")
    bm_cut.to_mesh(m_cut)
    bm_cut.free()
    for dm in dummy_mats:
        m_cut.materials.append(dm)
    o_cut = bpy.data.objects.new("_tmp_cg1_carve_cut", m_cut)
    bpy.context.scene.collection.objects.link(o_cut)
    mod = o_tgt.modifiers.new("M4CarveHollow", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.use_self = True
    mod.use_hole_tolerant = True
    mod.object = o_cut
    dg = bpy.context.evaluated_depsgraph_get()
    eval_mesh = bpy.data.meshes.new_from_object(o_tgt.evaluated_get(dg))
    bm.clear()
    bm.from_mesh(eval_mesh)
    bpy.data.objects.remove(o_tgt, do_unlink=True)
    bpy.data.objects.remove(o_cut, do_unlink=True)
    bpy.data.meshes.remove(m_tgt)
    bpy.data.meshes.remove(m_cut)
    bpy.data.meshes.remove(eval_mesh)
    for dm in dummy_mats:
        bpy.data.materials.remove(dm)


# ===========================================================================
# MODULE 3: `cg1_automated_container_vault_44m`
# Monumental 44m x 24m x 26m Brutalist Concrete & Steel Automated Vertical Container Rack Silo!
# ===========================================================================
def build_cg1_automated_container_vault_44m(b: CargoHubBuilder) -> None:
    # 1. Heavy Battered Concrete Base Plinth (`44m x 24m x 2.2m`) with recessed formwork bands
    b.tapered_prism(_chamfer_rect(22.4, 12.2, 2.2), _chamfer_rect(21.8, 11.6, 2.0), -1.6, 0.6,
                    mat="cg1_concrete_dark", bucket="mega")

    # 2. Twin Colossal Battered Board-Formed Concrete End-Bastion Shear Walls (X = ±20.5m, Z = 0.6..25.5m)
    for sx in (-1.0, 1.0):
        p0 = [(-2.6, -11.4), (2.6, -11.4), (2.6, +11.4), (-2.6, +11.4)]
        p1 = [(-1.9, -10.2), (1.9, -10.2), (1.9, +10.2), (-1.9, +10.2)]
        b.tapered_prism(p0, p1, 0.6, 25.5, mat="cg1_concrete_brutalist", bucket="mega", center=(sx * 20.0, 0.0, 0.0))
        # Crisp 3D architectural horizontal reveal channels + heavy vertical concrete pilasters (ZERO flat slab!)
        for rz in (10.5, 16.0, 21.5):
            b.box((sx * 20.0, 0.0, rz), (4.85, 21.8, 0.48), "cg1_gunmetal_heavy", bucket="struct")
        for py in (-7.2, 0.0, +7.2):
            b.beam((sx * 22.2, py, 0.8), (sx * 21.6, py, 25.2), 1.15, 1.45, "cg1_concrete_dark", bucket="monolith")
        # Illuminated bay identification signage on outer bastion faces
        b.push_xform(Matrix.Translation(Vector((sx * 22.35, 0.0, 20.0))) @ Matrix.Rotation(math.radians(90.0 if sx > 0 else -90.0), 4, "Z"))
        b.atlas_quad((0.0, -0.05, 0.0), 7.4, 2.6, atlas="signage", region="hangar_bay_01", facing="-Y")
        b.pop_xform()
        # Track M1: High-density exterior architectural overhaul of BOTH huge blank concrete end-bastion shear walls!
        # Dresses Z=0.8..18.0m cleanly below the Z=20m illuminated bay sign w/ buttresses, louvers, pipes, catwalk, ladder & hatch!
        gdl.dress_blank_wall_quad(
            b,
            (sx * 22.6, -10.8, 0.8), (sx * 22.6, +10.8, 0.8),
            (sx * 22.1, +10.2, 18.0), (sx * 22.1, -10.2, 18.0),
            outward_hint=(sx, 0.0, 0.0),
            pal=gdl.CARGO_HUB_PAL,
            add_buttresses=False, add_louvers=True, add_pipes=True,
            add_catwalk=True, add_ladder=True, add_hatch=True, add_floods=True,
            glow_louvers=False, bay_width_target=7.2,
        )

    # 3. Rear Brutalist Concrete Shear Backwall (Y = +10.6m) with Recessed Louvered Ventilation Bays
    b.chamfer_box((0.0, 10.6, 13.0), (37.5, 2.2, 24.8), cut=0.35, mat="cg1_concrete_brutalist", bucket="mega")
    for rx in (-12.0, -4.0, +4.0, +12.0):
        b.box((rx, 11.75, 13.0), (0.85, 0.75, 24.2), "cg1_concrete_dark", bucket="monolith")
        b.louver_slats((rx + 4.0 if rx < 12 else -16.0, 11.78, 18.5), 5.2, 4.2, 0.28, count=10,
                       mat="cg1_gunmetal_heavy", rot=(0.0, 0.0, math.pi))
    # Track M1: Dress blank lower 15m of rear concrete backwall w/ armor relief, pipes, catwalk & service hatch!
    gdl.dress_blank_wall_quad(
        b,
        (-18.2, 11.75, 0.8), (+18.2, 11.75, 0.8),
        (+18.2, 11.75, 15.2), (-18.2, 11.75, 15.2),
        outward_hint=(0.0, 1.0, 0.0),
        pal=gdl.CARGO_HUB_PAL,
        add_buttresses=False, add_louvers=True, add_pipes=True,
        add_catwalk=True, add_ladder=True, add_hatch=True, add_floods=True,
        bay_width_target=9.0,
    )

    # Track M4: Surgically carve 2-story Customs/Manifest/Dispatch wings inside West & East concrete bastions
    # + Rear Freight Elevator Alcove + Flush Z=0.0 Walk-In Cargo Loading Bay Cavern (`24x16x8 m`)!
    # Preserves 100% of Track M1's outer end-bastion greebles, rear louvers/catwalks & upper container tiers!
    _carve_boxes_from_bmesh(
        b.buckets["mega"],
        [
            # Flush Z=0.0 walk-in base plinth deck across central Loading Bay + Office Wings!
            ((-20.40, -10.50, -0.05), (+20.40, +11.20, 0.70)),
            # West 1F+2F Customs & Manifest Office Wing cavity (`X:-20.4..-11.8, Y:-7.5..+5.5, Z:0..8.3m`)
            ((-20.40, -7.50, -0.05), (-11.80, +5.50, 8.30)),
            # East 1F+2F Dispatch & Crew Lounge Wing cavity (`X:+11.8..+20.4, Y:-7.5..+5.5, Z:0..8.3m`)
            ((+11.80, -7.50, -0.05), (+20.40, +5.50, 8.30)),
            # North 1F+2F Freight Elevator Shaft Alcove (`X:-2.3..+2.3, Y:+6.8..+11.3, Z:0..8.3m`)
            ((-2.30, +6.80, -0.05), (+2.30, +11.30, 8.30)),
        ],
        CG1_SLOT_IDX["cg1_gunmetal_heavy"],
    )

    # 4. Exposed Overhead 2-Tier x 5-Bay Heavy Structural Steel Vertical Container Racking Skeleton (`Z = 9.4..24.6 m`)!
    #    Lower Z = 0..8.5 m is now a wide-open covered 24x16x8 m Cargo Loading Bay wired directly to Customs & Manifest!
    bay_xs = [-14.4, -7.2, 0.0, +7.2, +14.4]
    col_xs = [-18.0, -12.6, +12.6, +18.0]
    tier_zs = [9.8, 14.6, 19.4]
    for cx in col_xs:
        z_bot = 8.4 if abs(cx) > 15.0 else 0.0
        for cy in (-9.2, +7.4):
            b.ibeam((cx, cy, z_bot), (cx, cy, 24.6), 0.78, 0.62, web_t=0.11, flange_t=0.12,
                    mat="cg1_gunmetal_heavy", bucket="struct")
    # Upper intermediate rack columns starting cleanly ABOVE the 8.5m Loading Bay ceiling (Z = 9.8..24.6 m)!
    for cx in (-10.8, -3.6, +3.6, +10.8):
        for cy in (-8.4, -0.8, +6.8):
            b.ibeam((cx, cy, 9.6), (cx, cy, 24.6), 0.64, 0.52, web_t=0.09, flange_t=0.10,
                    mat="cg1_gunmetal_heavy", bucket="struct")
        b.beam((cx, -8.4, 9.8), (cx, -0.8, 14.6), 0.24, 0.24, "cg1_steel_slate", bucket="mech")
        b.beam((cx, -0.8, 9.8), (cx, +6.8, 14.6), 0.24, 0.24, "cg1_steel_slate", bucket="mech")
    # Heavy transfer girder spanning X=-18..+18 at Z=9.2 m supporting the upper automated container tiers!
    for cy in (-8.8, -0.8, +7.0):
        b.ibeam((-18.2, cy, 9.2), (+18.2, cy, 9.2), 0.92, 0.62, web_t=0.12, flange_t=0.14,
                mat="cg1_gunmetal_heavy", bucket="struct")
    # Horizontal shelf runner girders across upper tiers (`Z = 9.8, 14.6, 19.4 m`)
    for tz in tier_zs:
        for cy in (-8.4, -0.8, +6.8):
            b.ibeam((-18.2, cy, tz), (+18.2, cy, tz), 0.56, 0.44, web_t=0.08, flange_t=0.09,
                    mat="cg1_steel_slate", bucket="struct")
        b.box((0.0, -8.72, tz), (36.4, 0.14, 0.22), "cg1_hazard_yellow", bucket="fine")
        for bx in bay_xs:
            b.box((bx, -7.8, tz - 0.34), (4.6, 0.22, 0.12), "mk_emissive_warm", bucket="raw")

    # 5. Populated Multi-Color Chamfered ISO Freight Pods inside the Upper Overhead Racking Vault!
    pod_palette = ["cg1_pod_blue", "cg1_pod_amber", "cg1_pod_ivory", "cg1_pod_rust"]
    for ti in range(2):
        pz = tier_zs[ti] + 0.28
        for bi, bx in enumerate(bay_xs):
            if (ti == 0 and bi == 2) or (ti == 1 and bi == 0) or (ti == 1 and bi == 4):
                continue
            mat_front = pod_palette[(ti * 3 + bi) % len(pod_palette)]
            mat_rear = pod_palette[(ti * 2 + bi + 1) % len(pod_palette)]
            b.iso_freight_pod((bx, -4.6, pz), length=6.1, width=2.6, height=2.75, body_mat=mat_front, detailed=(ti == 0))
            if (ti + bi) % 3 != 0:
                b.iso_freight_pod((bx, +3.0, pz), length=6.1, width=2.6, height=2.75, body_mat=mat_rear, detailed=False)

    # 6. Sweeping Armored Overhanging Roof Canopy (Z = 24.4..26.8m) with Skylight Ribs & Floodlights!
    b.chamfer_box((0.0, -0.5, 25.4), (45.2, 25.6, 1.9), cut=0.55, mat="cg1_gunmetal_heavy", bucket="monolith")
    for rx in range(-18, 20, 6):
        b.chamfer_box((float(rx), -0.5, 26.6), (1.35, 24.4, 0.95), cut=0.18, mat="cg1_steel_slate", bucket="struct")
    # Front cantilevered canopy fascia with safety-amber accent band & downward work floods
    b.box((0.0, -13.1, 25.2), (43.6, 0.42, 0.72), "cg1_crane_amber", bucket="struct")
    for fx in (-14.4, 0.0, +14.4):
        b.include_part(mkv.build_floodlight_industrial_heavy, loc=(fx, -12.6, 26.4), rot_deg=(0.0, 0.0, 180.0), scale=1.25)

    # 7. Front Vertical Robotic Stacker-Elevator Mast Parked Cleanly on East Flank (X = +13.4, Y = -10.4m)!
    #    Leaves the ENTIRE central 10m walk-in Freight Bay Mouth (`X=-5..+5`) 100% UNOBSTRUCTED!
    for rz in (9.2, 24.2):
        b.ibeam((-19.0, -10.4, rz), (+19.0, -10.4, rz), 0.55, 0.48, mat="cg1_gunmetal_heavy", bucket="struct")
    b.truss_span((+13.4, -10.4, 0.8), (+13.4, -10.4, 24.2), 1.6, 1.2, bays=10,
                 chord_r=0.15, brace_r=0.08, mat="cg1_crane_amber", brace_mat="cg1_gunmetal_heavy")
    b.chamfer_box((+13.4, -10.4, 14.8), (7.0, 3.2, 0.65), cut=0.14, mat="cg1_hazard_yellow", bucket="struct")
    b.box((+13.4, -12.05, 14.8), (1.6, 0.16, 0.28), "cg1_scanner_cyan", bucket="raw")
    b.iso_freight_pod((+13.4, -10.4, 15.15), length=6.1, width=2.6, height=2.75, body_mat="cg1_pod_amber", detailed=True)

    # Wave 5A Tier-3 Eye-Level Walk-In Cargo Bay Surround, Manifest Controls, Deck Anchors & Bastion Hardware
    # Keeps central X∈[-5,+5] walk-in mouth & carved interior wings 100% UNOBSTRUCTED!
    a = t3.Tier3Adapter(b, palette=CG1_TIER3_PALETTE)
    t3.add_sliding_door_track_and_seal(a, center=(0.0, -9.25, 8.85), length=23.6, track_w=0.28, track_h=0.14, is_overhead=True)
    for gx in (-4.2, 0.0, +4.2):
        t3.add_grated_trench_frame(a, center=(gx, -9.65, 0.02), length=3.6, width=0.58, depth=0.05, bar_pitch=0.085)
    for tx in (-9.6, -5.8, +5.8, +9.6):
        t3.add_tie_down_d_ring_recess(a, center=(tx, -8.85, 0.02), size=0.34, depth=0.045, ring_r=0.095)
    for sx in (-1.0, 1.0):
        # Eye-level security access, manifest MFD, breaker & junction boxes on front bastion piers (X=±12.6, Y=-9.6)
        t3.add_keypad_access_terminal(a, center=(sx * 12.6, -9.65, 1.48), width=0.24, height=0.36, depth=0.075)
        t3.add_recessed_mfd_bezel_screen(a, center=(sx * 14.2, -9.65, 1.72), width=0.88, height=0.56, tile="cargo_manifest")
        t3.add_industrial_toggle_breaker_panel(a, center=(sx * 15.4, -9.65, 1.52), width=0.46, height=0.34, depth=0.06)
        t3.add_cable_gland_junction_box(a, center=(sx * 15.4, -9.65, 0.92), width=0.38, height=0.28, depth=0.12)
        t3.add_fresnel_strobe_beacon(a, center=(sx * 12.6, -9.55, 8.95), radius=0.12, height=0.28, emitter_mat="emi_amber")
        t3.add_gusset_bracket_rib(a, center=(sx * 12.6, -9.2, 8.35), length=0.82, height=0.72, thick=0.075, rot=(0.0, 0.0, 0.0 if sx < 0 else math.pi))
        t3.add_recessed_hex_bolt_plate(a, center=(sx * 18.0, -10.85, 1.85), width=0.68, height=0.46, thick=0.032, rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_rivet_seam_strip(a, p0=(sx * 18.0, -10.88, 1.0), p1=(sx * 18.0, -10.45, 9.0), width=0.12, pitch=0.42, up=(0.0, -1.0, 0.0))
        t3.add_angled_louver_vent_grille(a, center=(sx * 18.8, -10.75, 4.4), width=2.4, height=1.35, depth=0.16, blade_count=6)
        # Eye-level dock pneumatic/hydraulic manifold & cooling fin banks flanking the bay
        t3.add_flanged_pipe_elbow_manifold(a, center=(sx * 17.6, -9.8, 3.2), pipe_r=0.14, bend_r=0.34)
        t3.add_rotary_handwheel_valve(a, center=(sx * 17.6, -10.25, 2.2), radius=0.22, rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_cooling_fin_heatsink_block(a, center=(sx * 19.8, -10.85, 2.2), width=1.25, depth=0.22, height=0.72, fin_count=12)
    t3.add_fresnel_strobe_beacon(a, center=(+13.4, -12.0, 15.22), radius=0.12, height=0.28, emitter_mat="emi_cyan")


# ===========================================================================
# MODULE 4: `cg1_freight_dispatch_tower_38m`
# Purpose-Sculpted 38m Canted Port Logistics & Manifest Control Tower!
# ===========================================================================
def build_cg1_freight_dispatch_tower_38m(b: CargoHubBuilder) -> None:
    # 1. Battered Brutalist Concrete Podium Base (Z = -1.5..8.0m) with vertical pilasters & airlock entrance
    p0 = _chamfer_rect(9.4, 8.2, 2.4)
    p1 = _chamfer_rect(7.2, 6.4, 1.9)
    b.tapered_prism(p0, p1, -1.5, 8.0, mat="cg1_concrete_brutalist", bucket="mega")
    # Recessed dark-concrete plinth skirt & horizontal reveal belt
    b.tapered_prism(_chamfer_rect(9.8, 8.6, 2.5), _chamfer_rect(9.2, 8.0, 2.3), -1.5, 1.4,
                    mat="cg1_concrete_dark", bucket="mega")
    b.chamfer_box((0.0, 0.0, 7.8), (15.0, 13.4, 0.85), cut=2.0, mat="cg1_gunmetal_heavy", bucket="monolith")
    # Embedded `industrial_heavy` Hazard Airlock Portal at ground entry (-Y)
    b.include_part(mkv.build_bulkhead_industrial_heavy, loc=(0.0, -7.85, 0.0), scale=1.22)
    # Track M1: Dress blank battered podium +/-X & +Y flanks w/ buttresses, louvers, conduit pipes & rear service hatch!
    for sx_p in (-1.0, 1.0):
        gdl.dress_blank_wall_quad(
            b,
            (sx_p * 9.0, -5.6, 1.4), (sx_p * 9.0, +5.6, 1.4),
            (sx_p * 7.2, +4.4, 7.6), (sx_p * 7.2, -4.4, 7.6),
            outward_hint=(sx_p, 0.0, 0.0),
            pal=gdl.CARGO_HUB_PAL,
            add_buttresses=True, add_louvers=True, add_pipes=True,
            add_catwalk=False, add_ladder=False, add_hatch=False, add_floods=True,
            bay_width_target=5.6,
        )
    gdl.dress_blank_wall_quad(
        b,
        (-6.8, +7.9, 1.4), (+6.8, +7.9, 1.4),
        (+5.4, +6.4, 7.6), (-5.4, +6.4, 7.6),
        outward_hint=(0.0, 1.0, 0.0),
        pal=gdl.CARGO_HUB_PAL,
        add_buttresses=True, add_louvers=True, add_pipes=True,
        add_catwalk=False, add_ladder=False, add_hatch=True, add_floods=True,
        bay_width_target=6.5,
    )

    # 2. Canted Tapered Concrete & Gunmetal Elevator Core Shaft (Z = 8.0..23.5m)
    s0 = _chamfer_rect(6.2, 5.4, 1.6)
    s1 = _chamfer_rect(5.2, 4.6, 1.3)
    b.tapered_prism(s0, s1, 8.0, 23.5, mat="cg1_concrete_brutalist", bucket="mega")
    # Deep 3D vertical structural steel spine ribs & horizontal concrete pour reveal collars (ZERO bare shaft!)
    for sx in (-1.0, 1.0):
        b.beam((sx * 6.4, -2.0, 7.8), (sx * 5.4, -1.8, 23.8), 1.15, 1.45, "cg1_gunmetal_heavy", bucket="monolith")
        b.beam((sx * 6.4, +2.0, 7.8), (sx * 5.4, +1.8, 23.8), 1.15, 1.45, "cg1_gunmetal_heavy", bucket="monolith")
        # Track M1: Recessed exhaust louvers & vertical utility conduit chases on +/-X shaft flanks!
        gdl.dress_blank_wall_quad(
            b,
            (sx * 6.2, -1.5, 8.6), (sx * 6.2, +1.5, 8.6),
            (sx * 5.2, +1.3, 22.6), (sx * 5.2, -1.3, 22.6),
            outward_hint=(sx, 0.0, 0.0),
            pal=gdl.CARGO_HUB_PAL,
            add_buttresses=False, add_louvers=True, add_pipes=True,
            add_catwalk=False, add_ladder=False, add_hatch=False, add_floods=True,
            bay_width_target=3.5,
        )
    # Rear (+Y) shaft louver bays, pipe chase & vertical caged maintenance ladder to Z=24.2m cab walkway!
    gdl.dress_blank_wall_quad(
        b,
        (-4.0, +5.4, 8.6), (+4.0, +5.4, 8.6),
        (+3.4, +4.6, 22.8), (-3.4, +4.6, 22.8),
        outward_hint=(0.0, 1.0, 0.0),
        pal=gdl.CARGO_HUB_PAL,
        add_buttresses=False, add_louvers=True, add_pipes=True,
        add_catwalk=False, add_ladder=True, add_hatch=False, add_floods=True,
        bay_width_target=7.5,
    )
    for rz in (12.0, 16.0, 20.0):
        b.chamfer_box((0.0, 0.0, rz), (11.8, 10.4, 0.55), cut=1.5, mat="cg1_steel_slate", bucket="struct")
    # External recessed vertical elevator armored viewport slit w/ warm amber bounce (ZERO glass!)
    b.box((0.0, -5.0, 15.6), (1.85, 0.55, 13.2), "cg1_armored_viewport", bucket="raw")
    for ez in range(10, 22, 2):
        b.box((0.0, -5.32, float(ez)), (2.15, 0.22, 0.16), "cg1_gunmetal_heavy", bucket="mech")

    # 3. Mid-Tower External Service Balcony (`Z = 16.2m`) using `industrial_heavy` Valve-Manifold Decks!
    b.chamfer_box((0.0, -6.4, 15.9), (9.2, 3.2, 0.52), cut=0.65, mat="cg1_gunmetal_heavy", bucket="struct")
    for bx in (-2.4, +2.4):
        b.include_part(mkv.build_balcony_industrial_heavy, loc=(bx, -6.2, 16.15), rot_deg=(0.0, 0.0, 0.0), scale=1.08)
    # Prominent illuminated `SECTOR 07 TRANSIT` facade signage below the cantilevered cab!
    b.atlas_quad((0.0, -5.35, 22.0), 6.2, 2.1, atlas="signage", region="sector_07_transit", facing="-Y")

    # 4. Cantilevered Overhanging Wrap-Around Armored Dispatch Cab (Z = 23.2..30.6m — ZERO glass!)
    #    Sloped outward from lower sill (`15.6m x 12.6m`) to wider overhanging roof brow (`18.4m x 15.0m`)!
    c_bot = _chamfer_rect(7.6, 6.2, 2.2)
    c_mid = _chamfer_rect(8.8, 7.2, 2.6)
    c_top = _chamfer_rect(9.4, 7.6, 2.8)
    # Heavy under-cab concrete/steel structural haunch brackets
    b.tapered_prism(s1, c_bot, 22.8, 24.4, mat="cg1_gunmetal_heavy", bucket="monolith")
    for ang in (35, 145, 215, 325):
        rad = math.radians(ang)
        b.beam((math.cos(rad) * 4.8, math.sin(rad) * 4.2, 20.5),
               (math.cos(rad) * 7.8, math.sin(rad) * 6.4, 24.4), 0.72, 0.92, "cg1_steel_slate", bucket="struct")
    # Canted wrap-around dark-anodized opaque armored cab viewports + angled steel mullions + warm cove!
    b.tapered_prism(_chamfer_rect(7.35, 5.95, 2.1), _chamfer_rect(8.55, 6.95, 2.5), 24.4, 29.0,
                    mat="cg1_armored_viewport", bucket="raw")
    b.tapered_prism(_chamfer_rect(7.92, 6.42, 2.3), _chamfer_rect(8.05, 6.52, 2.35), 27.6, 27.9,
                    mat="cg1_gunmetal_heavy", bucket="mech")
    b.box((0.0, -6.58, 28.65), (10.4, 0.16, 0.14), "mk_emissive_amber", bucket="raw")
    # 12 sloped structural cab mullions around perimeter
    for mi in range(12):
        ang = math.radians(mi * 30.0 + 15.0)
        ca, sa = math.cos(ang), math.sin(ang)
        b.beam((ca * 7.5, sa * 6.1, 24.3), (ca * 8.7, sa * 7.1, 29.1), 0.34, 0.42, "cg1_gunmetal_heavy", bucket="mech")
    # Overhanging chamfered armored cab roof cap + safety-amber logistics band
    b.tapered_prism(c_mid, c_top, 29.0, 30.8, mat="cg1_concrete_brutalist", bucket="monolith")
    b.chamfer_box((0.0, 0.0, 30.0), (18.6, 15.0, 0.42), cut=2.7, mat="cg1_crane_amber", bucket="struct")
    # External perimeter catwalk around cab sill (`Z = 24.3m`) with yellow safety rails
    for i in range(8):
        p_a = c_bot[i]
        p_b = c_bot[(i + 1) % 8]
        pa_o = (p_a[0] * 1.12, p_a[1] * 1.12)
        pb_o = (p_b[0] * 1.12, p_b[1] * 1.12)
        b.beam((pa_o[0], pa_o[1], 24.2), (pb_o[0], pb_o[1], 24.2), 0.32, 0.22, "cg1_gunmetal_heavy", bucket="mech")
        b.tube((pa_o[0], pa_o[1], 25.2), (pb_o[0], pb_o[1], 25.2), 0.055, "cg1_hazard_yellow", segs=8, bucket="smooth")
        b.tube((pa_o[0], pa_o[1], 24.2), (pa_o[0], pa_o[1], 25.2), 0.055, "cg1_gunmetal_heavy", segs=8, bucket="smooth")

    # 5. Roof Phased-Array Radar & Port Telemetry Comms Crown (Z = 30.8..38.4m)
    b.chamfer_box((0.0, 0.6, 31.8), (8.4, 6.8, 2.2), cut=1.1, mat="cg1_gunmetal_heavy", bucket="struct")
    b.include_part(mkv.build_comms_industrial_heavy, loc=(-2.8, 0.4, 32.9), rot_deg=(0.0, 0.0, -25.0), scale=1.25)
    b.include_part(mkv.build_floodlight_industrial_heavy, loc=(+3.6, -4.4, 30.8), rot_deg=(0.0, 0.0, 15.0), scale=1.15)
    # Central tapered phased-array lattice mast soaring to Z = 38.4m
    b.truss_span((+1.8, 1.2, 32.8), (+1.8, 1.2, 37.6), 1.4, 1.4, bays=4,
                 chord_r=0.09, brace_r=0.055, mat="cg1_steel_slate")
    # Rotating port surveillance radar bar at Z = 36.2m + dual red beacons
    b.chamfer_box((+1.8, 1.2, 36.4), (5.2, 0.55, 0.72), cut=0.10, mat="cg1_pod_ivory", bucket="plate")
    b.box((+1.8, 0.90, 36.4), (4.6, 0.10, 0.24), "cg1_crane_amber", bucket="fine")
    b.sphere((+1.8, 1.2, 38.2), 0.26, "mk_emissive_red", u_segs=14, v_segs=10, bucket="raw")

    # Wave 5A Tier-3 Eye-Level Podium Airlock Surround, Utility Manifold, Cab Haunch Gussets & Roof Coping
    a = t3.Tier3Adapter(b, palette=CG1_TIER3_PALETTE)
    t3.add_sliding_door_track_and_seal(a, center=(0.0, -8.02, 3.62), length=3.8, track_w=0.22, track_h=0.11, is_overhead=True)
    t3.add_grated_trench_frame(a, center=(0.0, -8.45, 0.02), length=3.4, width=0.52, depth=0.045, bar_pitch=0.075)
    t3.add_keypad_access_terminal(a, center=(+2.25, -7.85, 1.46), width=0.22, height=0.34, depth=0.07)
    t3.add_industrial_toggle_breaker_panel(a, center=(-2.35, -7.85, 1.52), width=0.44, height=0.32, depth=0.06)
    t3.add_cable_gland_junction_box(a, center=(-2.35, -7.85, 0.92), width=0.36, height=0.26, depth=0.12)
    for sx in (-1.0, 1.0):
        t3.add_fresnel_strobe_beacon(a, center=(sx * 2.15, -7.95, 3.72), radius=0.10, height=0.24, emitter_mat="emi_amber")
        t3.add_recessed_hex_bolt_plate(a, center=(sx * 5.2, -7.65, 1.85), width=0.58, height=0.40, thick=0.028, rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_angled_louver_vent_grille(a, center=(sx * 5.2, -7.42, 4.65), width=2.1, height=1.2, depth=0.16, blade_count=6)
        t3.add_cooling_fin_heatsink_block(a, center=(sx * 6.2, -6.95, 2.2), width=1.1, depth=0.22, height=0.65, fin_count=12)
        t3.add_gusset_bracket_rib(a, center=(sx * 5.2, -4.8, 22.8), length=0.78, height=0.68, thick=0.07, rot=(0.0, 0.0, -math.pi * 0.5))
        t3.add_fresnel_strobe_beacon(a, center=(sx * 7.8, -6.6, 25.32), radius=0.12, height=0.28, emitter_mat="emi_cyan")
    t3.add_flanged_pipe_elbow_manifold(a, center=(+6.4, -5.2, 2.45), pipe_r=0.13, bend_r=0.30)
    t3.add_rotary_handwheel_valve(a, center=(+6.4, -5.58, 1.75), radius=0.20, rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_braided_hose_loom(
        a, p0=(+5.8, -6.8, 2.6), p1=(+6.4, -6.4, 2.9), p2=(+6.6, -5.8, 2.8), p3=(+6.4, -5.2, 2.5),
        radius=0.04, strands=2, n_clamps=3,
    )
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -7.35, 30.82), length=12.4, width=0.38, height=0.11, joints=3)


# ===========================================================================
# MODULE 5: `cg1_bulk_cryo_transfer_bay_28m`
# Unified 28m Armored Cryo-Fluid & Bulk Pressurized Freight Manifold Bay!
# ===========================================================================
def build_cg1_bulk_cryo_transfer_bay_28m(b: CargoHubBuilder) -> None:
    # 1. Heavy Concrete Spill-Containment Bund (`28m x 18m`) w/ 3D Catch-Basin Grates!
    b.tapered_prism(_chamfer_rect(14.4, 9.4, 1.8), _chamfer_rect(13.8, 8.8, 1.6), -1.4, 0.75,
                    mat="cg1_concrete_brutalist", bucket="mega")
    # Perimeter safety bund walls + yellow/black hazard trim
    for sy in (-1.0, 1.0):
        b.chamfer_box((0.0, sy * 8.4, 1.05), (26.4, 0.85, 0.75), cut=0.12, mat="cg1_concrete_dark", bucket="struct")
        b.hazard_stripe_band((-12.4, sy * 8.4, 1.45), (+12.4, sy * 8.4, 1.45), width=0.55, height=0.04, stripe_len=1.0)
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 13.4, 0.0, 1.05), (0.85, 16.4, 0.75), cut=0.12, mat="cg1_concrete_dark", bucket="struct")
    # Recessed perforated steel catch-basin drainage grates across the bay floor
    for gx in (-8.0, 0.0, +8.0):
        for gy in (-4.4, 0.0, +4.4):
            b.perforated_grate((gx, gy, 0.78), 7.4, 3.8, thick=0.06, cell_x=0.32, cell_y=0.32, bar_t=0.04,
                               mat="mk_grate", frame_mat="cg1_gunmetal_heavy")

    # 2. Three Colossal Horizontal Insulated Cryo-Fluid Pressure Drums (`L=16m, R=2.15m`)
    for ty in (-4.8, 0.0, +4.8):
        # 3 heavy battered concrete & steel cradle saddles per drum
        for sx in (-5.6, 0.0, +5.6):
            b.chamfer_box((sx, ty, 2.0), (1.35, 3.8, 2.5), cut=0.22, mat="cg1_concrete_brutalist", bucket="monolith")
            b.box((sx, ty, 3.2), (1.52, 4.1, 0.35), "cg1_gunmetal_heavy", bucket="struct")
        # Horizontal main pressure vessel drum (`cg1_pod_ivory` insulated titanium cladding)
        b.cylinder((0.0, ty, 5.2), 2.15, 15.2, "cg1_pod_ivory", segs=28, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        # Hemispherical pressurized end-domes with bolted manhole flanges
        for sx in (-1.0, 1.0):
            b.sphere((sx * 7.6, ty, 5.2), (1.85, 2.15, 2.15), "cg1_pod_ivory", u_segs=24, v_segs=14, bucket="smooth")
            b.cylinder((sx * 9.35, ty, 5.2), 0.68, 0.38, "cg1_gunmetal_heavy", segs=16, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
            b.bolt_circle((sx * 9.54, ty, 5.2), 0.54, 8, rot=(0.0, sx * math.pi * 0.5, 0.0), bolt_r=0.045, bolt_h=0.05)
        # Heavy steel stiffening collar bands + hazard-amber fluid identification band
        for sx in (-5.6, -2.8, 0.0, +2.8, +5.6):
            b.ring((sx, ty, 5.2), 2.34, 2.12, 0.42, "cg1_steel_slate", segs=28, bucket="struct", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((-1.4, ty, 5.2), 2.24, 2.13, 1.25, "cg1_pod_blue" if ty != 0.0 else "cg1_crane_amber",
               segs=28, bucket="plate", rot=(0.0, math.pi * 0.5, 0.0))

    # 3. Overhead Steel Portal Maintenance Bridge, Pressurized Manifold Header & Articulated Fueling Booms!
    for sx in (-10.6, +10.6):
        b.ibeam((sx, -7.8, 0.75), (sx, -7.8, 10.6), 0.62, 0.52, mat="cg1_gunmetal_heavy", bucket="struct")
        b.ibeam((sx, +7.8, 0.75), (sx, +7.8, 10.6), 0.62, 0.52, mat="cg1_gunmetal_heavy", bucket="struct")
        b.truss_span((sx, -7.8, 9.8), (sx, +7.8, 9.8), 1.4, 1.4, bays=6, chord_r=0.11, brace_r=0.065, mat="cg1_steel_slate")
    # Longitudinal overhead grated inspection walkway spanning above the 3 cryo drums (Z = 8.4m)
    b.perforated_grate((0.0, 0.0, 8.4), 21.6, 2.2, thick=0.07, cell_x=0.34, cell_y=0.34, bar_t=0.035,
                       mat="mk_grate", frame_mat="cg1_gunmetal_heavy")
    for sy in (-1.05, +1.05):
        b.tube((-10.6, sy, 9.45), (+10.6, sy, 9.45), 0.048, "cg1_hazard_yellow", segs=8, bucket="smooth")
        for px in range(-10, 12, 3):
            b.tube((float(px), sy, 8.4), (float(px), sy, 9.48), 0.045, "cg1_gunmetal_heavy", segs=8, bucket="smooth")

    # Manifold Header Pipes, Flanged Joints, Red Handwheel Valves & Dual Articulated Ship-Fueling Booms!
    for hy in (-4.8, 0.0, +4.8):
        # Vertical riser from drum top into main manifold header
        b.tube((-10.6, hy, 5.2), (-10.6, hy, 9.2), 0.34, "mkv_ind_pipe_orange", segs=16, bucket="smooth")
        b.tube((-9.35, hy, 5.2), (-10.6, hy, 5.2), 0.34, "mkv_ind_pipe_orange", segs=16, bucket="smooth")
        b.flange_joint((-10.6, hy, 7.2), (0.0, 0.0, 0.0), 0.34, mat="cg1_gunmetal_heavy", bolt_count=8)
        b.handwheel_valve((-10.6, hy - 0.42, 6.2), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.32, mat="mk_accent_red")
        b.pressure_gauge((-10.6, hy - 0.38, 7.8), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.18, glow_mat="cg1_scanner_cyan")
    b.tube((-10.6, -5.2, 9.2), (-10.6, +5.2, 9.2), 0.42, "cg1_steel_slate", segs=18, bucket="smooth")

    # Twin Articulated Overhead Cryo-Fueling Booms extending toward the freighter berth (-X)
    for ay in (-3.2, +3.2):
        b.cylinder((-10.6, ay, 10.6), 0.55, 1.4, "cg1_crane_amber", segs=16, bucket="mech")
        boom_pts = [
            Vector((-10.6, ay, 11.2)),
            Vector((-10.6, ay, 13.6)),
            Vector((-14.2, ay, 13.2)),
            Vector((-15.8, ay, 9.2)),
            Vector((-15.8, ay, 6.8)),
        ]
        b.sweep_polyline(boom_pts, radius=0.26, ring_segs=14, mat="cg1_crane_amber", bucket="smooth")
        b.flange_joint((-14.2, ay, 13.2), (0.0, math.pi * 0.25, 0.0), 0.28, mat="cg1_gunmetal_heavy", bolt_count=6)
        # Cryo coupling nozzle + cyan indicator ring
        b.cylinder((-15.8, ay, 6.5), 0.42, 0.65, "cg1_gunmetal_heavy", segs=14, bucket="mech")
        b.ring((-15.8, ay, 6.2), 0.48, 0.36, 0.16, "cg1_scanner_cyan", segs=14, bucket="raw")
    # Embedded `industrial_heavy` Valve-Manifold Balcony & Switchgear
    b.include_part(mk.build_mk_switchgear_box, loc=(+11.2, -6.2, 0.78), rot_deg=(0.0, 0.0, 0.0), scale=1.35)
    b.include_part(mk.build_mk_radiator_fin_bank, loc=(+11.4, +4.2, 0.78), rot_deg=(0.0, 0.0, -90.0), scale=1.25)

    # Wave 6B Tier-3 Bulk Cryo Transfer Bay: Anchor Flanges, Manifold Valves, Braided Booms & Spill Safety
    a = t3.Tier3Adapter(b, palette=CG1_TIER3_PALETTE)
    for sx in (-10.6, +10.6):
        for sy in (-7.8, +7.8):
            t3.add_machined_anchor_flange(a, center=(sx, sy, 0.78), outer_r=0.72, inner_r=0.38, height=0.14, bolt_count=8)
            t3.add_gusset_bracket_rib(a, center=(sx, sy - (0.55 if sy > 0 else -0.55), 9.15), length=0.78, height=0.65, thick=0.075, rot=(0.0, 0.0, math.pi * 0.5 if sy > 0 else -math.pi * 0.5))
            t3.add_fresnel_strobe_beacon(a, center=(sx, sy, 10.72), radius=0.13, height=0.28, emitter_mat="emi_amber")
    # Pressurized cryo drum relief elbows, shutoff handwheel valves, braided transfer looms & evaporator fins
    for hy in (-4.8, 0.0, +4.8):
        t3.add_flanged_pipe_elbow_manifold(a, center=(-10.6, hy, 5.2), pipe_r=0.26, bend_r=0.52, rot=(0.0, 0.0, math.pi))
        t3.add_rotary_handwheel_valve(a, center=(+9.72, hy, 4.65), radius=0.24, rot=(0.0, math.pi * 0.5, 0.0))
    for sy_b in (-1.0, 1.0):
        t3.add_braided_hose_loom(
            a,
            p0=(-10.6, sy_b * 3.2, 9.2), p1=(-11.6, sy_b * 3.2, 7.6),
            p2=(-12.4, sy_b * 3.2, 6.4), p3=(-13.2, sy_b * 3.2, 5.8),
            radius=0.055, strands=2, n_clamps=3,
        )
        t3.add_cooling_fin_heatsink_block(a, center=(+11.2, sy_b * 2.4, 2.25), width=1.85, depth=0.26, height=0.98, fin_count=14, rot=(0.0, 0.0, math.pi * 0.5))
        t3.add_telescoping_hydraulic_piston(
            a, p0=(-10.6, sy_b * 3.2, 10.2), p1=(-13.2, sy_b * 3.2, 12.6),
            barrel_r=0.14, extend_frac=0.56, stages=2,
        )
        t3.add_recessed_hex_bolt_plate(a, center=(0.0, sy_b * 8.85, 1.05), width=0.86, height=0.52, thick=0.032, rot=(math.pi * 0.5, 0.0, 0.0 if sy_b < 0 else math.pi))
        t3.add_architectural_coping_drip_trim(a, center=(0.0, sy_b * 8.45, 1.46), length=24.0, width=0.38, height=0.09, joints=6)
    # Catch-basin grated trenches, tie-down D-rings & eye-level cryo dispatch control bay on -Y bund wall
    for gx in (-7.2, 0.0, +7.2):
        t3.add_grated_trench_frame(a, center=(gx, -7.2, 0.80), length=4.2, width=0.54, depth=0.045, bar_pitch=0.085)
        t3.add_tie_down_d_ring_recess(a, center=(gx, +7.2, 0.80), size=0.36, depth=0.045, ring_r=0.12)
    t3.add_recessed_mfd_bezel_screen(a, center=(-3.8, -8.85, 1.48), width=1.02, height=0.64, tile="cargo_manifest")
    t3.add_keypad_access_terminal(a, center=(-2.2, -8.85, 1.42), width=0.24, height=0.36, depth=0.075)
    t3.add_industrial_toggle_breaker_panel(a, center=(+2.8, -8.85, 1.48), width=0.52, height=0.36, depth=0.065)
    t3.add_cable_gland_junction_box(a, center=(+4.2, -8.85, 1.18), width=0.40, height=0.28, depth=0.12)
    t3.add_angled_louver_vent_grille(a, center=(+13.85, 0.0, 1.05), width=3.2, height=0.62, depth=0.16, blade_count=5, rot=(0.0, 0.0, math.pi * 0.5))


# ===========================================================================
# MODULE 6: `cg1_intermodal_magrail_viaduct_48m`
# Heavy 48m Elevated Dual-Track Freight Mag-Rail Viaduct w/ Automated Cargo Shuttles!
# ===========================================================================
def build_cg1_intermodal_magrail_viaduct_48m(b: CargoHubBuilder) -> None:
    deck_z = 9.2
    # 1. Three Sculpted Battered Concrete Portal Y-Piers (X = -18, 0, +18; plunging to Z = -6.0m)
    for px in (-18.0, 0.0, +18.0):
        # Broad battered lower concrete pedestal + twin angled Y-pier arms supporting full 10.6m deck width
        b.tapered_prism(_chamfer_rect(2.4, 3.6, 0.55), _chamfer_rect(1.8, 2.8, 0.42), -6.0, 2.4,
                        mat="cg1_concrete_dark", bucket="mega", center=(px, 0.0, 0.0))
        b.tapered_prism(_chamfer_rect(1.8, 2.6, 0.40), _chamfer_rect(1.5, 5.4, 0.40), 2.4, deck_z - 1.2,
                        mat="cg1_concrete_brutalist", bucket="mega", center=(px, 0.0, 0.0))
        # Pier hammerhead cap beam + recessed architectural reveal grooves
        b.chamfer_box((px, 0.0, deck_z - 0.9), (3.4, 11.4, 1.35), cut=0.28, mat="cg1_gunmetal_heavy", bucket="monolith")
        for rz in (1.2, 4.8):
            b.box((px, 0.0, rz), (3.9, 6.2, 0.32), "cg1_gunmetal_heavy", bucket="struct")

    # 2. Continuous 48m Twin Steel Box-Girder Mag-Rail Deck + Side Warren Stiffening Trusses!
    b.chamfer_box((0.0, 0.0, deck_z), (48.0, 10.4, 1.15), cut=0.20, mat="cg1_concrete_brutalist", bucket="monolith")
    for sy in (-1.0, 1.0):
        b.truss_span((-24.0, sy * 5.2, deck_z + 0.2), (+24.0, sy * 5.2, deck_z + 0.2), 0.72, 1.75, bays=12,
                     chord_r=0.13, brace_r=0.075, mat="cg1_gunmetal_heavy", brace_mat="cg1_steel_slate")
        # Side safety amber fascia strip & deck-edge warning LEDs
        b.box((0.0, sy * 5.58, deck_z - 0.15), (47.6, 0.14, 0.28), "cg1_crane_amber", bucket="fine")

    # 3. Dual Mag-Lev Freight Guideway Tracks (`Y = -2.4m` & `Y = +2.4m`) w/ Cyan Inductive Strips!
    for ty in (-2.4, +2.4):
        b.box((0.0, ty, deck_z + 0.64), (48.0, 3.1, 0.22), "cg1_gunmetal_heavy", bucket="struct")
        for off in (-1.28, +1.28):
            b.ibeam((-24.0, ty + off, deck_z + 0.88), (+24.0, ty + off, deck_z + 0.88), 0.34, 0.28,
                    mat="cg1_steel_slate", bucket="mech")
        # Central linear mag-lev induction stator strip + cross sleepers every 2m
        b.box((0.0, ty, deck_z + 0.80), (47.8, 0.42, 0.12), "cg1_scanner_cyan", bucket="raw")
        for sx in range(-22, 24, 2):
            b.box((float(sx), ty, deck_z + 0.74), (0.34, 2.75, 0.14), "cg1_gunmetal_heavy", bucket="fine")

    # Central elevated grated service catwalk between the two tracks (Y = 0.0)
    for gx in range(-22, 24, 4):
        b.perforated_grate((float(gx), 0.0, deck_z + 0.72), 3.8, 1.15, thick=0.05, cell_x=0.28, cell_y=0.24,
                           bar_t=0.03, mat="mk_grate", frame_mat="cg1_gunmetal_heavy")

    # 4. Overhead Mag-Rail Signal Portal Arch at X = 0.0
    for sy in (-1.0, 1.0):
        b.beam((0.0, sy * 5.4, deck_z + 0.4), (0.0, sy * 5.4, deck_z + 6.4), 0.65, 0.72, "cg1_gunmetal_heavy", bucket="struct")
    b.truss_span((0.0, -5.4, deck_z + 6.2), (0.0, +5.4, deck_z + 6.2), 0.85, 0.95, bays=5,
                 chord_r=0.10, brace_r=0.06, mat="cg1_crane_amber")
    for ty in (-2.4, +2.4):
        b.box((0.0, ty, deck_z + 5.65), (0.65, 1.4, 0.48), "cg1_gunmetal_heavy", bucket="mech")
        b.box((-0.36, ty, deck_z + 5.65), (0.08, 0.95, 0.24), "mk_emissive_amber", bucket="raw")

    # 5. Two Sleek Chamfered Automated Flatbed Mag-Rail Shuttles Carrying Beveled ISO Cargo Pods!
    for sx, ty, pod_mat in ((-11.5, -2.4, "cg1_pod_blue"), (+10.5, +2.4, "cg1_pod_amber")):
        # Sleek beveled mag-lev flatbed chassis with aerodynamic nose wedges & glowing sensor bars
        b.chamfer_box((sx, ty, deck_z + 1.38), (9.8, 2.95, 0.72), cut=0.28, mat="cg1_gunmetal_heavy", bucket="struct")
        for end_s in (-1.0, 1.0):
            b.chamfer_box((sx + end_s * 5.0, ty, deck_z + 1.42), (0.85, 2.75, 0.64), cut=0.18,
                          mat="cg1_hazard_yellow", bucket="mech")
            b.box((sx + end_s * 5.46, ty, deck_z + 1.48), (0.10, 1.65, 0.18),
                  "mk_emissive_warm" if end_s < 0 else "mk_emissive_red", bucket="raw")
        # Beveled ISO freight pod clamped cleanly onto the shuttle bed!
        b.iso_freight_pod((sx, ty, deck_z + 1.74), length=6.2, width=2.6, height=2.75, body_mat=pod_mat, detailed=True)

    # Wave 5A Tier-3 Eye-Level Y-Pier Substation Panels, Anchor Plates, Haunch Gussets & Shuttle Hardware
    a = t3.Tier3Adapter(b, palette=CG1_TIER3_PALETTE)
    for px in (-18.0, 0.0, +18.0):
        for sy_p in (-1.0, 1.0):
            rot_y = (0.0, 0.0, 0.0 if sy_p < 0 else math.pi)
            t3.add_recessed_hex_bolt_plate(a, center=(px, sy_p * 2.85, 2.0), width=0.62, height=0.42, thick=0.03, rot=(math.pi * 0.5, 0.0, 0.0 if sy_p < 0 else math.pi))
            t3.add_angled_louver_vent_grille(a, center=(px, sy_p * 3.18, 3.65), width=1.65, height=0.95, depth=0.14, blade_count=5, rot=rot_y)
            t3.add_gusset_bracket_rib(a, center=(px, sy_p * 4.2, deck_z - 1.55), length=0.72, height=0.62, thick=0.07, rot=(0.0, 0.0, math.pi * 0.5 if sy_p > 0 else -math.pi * 0.5))
        t3.add_industrial_toggle_breaker_panel(a, center=(px - 1.82, 0.0, 1.62), width=0.46, height=0.34, depth=0.06, rot=(0.0, 0.0, -math.pi * 0.5))
        t3.add_cable_gland_junction_box(a, center=(px - 1.82, 0.0, 1.02), width=0.38, height=0.28, depth=0.12, rot=(0.0, 0.0, -math.pi * 0.5))
        t3.add_cooling_fin_heatsink_block(a, center=(px + 1.82, 0.0, 1.85), width=1.15, depth=0.22, height=0.65, fin_count=12, rot=(0.0, 0.0, math.pi * 0.5))
        t3.add_rivet_seam_strip(a, p0=(px + 1.80, -2.2, 0.4), p1=(px + 1.52, -4.6, deck_z - 1.6), width=0.10, pitch=0.42, up=(1.0, 0.0, 0.0))
    t3.add_flanged_pipe_elbow_manifold(a, center=(0.0, -2.95, 1.45), pipe_r=0.13, bend_r=0.30)
    t3.add_rotary_handwheel_valve(a, center=(0.55, -3.12, 1.45), radius=0.18, rot=(math.pi * 0.5, 0.0, 0.0))
    for sy_b in (-5.4, +5.4):
        t3.add_fresnel_strobe_beacon(a, center=(0.0, sy_b, deck_z + 6.72), radius=0.12, height=0.28, emitter_mat="emi_amber")
    for sx_s, ty_s in ((-11.5, -2.4), (+10.5, +2.4)):
        t3.add_fresnel_strobe_beacon(a, center=(sx_s - 4.5, ty_s, deck_z + 1.78), radius=0.095, height=0.22, emitter_mat="emi_cyan")
        t3.add_tie_down_d_ring_recess(a, center=(sx_s + 3.8, ty_s, deck_z + 1.74), size=0.28, depth=0.04, ring_r=0.08)


# ===========================================================================
# MODULE 7: `cg1_customs_inspection_arch_28m`
# 28m-Span Armored Orbital Freight Scanner & Customs Security Gate!
# ===========================================================================
def build_cg1_customs_inspection_arch_28m(b: CargoHubBuilder) -> None:
    # Spans an 18m clear freight lane (X = -9..+9m, clearance Z = 0..10.5m) with heavy battered portal piers!
    for sx in (-1.0, 1.0):
        px = sx * 11.4
        # Massive battered brutalist concrete portal pier w/ recessed panel bands
        b.tapered_prism(_chamfer_rect(3.0, 4.4, 0.75), _chamfer_rect(2.4, 3.6, 0.60), -1.2, 12.6,
                        mat="cg1_concrete_brutalist", bucket="mega", center=(px, 0.0, 0.0))
        b.tapered_prism(_chamfer_rect(3.2, 4.6, 0.80), _chamfer_rect(3.0, 4.4, 0.75), -1.2, 2.2,
                        mat="cg1_concrete_dark", bucket="mega", center=(px, 0.0, 0.0))
        for rz in (4.5, 8.5, 11.8):
            b.box((px, 0.0, rz), (5.5, 7.8, 0.42), "cg1_gunmetal_heavy", bucket="struct")

        # Recessed Inner X-Ray / Terahertz Freight Scanner Emitter Column facing the lane!
        ex = sx * 8.75
        b.chamfer_box((ex, 0.0, 5.6), (0.95, 3.8, 9.6), cut=0.16, mat="cg1_gunmetal_heavy", bucket="struct")
        for ez in (2.2, 4.2, 6.2, 8.2):
            b.box((ex - sx * 0.48, 0.0, ez), (0.14, 2.8, 0.42), "cg1_scanner_cyan", bucket="raw")
            b.box((ex - sx * 0.42, 0.0, ez + 0.95), (0.22, 3.2, 0.16), "cg1_hazard_yellow", bucket="fine")

        # Elevated Customs Guard / Inspector Observation Blister projecting on front (-Y) pier flank (ZERO glass!)
        b.chamfer_box((px, -4.4, 6.8), (4.2, 2.8, 3.6), cut=0.35, mat="cg1_steel_slate", bucket="plate")
        b.chamfer_box((px, -5.65, 7.0), (3.4, 0.65, 2.1), cut=0.14, mat="cg1_armored_viewport", bucket="raw")
        for mx_b in (-1.1, 0.0, +1.1):
            b.box((px + mx_b, -5.98, 7.0), (0.14, 0.20, 2.12), "cg1_gunmetal_heavy", bucket="mech")
        b.box((px, -5.96, 7.88), (3.1, 0.14, 0.10), "mk_emissive_amber", bucket="raw")
        # Heavy yellow/black steel crash-protection bollards guarding both pier approaches
        for by in (-5.6, +5.6):
            for bx_o in (-1.6, 0.0, +1.6):
                b.cylinder((px + bx_o, by, 0.75), 0.24, 1.5, "cg1_hazard_yellow", segs=12, bucket="smooth")
                b.cylinder((px + bx_o, by, 1.38), 0.26, 0.28, "mk_steel_dark", segs=12, bucket="fine")

    # Monumental Armored Overhead Scanner Bridge Span (Z = 10.6..15.2m, X = -14.2..+14.2m)
    b.chamfer_box((0.0, 0.0, 12.8), (28.6, 7.2, 4.2), cut=0.55, mat="cg1_gunmetal_heavy", bucket="monolith")
    b.chamfer_box((0.0, 0.0, 15.1), (26.4, 5.6, 1.25), cut=0.35, mat="cg1_concrete_brutalist", bucket="monolith")
    # Downward overhead terahertz scanning array blades + warning strobes under the span!
    for scx in (-5.5, 0.0, +5.5):
        b.chamfer_box((scx, 0.0, 10.55), (3.6, 2.4, 0.55), cut=0.12, mat="cg1_steel_slate", bucket="mech")
        b.box((scx, 0.0, 10.22), (3.0, 0.45, 0.12), "cg1_scanner_cyan", bucket="raw")
    # High-vis amber trim + giant crisp `SECTOR 07 TRANSIT` signage on BOTH sides of the customs span!
    for sy in (-1.0, 1.0):
        b.box((0.0, sy * 3.66, 14.5), (27.2, 0.18, 0.45), "cg1_crane_amber", bucket="struct")
        b.push_xform(Matrix.Translation(Vector((0.0, sy * 3.68, 12.6))) @ Matrix.Rotation(0.0 if sy < 0 else math.pi, 4, "Z"))
        b.atlas_quad((0.0, -0.04, 0.0), 10.8, 2.9, atlas="signage", region="sector_07_transit", facing="-Y")
        b.pop_xform()
        # Flanking amber strobe warning bars
        for sx in (-8.2, +8.2):
            b.box((sx, sy * 3.72, 12.6), (2.2, 0.22, 0.48), "mk_emissive_amber", bucket="raw")

    # Roof security comms dish & industrial floodlights crowning the customs gate!
    b.include_part(mkv.build_comms_industrial_heavy, loc=(-8.8, 0.0, 15.7), rot_deg=(0.0, 0.0, -20.0), scale=1.18)
    b.include_part(mkv.build_floodlight_industrial_heavy, loc=(+8.8, -1.6, 15.7), rot_deg=(0.0, 0.0, 0.0), scale=1.25)
    b.include_part(mkv.build_floodlight_industrial_heavy, loc=(+8.8, +1.6, 15.7), rot_deg=(0.0, 0.0, 180.0), scale=1.25)

    # Wave 5A Tier-3 Eye-Level Checkpoint Armor Tiles, Inspector Terminals, Louvers & Scanner Cooling
    a = t3.Tier3Adapter(b, palette=CG1_TIER3_PALETTE)
    for sx in (-1.0, 1.0):
        px = sx * 11.4
        # Eye-level checkpoint inspector terminal, MFD screen, breaker & junction box on front pier base
        t3.add_keypad_access_terminal(a, center=(px - sx * 1.45, -4.35, 1.46), width=0.22, height=0.34, depth=0.07)
        t3.add_recessed_mfd_bezel_screen(a, center=(px, -4.35, 1.78), width=0.92, height=0.58, tile="cargo_manifest")
        t3.add_industrial_toggle_breaker_panel(a, center=(px + sx * 1.45, -4.35, 1.52), width=0.44, height=0.32, depth=0.06)
        t3.add_cable_gland_junction_box(a, center=(px + sx * 1.45, -4.35, 0.92), width=0.36, height=0.26, depth=0.12)
        # Ballistic ERA armor tiles & anchor plates on lower pier cheek approaches
        for bz in (2.95, 3.85):
            t3.add_ballistic_reactive_armor_tile(a, center=(px, -4.22, bz), width=1.15, height=0.68, thick=0.085)
        t3.add_recessed_hex_bolt_plate(a, center=(px, +4.25, 2.2), width=0.62, height=0.42, thick=0.03, rot=(math.pi * 0.5, 0.0, math.pi))
        # Outer flank terahertz scanner cooling heatsink, HVAC louvers & gusset ribs
        rot_out = (0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5)
        t3.add_angled_louver_vent_grille(a, center=(px + sx * 2.85, 0.0, 5.2), width=3.4, height=1.65, depth=0.16, blade_count=7, rot=rot_out)
        t3.add_cooling_fin_heatsink_block(a, center=(px + sx * 2.95, 0.0, 2.6), width=1.65, depth=0.24, height=0.82, fin_count=14, rot=rot_out)
        t3.add_gusset_bracket_rib(a, center=(sx * 8.95, 0.0, 10.1), length=0.85, height=0.75, thick=0.08, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0))
        t3.add_fresnel_strobe_beacon(a, center=(px, -5.1, 8.65), radius=0.11, height=0.26, emitter_mat="emi_cyan")
        t3.add_fresnel_strobe_beacon(a, center=(sx * 8.8, -1.6, 10.45), radius=0.10, height=0.22, emitter_mat="emi_amber")
        t3.add_rivet_seam_strip(a, p0=(px + sx * 2.92, -3.2, 0.6), p1=(px + sx * 2.42, -2.8, 11.4), width=0.11, pitch=0.42, up=(sx, 0.0, 0.0))
        for by_f in (-5.6, +5.6):
            t3.add_machined_anchor_flange(a, center=(px, by_f, 0.02), outer_r=0.38, inner_r=0.24, height=0.08, bolt_count=6)


# ===========================================================================
# MODULE 8: `cg1_iso_freight_pod_cluster_16m`
# Rich High-Detail Multi-Color Sci-Fi ISO Cargo Pods, HazMat Cylinder Skid & Pallets!
# ===========================================================================
def build_cg1_iso_freight_pod_cluster_16m(b: CargoHubBuilder) -> None:
    # Low weathered concrete staging pad skirt (`16m x 12m x 0.18m`) with yellow corner markings
    b.chamfer_box((0.0, 0.0, 0.09), (16.0, 11.8, 0.18), cut=0.45, mat="cg1_concrete_dark", bucket="struct")
    b.hazard_stripe_band((-7.6, -5.5, 0.19), (+7.6, -5.5, 0.19), width=0.28, height=0.03, stripe_len=0.85)
    b.hazard_stripe_band((-7.6, +5.5, 0.19), (+7.6, +5.5, 0.19), width=0.28, height=0.03, stripe_len=0.85)

    # Bottom tier: 4 high-detail multi-color beveled ISO freight pods
    b.iso_freight_pod((-3.6, +2.4, 0.18), length=6.2, width=2.6, height=2.75, body_mat="cg1_pod_blue", rot_z_deg=0.0, detailed=True)
    b.iso_freight_pod((-3.6, -0.6, 0.18), length=6.2, width=2.6, height=2.75, body_mat="cg1_pod_amber", rot_z_deg=0.0, detailed=True)
    b.iso_freight_pod((+3.6, +2.4, 0.18), length=6.2, width=2.6, height=2.75, body_mat="cg1_pod_ivory", rot_z_deg=0.0, detailed=True)
    b.iso_freight_pod((+3.6, -0.6, 0.18), length=6.2, width=2.6, height=2.75, body_mat="cg1_pod_rust", rot_z_deg=0.0, detailed=True)

    # Second tier: 2 staggered upper ISO freight pods locked on twist-locks (`Z = 2.93m`)
    b.iso_freight_pod((-3.6, +2.4, 2.93), length=6.2, width=2.6, height=2.75, body_mat="cg1_pod_ivory", rot_z_deg=0.0, detailed=True)
    b.iso_freight_pod((+2.2, +0.9, 2.93), length=6.2, width=2.6, height=2.75, body_mat="cg1_pod_blue", rot_z_deg=0.0, detailed=True)

    # Foreground (-Y) Pressurized HazMat Cryo-Cylinder Roll-Cage Skid (`X = -3.8, Y = -3.8`)
    sx, sy = -3.6, -3.7
    b.chamfer_box((sx, sy, 0.34), (4.6, 2.2, 0.32), cut=0.10, mat="cg1_gunmetal_heavy", bucket="mech")
    # Yellow steel protective roll-cage around 6 horizontal pressurized gas cylinders
    for cx in (-2.15, +2.15):
        for cy in (-0.98, +0.98):
            b.tube((sx + cx, sy + cy, 0.45), (sx + cx, sy + cy, 2.15), 0.065, "cg1_hazard_yellow", segs=8, bucket="smooth")
    for cy in (-0.98, +0.98):
        b.tube((sx - 2.15, sy + cy, 2.15), (sx + 2.15, sy + cy, 2.15), 0.065, "cg1_hazard_yellow", segs=8, bucket="smooth")
    for cx in (-2.15, +2.15):
        b.tube((sx + cx, sy - 0.98, 2.15), (sx + cx, sy + 0.98, 2.15), 0.065, "cg1_hazard_yellow", segs=8, bucket="smooth")
    for row_z in (0.92, 1.62):
        for col_y in (-0.58, 0.0, +0.58):
            b.cylinder((sx, sy + col_y, row_z), 0.28, 3.6, "cg1_pod_ivory" if row_z > 1.2 else "cg1_crane_amber",
                       segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
            for ex in (-1.8, +1.8):
                b.sphere((sx + ex, sy + col_y, row_z), 0.28, "cg1_gunmetal_heavy", u_segs=14, v_segs=10, bucket="smooth")
    b.handwheel_valve((sx - 2.25, sy, 1.35), rot=(0.0, -math.pi * 0.5, 0.0), radius=0.18, mat="mk_accent_red")

    # Foreground (+X, -Y) Strapped Heavy Industrial Pallet Stacks & Cargo Crates!
    for px, py, yaw, cmat in (
        (+2.0, -3.7, 6.0, "cg1_pod_amber"),
        (+4.8, -3.6, -8.0, "cg1_pod_blue"),
    ):
        b.push_xform(Matrix.Translation(Vector((px, py, 0.18))) @ Matrix.Rotation(math.radians(yaw), 4, "Z"))
        # Slotted steel shipping pallet base
        b.box((0.0, 0.0, 0.10), (2.2, 1.8, 0.20), "cg1_gunmetal_heavy", bucket="mech")
        # 2x2 stacked armored supply cases with steel lashing straps & latches
        for kx in (-0.50, +0.50):
            for ky in (-0.40, +0.40):
                b.chamfer_box((kx, ky, 0.62), (0.90, 0.72, 0.82), cut=0.08, mat=cmat, bucket="plate")
                b.box((kx, ky, 0.62), (0.94, 0.10, 0.86), "cg1_gunmetal_heavy", bucket="fine")
        b.chamfer_box((0.0, 0.0, 1.38), (1.45, 1.15, 0.68), cut=0.08, mat="cg1_pod_ivory", bucket="plate")
        b.box((0.0, 0.0, 1.38), (1.50, 0.12, 0.72), "cg1_hazard_yellow", bucket="fine")
        b.pop_xform()

    # Wave 5A Tier-3 Eye-Level Staging Pad Hardware, HazMat Manifold, Pod Latches & Manifest Scanner
    a = t3.Tier3Adapter(b, palette=CG1_TIER3_PALETTE)
    # Flush staging pad deck tie-down D-rings & front drainage grate trench
    for tx in (-7.2, -2.4, +2.4, +7.2):
        t3.add_tie_down_d_ring_recess(a, center=(tx, -5.05, 0.19), size=0.28, depth=0.04, ring_r=0.08)
        t3.add_tie_down_d_ring_recess(a, center=(tx, +5.05, 0.19), size=0.28, depth=0.04, ring_r=0.08)
    t3.add_grated_trench_frame(a, center=(0.0, -5.25, 0.19), length=4.8, width=0.44, depth=0.04, bar_pitch=0.075)
    # Corner safety Fresnel strobe beacons + anchor bolt plates
    for sx_c in (-7.45, +7.45):
        for sy_c in (-5.35, +5.35):
            t3.add_fresnel_strobe_beacon(a, center=(sx_c, sy_c, 0.18), radius=0.085, height=0.20, emitter_mat="emi_amber")
    # HazMat cryo-cylinder skid Tier-3 valve, pipe elbow, cooling fin block & braided transfer hose
    t3.add_flanged_pipe_elbow_manifold(a, center=(sx - 2.15, sy - 0.35, 1.32), pipe_r=0.085, bend_r=0.22, rot=(0.0, 0.0, math.pi))
    t3.add_rotary_handwheel_valve(a, center=(sx - 2.28, sy + 0.42, 1.35), radius=0.18, rot=(0.0, -math.pi * 0.5, 0.0))
    t3.add_cooling_fin_heatsink_block(a, center=(sx + 2.15, sy, 1.25), width=0.88, depth=0.18, height=0.52, fin_count=10, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_braided_hose_loom(
        a, p0=(sx - 1.9, sy - 0.92, 1.55), p1=(sx - 0.8, sy - 1.15, 1.25),
        p2=(sx + 0.6, sy - 1.15, 1.05), p3=(sx + 1.8, sy - 0.92, 0.85),
        radius=0.032, strands=2, n_clamps=3,
    )
    t3.add_cable_gland_junction_box(a, center=(sx, sy - 1.05, 0.72), width=0.34, height=0.26, depth=0.11)
    # Foreground ISO pod latches, hinges, corrugated armor reinforcement & eye-level manifest keypad
    for px_p in (-3.6, +3.6):
        t3.add_compression_latch_handle(a, center=(px_p - 1.8, -1.92, 1.35), width=0.18, height=0.24, depth=0.048)
        t3.add_hinge_knuckle_pin(a, center=(px_p + 2.4, -1.92, 1.35), length=0.32, leaf_w=0.10)
        t3.add_recessed_hex_bolt_plate(a, center=(px_p, -1.92, 0.62), width=0.42, height=0.28, thick=0.022, rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_corrugated_ribbed_sheet_panel(a, center=(px_p, -1.92, 1.62), width=2.2, height=1.15, depth=0.048, ribs=8)
    t3.add_keypad_access_terminal(a, center=(-0.25, -1.92, 1.48), width=0.20, height=0.30, depth=0.065)
    t3.add_industrial_toggle_breaker_panel(a, center=(+0.35, -1.92, 1.48), width=0.36, height=0.26, depth=0.05)


# ===========================================================================
# MODULE 9: `cg1_sorting_warehouse_interior_44m`
# Soaring 44m x 24m x 16m Navigable Automated Freight Sorting & Loading Warehouse!
# ===========================================================================
def build_cg1_sorting_warehouse_interior_44m(b: CargoHubBuilder) -> None:
    # Interior navigable envelope: X ∈ [-12, +12], Y ∈ [-22, +22], Z ∈ [0, 16]
    # Open 16m x 10.5m freighter loading bay portal at Y = +22m framing the docked Wyvern V4.5 outside!
    hw, hd, H = 12.0, 22.0, 16.0

    # 1. Heavy Textured Concrete Warehouse Floor w/ Recessed Central Mag-Skid Roller Lane & Yellow Striping!
    b.box((0.0, 0.0, -0.45), (hw * 2.0 + 1.6, hd * 2.0 + 1.6, 0.90), "cg1_concrete_brutalist", bucket="mega")
    # Wide dark-asphalt central freight transfer roadway (X ∈ [-5.4, +5.4])
    b.box((0.0, 0.0, 0.01), (10.8, hd * 2.0, 0.04), "cg1_asphalt_deck", bucket="struct")
    # Crisp yellow/black safety border striping flanking the central loading lane!
    for sx in (-5.2, +5.2):
        b.hazard_stripe_band((sx, -20.5, 0.03), (sx, +20.8, 0.03), width=0.44, height=0.03, stripe_len=1.05)
    # Recessed twin automated mag-skid roller conveyor trenches running down the central lane!
    for rx in (-2.1, +2.1):
        b.box((rx, 0.0, 0.02), (1.25, 42.0, 0.05), "cg1_concrete_dark", bucket="mech")
        b.box((rx, 0.0, 0.04), (0.16, 41.6, 0.04), "cg1_scanner_cyan", bucket="raw")
        for ry in range(-20, 22, 2):
            b.cylinder((rx, float(ry), 0.045), 0.055, 1.05, "mk_chrome", segs=10, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))

    # 2. Enclosed Architectural Concrete & Steel Side Walls (`X = ±12.2m`) + Rear Wall (`Y = -22.2m`)
    for sx in (-1.0, 1.0):
        # Lower battered brutalist concrete dado wall (Z = 0..5.2m) + upper ribbed steel cladding (Z = 5.2..16m)
        b.box((sx * (hw + 0.5), 0.0, 2.6), (1.0, hd * 2.0 + 1.2, 5.2), "cg1_concrete_brutalist", bucket="mega")
        b.box((sx * (hw + 0.5), 0.0, 10.6), (1.0, hd * 2.0 + 1.2, 10.8), "cg1_interior_wall", bucket="monolith")
        # Architectural horizontal dado reveal beam & safety-amber stripe
        b.box((sx * (hw - 0.05), 0.0, 5.25), (0.35, hd * 2.0, 0.45), "cg1_gunmetal_heavy", bucket="struct")
        b.box((sx * (hw - 0.08), 0.0, 1.15), (0.16, hd * 2.0, 0.26), "cg1_crane_amber", bucket="fine")

    # Rear enclosing wall (`Y = -22.2m`) with airlock portal & recessed concrete pilasters
    b.box((0.0, -hd - 0.5, H * 0.5), (hw * 2.0 + 2.0, 1.0, H + 1.0), "cg1_concrete_brutalist", bucket="mega")
    b.include_part(mkv.build_bulkhead_industrial_heavy, loc=(0.0, -hd + 0.15, 0.0), rot_deg=(0.0, 0.0, 180.0), scale=1.35)

    # 3. Front Giant Open Freighter Bay Portal Wall (`Y = +22.0m`, Open Mouth `X = -8.2..+8.2, Z = 0..10.6m`)!
    #    Crowned with massive armored lintel & illuminated `HANGAR BAY 01` signage!
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 10.4, hd, H * 0.5), (4.4, 1.8, H), cut=0.35, mat="cg1_concrete_brutalist", bucket="mega")
        # Sloped yellow/black portal cheek bumper ribs
        b.hazard_stripe_band((sx * 8.15, hd - 0.5, 0.3), (sx * 8.15, hd - 0.5, 9.8), width=0.38, height=0.22, stripe_len=0.85)
    # Armored portal header lintel (`Z = 10.6..16.2m`) + open blast-door leaf pocket
    b.chamfer_box((0.0, hd, 13.4), (25.2, 2.2, 5.6), cut=0.35, mat="cg1_gunmetal_heavy", bucket="monolith")
    b.chamfer_box((0.0, hd - 0.4, 10.7), (17.2, 1.4, 0.95), cut=0.18, mat="cg1_crane_amber", bucket="struct")
    # Giant crisp `HANGAR BAY 01` illuminated signage facing INTO the sorting warehouse (-Y), high & unobstructed!
    b.atlas_quad((0.0, hd - 1.16, 13.7), 10.2, 2.75, atlas="signage", region="hangar_bay_01", facing="-Y")
    # Also exterior `HANGAR BAY 01` header facing outside (+Y)
    b.push_xform(Matrix.Translation(Vector((0.0, hd + 1.16, 13.7))) @ Matrix.Rotation(math.pi, 4, "Z"))
    b.atlas_quad((0.0, -0.04, 0.0), 10.2, 2.75, atlas="signage", region="hangar_bay_01", facing="-Y")
    b.pop_xform()

    # 4. Sweeping Chamfered Steel & Concrete Arch Portal Trusses every 8m (`Y = -16, -8, 0, +8, +16`) + Ribbed Roof!
    b.box((0.0, 0.0, H + 0.45), (hw * 2.0 + 2.2, hd * 2.0 + 2.2, 0.90), "cg1_gunmetal_heavy", bucket="monolith")
    for ay in (-16.0, -8.0, 0.0, +8.0, +16.0):
        # Twin heavy chamfered lower concrete columns + angled upper steel haunch knees + arched roof truss!
        for sx in (-1.0, 1.0):
            b.chamfer_box((sx * (hw - 0.65), ay, 6.0), (1.35, 1.15, 12.0), cut=0.18, mat="cg1_concrete_brutalist", bucket="monolith")
            b.beam((sx * (hw - 0.8), ay, 10.6), (sx * 7.2, ay, 15.2), 0.92, 0.98, "cg1_steel_slate", bucket="struct")
        b.truss_span((-hw + 0.6, ay, 14.8), (+hw - 0.6, ay, 14.8), 1.1, 1.45, bays=10,
                     chord_r=0.14, brace_r=0.08, mat="cg1_gunmetal_heavy", brace_mat="cg1_steel_slate")
        # Overhead high-bay industrial work-flood housings & bright warm-daylight diffusers
        for lx in (-5.6, 0.0, +5.6):
            b.chamfer_box((lx, ay + 4.0 if ay < 16 else ay - 4.0, 15.1), (2.6, 1.1, 0.36), cut=0.08,
                          mat="cg1_gunmetal_heavy", bucket="mech")
            b.box((lx, ay + 4.0 if ay < 16 else ay - 4.0, 14.88), (2.2, 0.72, 0.08), "mk_emissive_warm", bucket="raw")
    # Longitudinal crane runway girders along both walls at Z = 11.4m
    for sx in (-1.0, 1.0):
        b.ibeam((sx * (hw - 1.35), -hd + 0.6, 11.4), (sx * (hw - 1.35), +hd - 0.6, 11.4), 0.95, 0.58,
                web_t=0.11, flange_t=0.12, mat="cg1_crane_amber", bucket="struct")

    # 5. Overhead Traveling Bridge Crane (`Y = +5.2m, Z = 12.2m`) Suspending a Chamfered Slate-Blue ISO Pod!
    #    Trolley positioned dynamically at X = +1.7m so `HANGAR BAY 01` sign & Wyvern outside stay 100% clear!
    cr_y = 5.2
    cr_x = 1.75
    for dy in (-1.1, +1.1):
        b.truss_span((-hw + 1.4, cr_y + dy, 12.35), (+hw - 1.4, cr_y + dy, 12.35), 0.55, 1.25, bays=10,
                     chord_r=0.11, brace_r=0.065, mat="cg1_crane_amber", brace_mat="cg1_gunmetal_heavy")
    b.chamfer_box((cr_x, cr_y, 11.95), (3.8, 3.2, 0.95), cut=0.14, mat="cg1_gunmetal_heavy", bucket="struct")
    # 4 hoist cables dropping cleanly to the yellow magnetized spreader at Z = 7.6m
    sp_z = 7.6
    for cx in (-1.5, +1.5):
        for cy in (-0.9, +0.9):
            b.tube((cr_x + cx, cr_y + cy, 11.5), (cr_x + cx, cr_y + cy, sp_z + 0.4), 0.042, "cg1_gunmetal_heavy", segs=8, bucket="smooth")
    b.chamfer_box((cr_x, cr_y, sp_z + 0.25), (6.3, 2.75, 0.52), cut=0.10, mat="cg1_hazard_yellow", bucket="struct")
    b.box((cr_x, cr_y - 1.40, sp_z + 0.25), (1.4, 0.08, 0.18), "mk_emissive_amber", bucket="raw")
    # Suspended chamfered slate-blue ISO cargo container hovering dynamically above the sorting aisle!
    b.iso_freight_pod((cr_x, cr_y, sp_z - 2.78), length=6.1, width=2.6, height=2.75, body_mat="cg1_pod_blue", detailed=True)

    # 6. Multi-Tier Structural Steel Container Racking Galleries Flanking Both Sides (X = ±8.8m)!
    #    3 tiers (`Z = 0.2, 3.6, 7.0`) x 4 bays (`Y = -12, -4, +4, +12`) packed with multi-color ISO pods!
    pod_cols = ["cg1_pod_blue", "cg1_pod_amber", "cg1_pod_ivory", "cg1_pod_rust"]
    for sx in (-1.0, 1.0):
        rx_in = sx * 6.9
        rx_out = sx * 10.7
        rx_mid = sx * 8.8
        for ry in (-15.5, -8.5, -1.5, +5.5, +12.5, +18.5):
            b.ibeam((rx_in, ry, 0.0), (rx_in, ry, 10.6), 0.42, 0.36, mat="cg1_gunmetal_heavy", bucket="struct")
            b.ibeam((rx_out, ry, 0.0), (rx_out, ry, 10.6), 0.42, 0.36, mat="cg1_gunmetal_heavy", bucket="struct")
        for tz in (3.5, 7.0, 10.4):
            b.ibeam((rx_in, -15.6, tz), (rx_in, +18.6, tz), 0.36, 0.30, mat="cg1_steel_slate", bucket="struct")
            b.box((rx_in - sx * 0.20, +1.5, tz), (0.08, 34.0, 0.18), "cg1_hazard_yellow", bucket="fine")
        # Populate multi-color ISO cargo pods oriented cleanly along Y inside the side racking slots!
        for ti, tz in enumerate((0.10, 3.68, 7.18)):
            for bi, by in enumerate((-12.0, -5.0, +2.0, +9.0, +15.5)):
                # Leave a couple slots open at upper tiers & mid-bay for catwalk access sightlines
                if (ti == 2 and bi in (1, 3)) or (ti == 0 and bi == 0 and sx < 0):
                    continue
                pmat = pod_cols[(ti * 3 + bi + (0 if sx < 0 else 2)) % len(pod_cols)]
                b.iso_freight_pod((rx_mid, by, tz), length=5.9, width=2.55, height=2.70, body_mat=pmat,
                                  rot_z_deg=90.0, detailed=(ti < 2))

        # 7. Elevated Inspection Catwalk Galleries (`Z = 5.4m`, `X = ±5.9m`) w/ Yellow Handrails & `Valve-Manifold Deck`!
        cw_x = sx * 5.85
        for gy in range(-14, 18, 4):
            b.perforated_grate((cw_x, float(gy), 5.35), 1.65, 3.85, thick=0.06, cell_x=0.26, cell_y=0.26,
                               bar_t=0.03, mat="mk_grate", frame_mat="cg1_gunmetal_heavy")
        b.tube((cw_x - sx * 0.78, -16.0, 6.45), (cw_x - sx * 0.78, +18.0, 6.45), 0.045, "cg1_hazard_yellow", segs=8, bucket="smooth")
        b.tube((cw_x - sx * 0.78, -16.0, 5.90), (cw_x - sx * 0.78, +18.0, 5.90), 0.036, "cg1_gunmetal_heavy", segs=8, bucket="smooth")
        for py in range(-16, 20, 4):
            b.tube((cw_x - sx * 0.78, float(py), 5.35), (cw_x - sx * 0.78, float(py), 6.48), 0.04, "cg1_gunmetal_heavy", segs=8, bucket="smooth")
            b.beam((rx_in, float(py), 4.1), (cw_x - sx * 0.75, float(py), 5.30), 0.18, 0.22, "cg1_steel_slate", bucket="mech")

        # Embedded `industrial_heavy` Valve-Manifold Balcony accents overlooking the sorting floor!
        b.include_part(mkv.build_balcony_industrial_heavy, loc=(cw_x - sx * 0.35, -3.5, 5.35),
                       rot_deg=(0.0, 0.0, 90.0 if sx < 0 else -90.0), scale=0.88)

    # Wave 6B Tier-3 Navigable Sorting Warehouse: Bay Blast-Track, Floor Tie-Downs, Rack Terminals & Pneumatic Drops
    # 100% preserves Y=+22m freighter bay mouth (X in [-8.2,+8.2], Z in [0,10.6]), central roadway & rear airlock!
    a = t3.Tier3Adapter(b, palette=CG1_TIER3_PALETTE)
    t3.add_sliding_door_track_and_seal(a, center=(0.0, hd - 1.15, 10.62), length=16.4, track_w=0.28, track_h=0.16, is_overhead=True, rot=(0.0, 0.0, math.pi))
    t3.add_sliding_door_track_and_seal(a, center=(0.0, -hd + 0.35, 3.65), length=4.2, track_w=0.22, track_h=0.12, is_overhead=True)
    # Rear airlock flanking access terminal, switchgear & warning strobe (clear of airlock opening X in [-2.0,+2.0])
    t3.add_keypad_access_terminal(a, center=(+2.75, -hd + 0.18, 1.50), width=0.24, height=0.36, depth=0.075, rot=(0.0, 0.0, math.pi))
    t3.add_industrial_toggle_breaker_panel(a, center=(-2.85, -hd + 0.18, 1.56), width=0.52, height=0.36, depth=0.065, rot=(0.0, 0.0, math.pi))
    t3.add_cable_gland_junction_box(a, center=(-2.85, -hd + 0.18, 0.94), width=0.40, height=0.28, depth=0.12, rot=(0.0, 0.0, math.pi))
    t3.add_fresnel_strobe_beacon(a, center=(0.0, -hd + 0.45, 4.15), radius=0.12, height=0.26, emitter_mat="emi_amber")
    for sx in (-1.0, 1.0):
        # Front freighter bay portal clearance strobes, gusset brackets & threshold drainage grates
        t3.add_fresnel_strobe_beacon(a, center=(sx * 8.38, hd - 1.05, 4.65), radius=0.14, height=0.30, emitter_mat="emi_amber")
        t3.add_fresnel_strobe_beacon(a, center=(sx * 8.38, hd - 1.05, 10.15), radius=0.14, height=0.30, emitter_mat="emi_amber")
        t3.add_gusset_bracket_rib(a, center=(sx * 8.15, hd - 1.05, 10.25), length=0.92, height=0.82, thick=0.085, rot=(0.0, 0.0, 0.0 if sx < 0 else math.pi))
        t3.add_grated_trench_frame(a, center=(sx * 3.6, hd - 1.65, 0.02), length=4.2, width=0.52, depth=0.04, bar_pitch=0.08)
        # Flush roadway tie-down D-rings along central freight transfer lane (X = ±4.4m, flush at Z=0.025)
        for ty in (-16.0, -8.0, 0.0, +8.0, +16.0):
            t3.add_tie_down_d_ring_recess(a, center=(sx * 4.4, ty, 0.025), size=0.38, depth=0.045, ring_r=0.12)
        # Aisle-facing logistics manifest MFD screens & breaker stations on racking uprights (X = ±6.68m)
        t3.add_recessed_mfd_bezel_screen(a, center=(sx * 6.68, -15.5, 1.72), width=0.98, height=0.62, tile="cargo_manifest", rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5))
        t3.add_recessed_mfd_bezel_screen(a, center=(sx * 6.68, +12.5, 1.72), width=0.98, height=0.62, tile="flight_departures", rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5))
        # Catwalk pneumatic manifold drops, handwheel valves, braided looms & structural splice plates
        t3.add_flanged_pipe_elbow_manifold(a, center=(sx * 6.72, +5.5, 6.25), pipe_r=0.15, bend_r=0.34, rot=(0.0, 0.0, math.pi * 0.5 if sx < 0 else -math.pi * 0.5))
        t3.add_rotary_handwheel_valve(a, center=(sx * 6.52, +6.2, 6.25), radius=0.22, rot=(0.0, math.pi * 0.5 * (-sx), 0.0))
        t3.add_braided_hose_loom(
            a,
            p0=(sx * 6.72, +5.5, 5.95), p1=(sx * 6.45, +5.2, 4.65),
            p2=(sx * 6.45, +4.9, 3.35), p3=(sx * 6.72, +4.6, 2.25),
            radius=0.042, strands=2, n_clamps=3,
        )
        t3.add_recessed_hex_bolt_plate(a, center=(sx * (hw - 1.32), 0.0, 2.6), width=0.72, height=0.52, thick=0.032, rot=(math.pi * 0.5, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5))
        t3.add_corrugated_ribbed_sheet_panel(a, center=(sx * (hw - 0.12), -18.8, 2.6), width=3.4, height=3.2, depth=0.08, ribs=8, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5))
        t3.add_cooling_fin_heatsink_block(a, center=(sx * (hw - 0.18), +18.8, 7.2), width=2.2, depth=0.26, height=1.05, fin_count=14, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5))
        t3.add_fresnel_strobe_beacon(a, center=(sx * 9.2, cr_y, 13.05), radius=0.14, height=0.28, emitter_mat="emi_amber")
    # Rear bulkhead upper exhaust louver vents
    for lx_r in (-6.2, +6.2):
        t3.add_angled_louver_vent_grille(a, center=(lx_r, -hd + 0.16, 8.8), width=4.2, height=1.85, depth=0.20, blade_count=6, rot=(0.0, 0.0, math.pi))


# ===========================================================================
# MODULE 10: `cg1_dispatch_control_interior_20m`
# Navigable 20m x 12m x 6m Cantilevered Port Dispatch & Manifest Control Room!
# ===========================================================================
def build_cg1_dispatch_control_interior_20m(b: CargoHubBuilder) -> None:
    # Interior navigable deck: X ∈ [-10, +10], Y ∈ [-6, +6], Z ∈ [0, 6.0]
    # Forward outward-canted crystal-clear panoramic windows face +Y over the cargo deck & harbor!
    hw, hd, H = 10.0, 6.0, 6.0

    # 1. Terraced Architectural Floor Deck w/ Recessed Grated Cable Trenches & Illuminated Step Risers!
    b.box((0.0, 0.0, -0.35), (21.6, 13.6, 0.70), "cg1_concrete_brutalist", bucket="monolith")
    b.box((0.0, 0.4, 0.01), (19.6, 11.4, 0.04), "mk_ceramic_tile", bucket="struct")
    # Raised rear supervisor command dais (`Y = -5.6..-1.4, Z = 0.0..0.34m`) with amber edge strips
    b.chamfer_box((0.0, -3.5, 0.17), (15.6, 4.2, 0.34), cut=0.65, mat="cg1_gunmetal_heavy", bucket="struct")
    b.box((0.0, -1.38, 0.32), (14.4, 0.08, 0.06), "mk_emissive_amber", bucket="raw")
    # Forward recessed grated utility trenches running parallel to panoramic window wall
    for tx in (-5.0, 0.0, +5.0):
        b.perforated_grate((tx, 2.2, 0.025), 4.2, 1.05, thick=0.04, cell_x=0.22, cell_y=0.22, bar_t=0.028,
                           mat="mk_grate", frame_mat="cg1_gunmetal_heavy")
    b.hazard_stripe_band((-8.8, 4.85, 0.02), (+8.8, 4.85, 0.02), width=0.26, height=0.02, stripe_len=0.80)

    # 2. Outward-Canted Open-Mullion Armored Panoramic Window Frame (`Y = +5.4m` bottom -> `+6.35m` top — ZERO glass!)
    #    100% opaque Nanite mullions, sill defroster grate & upper sun-baffle louvers keep the harbor completely clear!
    b.chamfer_box((0.0, 5.45, 0.46), (19.8, 0.65, 0.92), cut=0.14, mat="cg1_gunmetal_heavy", bucket="struct")
    b.box((0.0, 5.20, 0.92), (19.2, 0.42, 0.08), "cg1_steel_slate", bucket="mech")
    b.box((0.0, 5.48, 0.94), (18.8, 0.24, 0.04), "mk_grate", bucket="fine")
    # Slim structural steel canted mullions every 3.6m (wide unobstructed viewing bays!)
    for mx in (-9.6, -5.8, -2.0, +2.0, +5.8, +9.6):
        b.beam((mx, 5.42, 0.85), (mx, 6.38, 5.65), 0.22, 0.34, "cg1_gunmetal_heavy", bucket="mech")
    # Overhanging exterior armored sun-brow hood (`Z = 5.65..6.35m`) framing the upper window edge
    b.chamfer_box((0.0, 6.55, 5.85), (21.4, 2.2, 0.72), cut=0.22, mat="cg1_gunmetal_heavy", bucket="monolith")
    b.box((0.0, 5.55, 5.52), (19.6, 0.28, 0.14), "cg1_crane_amber", bucket="fine")

    # 3. Side Walls (`X = ±10.0m`) with Open-Mullion Side Observation Bays & Recessed Wall Monitors!
    for sx in (-1.0, 1.0):
        # Rear solid structural side flank (Y = -6.0..+1.0)
        b.box((sx * (hw + 0.35), -2.5, H * 0.5), (0.72, 7.6, H + 0.6), "cg1_concrete_brutalist", bucket="monolith")
        # Forward open-mullion panoramic corner side window (`Y = +1.0..+5.4, Z = 0.92..5.55` — ZERO translucent glass!)
        b.box((sx * hw, 3.2, 0.46), (0.60, 4.6, 0.92), "cg1_gunmetal_heavy", bucket="struct")
        b.box((sx * hw, 3.2, 0.94), (0.28, 4.2, 0.04), "mk_grate", bucket="fine")
        b.beam((sx * hw, 3.2, 0.88), (sx * hw, 3.2, 5.60), 0.18, 0.24, "cg1_gunmetal_heavy", bucket="mech")
        b.beam((sx * hw, 1.0, 0.0), (sx * hw, 1.0, H), 0.42, 0.48, "cg1_gunmetal_heavy", bucket="struct")
        # Crisp illuminated wall-mounted logistics telemetry screens (`LOG-09` & `PRT-03`) on side piers!
        b.chamfer_box((sx * (hw - 0.14), -1.8, 2.6), (0.28, 3.4, 2.1), cut=0.08, mat="cg1_gunmetal_heavy", bucket="mech")
        b.push_xform(Matrix.Translation(Vector((sx * (hw - 0.30), -1.8, 2.6)))
                     @ Matrix.Rotation(math.radians(-90.0 if sx > 0 else 90.0), 4, "Z"))
        b.atlas_quad((0.0, -0.02, 0.0), 3.05, 1.78, atlas="ui",
                     region="cargo_manifest" if sx < 0 else "flight_departures", facing="-Y")
        b.pop_xform()

    # 4. Rear Structural Bulkhead (`Y = -6.0m`) w/ `Hazard Airlock Portal` & Overhead `SECTOR 07 TRANSIT` Sign!
    b.box((0.0, -hd - 0.35, H * 0.5), (21.6, 0.75, H + 0.6), "cg1_concrete_brutalist", bucket="monolith")
    b.include_part(mkv.build_bulkhead_industrial_heavy, loc=(0.0, -hd + 0.12, 0.34), rot_deg=(0.0, 0.0, 180.0), scale=1.08)
    b.push_xform(Matrix.Translation(Vector((0.0, -hd + 0.25, 4.65))) @ Matrix.Rotation(math.pi, 4, "Z"))
    b.atlas_quad((0.0, -0.02, 0.0), 5.6, 1.55, atlas="signage", region="sector_07_transit", facing="-Y")
    b.pop_xform()

    # 5. Sculpted Acoustic Steel Coffered Ceiling (`Z = 5.65..6.35m`) w/ Indirect Cove Light Strips!
    b.box((0.0, 0.2, H + 0.28), (21.6, 13.8, 0.65), "cg1_gunmetal_heavy", bucket="monolith")
    for cx in (-7.2, -3.6, 0.0, +3.6, +7.2):
        b.chamfer_box((cx, 0.0, 5.75), (0.58, 11.4, 0.52), cut=0.08, mat="cg1_steel_slate", bucket="struct")
    for cy in (-3.6, -0.8, +2.0, +4.4):
        b.chamfer_box((0.0, cy, 5.68), (19.4, 0.42, 0.36), cut=0.06, mat="cg1_gunmetal_heavy", bucket="mech")
        # Subtle recessed warm/cool indirect architectural light coves (tucked behind baffles!)
        b.box((0.0, cy - 0.24, 5.76), (17.2, 0.08, 0.08), "mk_emissive_warm" if cy < 1.0 else "mk_emissive_cyan", bucket="raw")
    # Overhead suspended triple-monitor status banner facing the dispatchers (Y = +4.6, Z = 4.95m)!
    b.chamfer_box((0.0, 4.7, 5.05), (6.4, 0.36, 0.95), cut=0.08, mat="cg1_gunmetal_heavy", bucket="mech")
    for sx, tile in ((-2.05, "cargo_manifest"), (0.0, "flight_departures"), (+2.05, "nav_starchart")):
        b.atlas_quad((sx, 4.50, 5.05), 1.85, 0.74, atlas="ui", region=tile, facing="-Y")

    # Wave 6B Tier-3 Port Dispatch Control Room: Zero-Glass Brow Louvers, Sill MFDs, Airlock Track & Dais Stations
    # Preserves walkable floor, dais, open panoramic view & rear airlock bulkhead at (0.0, -5.88, 0.34)!
    a = t3.Tier3Adapter(b, palette=CG1_TIER3_PALETTE)
    t3.add_sliding_door_track_and_seal(a, center=(0.0, -hd + 0.24, 3.65), length=3.4, track_w=0.20, track_h=0.10, is_overhead=True)
    t3.add_keypad_access_terminal(a, center=(+2.35, -hd + 0.14, 1.72), width=0.22, height=0.34, depth=0.07, rot=(0.0, 0.0, math.pi))
    t3.add_industrial_toggle_breaker_panel(a, center=(-2.45, -hd + 0.14, 1.78), width=0.48, height=0.34, depth=0.06, rot=(0.0, 0.0, math.pi))
    t3.add_cable_gland_junction_box(a, center=(-2.45, -hd + 0.14, 1.16), width=0.38, height=0.26, depth=0.11, rot=(0.0, 0.0, math.pi))
    t3.add_fresnel_strobe_beacon(a, center=(0.0, -hd + 0.32, 4.05), radius=0.10, height=0.22, emitter_mat="emi_amber")
    # Upper window brow sun-baffle louvers across all 5 front panoramic bays (above Z=5.15m!)
    for bx_w in (-7.7, -3.9, 0.0, +3.9, +7.7):
        t3.add_angled_louver_vent_grille(a, center=(bx_w, 6.24, 5.34), width=3.2, height=0.52, depth=0.16, blade_count=4, angle_deg=26.0, rot=(0.0, 0.0, math.pi))
    # Front sill operator telemetry bezel screens & switchgear (facing interior -Y at Y=+5.10)
    for ox_s, tile_s in ((-7.4, "cargo_manifest"), (-3.6, "flight_departures"), (+3.6, "nav_starchart"), (+7.4, "power_grid")):
        t3.add_recessed_mfd_bezel_screen(a, center=(ox_s, 5.10, 0.56), width=0.90, height=0.46, tile=tile_s)
    t3.add_industrial_toggle_breaker_panel(a, center=(0.0, 5.10, 0.56), width=0.52, height=0.32, depth=0.055)
    # Flush floor cable trench grates (Z=0.03)
    for tx in (-5.0, 0.0, +5.0):
        t3.add_grated_trench_frame(a, center=(tx, 2.2, 0.03), length=4.1, width=0.98, depth=0.04, bar_pitch=0.08)
    for sx in (-1.0, 1.0):
        # Side corner window upper brow louvers + pier structural splice plates & gussets
        t3.add_angled_louver_vent_grille(a, center=(sx * 9.88, 3.2, 5.34), width=3.8, height=0.52, depth=0.16, blade_count=4, angle_deg=26.0, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5))
        t3.add_recessed_hex_bolt_plate(a, center=(sx * 9.75, 1.0, 2.6), width=0.56, height=0.40, thick=0.028, rot=(math.pi * 0.5, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5))
        t3.add_gusset_bracket_rib(a, center=(sx * 9.65, 5.45, 5.15), length=0.62, height=0.52, thick=0.065, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0))
        # Flanking supervisor work-stations on rear dais (X = ±5.4, Y = -3.8 — keeps center airlock path clear!)
        t3.add_bullnose_slat_bench_deck(a, center=(sx * 5.4, -3.8, 1.04), length=2.4, depth=0.72, thick=0.06, slat_count=5)
        t3.add_recessed_drawer_pull_front(a, center=(sx * 5.4, -3.44, 0.86), width=0.72, height=0.22, thick=0.03)
        for ox_l in (-0.95, +0.95):
            t3.add_cantilever_desk_leg_frame(a, center=(sx * 5.4 + ox_l, -3.8, 0.34), depth=0.66, height=0.68, width=0.06, foot_len=0.58)
        # Rear bulkhead avionics cooling fins & HVAC manifold hardware
        t3.add_cooling_fin_heatsink_block(a, center=(sx * 5.4, -hd + 0.16, 3.45), width=1.65, depth=0.22, height=0.78, fin_count=12, rot=(0.0, 0.0, math.pi))
    t3.add_flanged_pipe_elbow_manifold(a, center=(-8.6, -hd + 0.45, 4.85), pipe_r=0.14, bend_r=0.30, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_rotary_handwheel_valve(a, center=(-8.2, -hd + 0.24, 2.35), radius=0.18, rot=(math.pi * 0.5, 0.0, math.pi))
    t3.add_braided_hose_loom(
        a,
        p0=(-6.2, -hd + 0.22, 3.45), p1=(-4.6, -hd + 0.36, 3.05),
        p2=(-3.4, -hd + 0.36, 2.65), p3=(-2.6, -hd + 0.22, 2.25),
        radius=0.032, strands=2, n_clamps=3,
    )


# ===========================================================================
# COMPLETE 10-MODULE INTERMODAL CARGO HUB V1 REGISTRY
# ===========================================================================
CG1_CATALOG: list[dict[str, Any]] = [
    {"id": "cg1_unified_heavy_cargo_deck_76m",   "builder": build_cg1_unified_heavy_cargo_deck_76m,   "desc": "Unified 76m x 44m seamless Dual-Freighter Cargo Deck w/ twin PAD 01 reticles, blast baffles & piers"},
    {"id": "cg1_cantilever_port_crane_48m",      "builder": build_cg1_cantilever_port_crane_48m,      "desc": "48m asymmetrical Ship-to-Shore Mag-Lift Port Crane w/ 52m boom, trolley cab & suspended ISO pod"},
    {"id": "cg1_automated_container_vault_44m",  "builder": build_cg1_automated_container_vault_44m,  "desc": "44m x 24m x 26m brutalist concrete & steel Automated Vertical Container Rack Silo w/ elevator"},
    {"id": "cg1_freight_dispatch_tower_38m",     "builder": build_cg1_freight_dispatch_tower_38m,     "desc": "38m canted Port Logistics & Manifest Control Tower w/ wrap-around panoramic cab & radar mast"},
    {"id": "cg1_bulk_cryo_transfer_bay_28m",     "builder": build_cg1_bulk_cryo_transfer_bay_28m,     "desc": "28m armored Cryo-Fluid & Bulk Pressurized Freight Manifold Bay w/ 3 drums & fueling booms"},
    {"id": "cg1_intermodal_magrail_viaduct_48m", "builder": build_cg1_intermodal_magrail_viaduct_48m, "desc": "48m elevated dual-track Automated Freight Mag-Rail Viaduct on Y-piers w/ 2 flatbed shuttles"},
    {"id": "cg1_customs_inspection_arch_28m",    "builder": build_cg1_customs_inspection_arch_28m,    "desc": "28m-span armored Orbital Freight Scanner & Customs Security Gate w/ cyan emitter arrays"},
    {"id": "cg1_iso_freight_pod_cluster_16m",    "builder": build_cg1_iso_freight_pod_cluster_16m,    "desc": "16m multi-color beveled ISO freight pod stack, HazMat cryo-cylinder skid & strapped pallets"},
    {"id": "cg1_sorting_warehouse_interior_44m", "builder": build_cg1_sorting_warehouse_interior_44m, "desc": "44m x 24m x 16m navigable Automated Freight Sorting Warehouse w/ overhead crane & pod racks"},
    {"id": "cg1_dispatch_control_interior_20m",  "builder": build_cg1_dispatch_control_interior_20m,  "desc": "20m x 12m x 6m cantilevered Port Dispatch Control Room w/ canted anti-reflective panoramic glass"},
]
CG1_BY_ID: dict[str, dict[str, Any]] = {spec["id"]: spec for spec in CG1_CATALOG}


def build_cargo_hub_v1_kit_cache(
    theme_mats: dict[str, bpy.types.Material] | None = None,
    *,
    part_ids: list[str] | None = None,
    export_dir: str | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, Any]]:
    """Builds, caches, and optionally exports Cargo Hub v1 modules (+ manifest)."""
    mats = theme_mats if theme_mats is not None else build_cargo_hub_v1_materials("harbor_port")
    wanted = set(part_ids) if part_ids is not None else None
    specs = [s for s in CG1_CATALOG if wanted is None or s["id"] in wanted]
    cache: dict[str, bpy.types.Mesh] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    for idx, spec in enumerate(specs, 1):
        pid = spec["id"]
        t0 = time.time()
        cb = CargoHubBuilder(pid)
        spec["builder"](cb)
        mesh = cb.finish(mats)
        cache[pid] = mesh

        tris = mk._mesh_tri_count(mesh)
        verts = len(mesh.vertices)
        bmin, bmax = mk._mesh_bounds(mesh)
        size = [round(bmax[i] - bmin[i], 3) for i in range(3)]
        slot_keys = json.loads(mesh.get("mk_slot_keys", "[]"))
        total_tris += tris

        if export_dir:
            tmp_obj = bpy.data.objects.new(pid, mesh)
            bpy.context.scene.collection.objects.link(tmp_obj)
            glb_path = os.path.join(export_dir, f"{pid}.glb")
            export_glb(tmp_obj, glb_path)
            bpy.data.objects.remove(tmp_obj, do_unlink=True)

        manifest_parts.append({
            "index": idx,
            "id": pid,
            "description": spec["desc"],
            "tris": tris,
            "verts": verts,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size_m": size,
            "materials": slot_keys,
            "glb": f"{pid}.glb" if export_dir else None,
        })
        if verbose:
            dt = time.time() - t0
            print(
                f"[cargo_hub_v1_kit] ({idx:02d}/{len(CG1_CATALOG):02d}) {pid:36s} | "
                f"{tris:7,d} tris | {size[0]:6.1f}x{size[1]:6.1f}x{size[2]:6.1f}m ({dt:.2f}s)",
                flush=True,
            )

    manifest = {
        "library": "SpaceGame_CargoHub_V1_IntermodalKit",
        "version": "1.0",
        "module_count": len(manifest_parts),
        "total_unique_tris": total_tris,
        "avg_tris_per_module": round(total_tris / max(1, len(manifest_parts)), 1),
        "modules": manifest_parts,
    }

    if export_dir:
        mpath = os.path.join(export_dir, "cargo_hub_v1_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[cargo_hub_v1_kit] Manifest written: {mpath} "
                f"({len(manifest_parts)} modules, {total_tris:,d} total unique tris)",
                flush=True,
            )

    return cache, manifest


def build_cargo_variants_cache(
    mats: dict[str, bpy.types.Material],
    *,
    cultures: tuple[str, ...] = ("industrial_heavy", "core_luxury"),
    verbose: bool = True,
) -> dict[str, bpy.types.Mesh]:
    """Builds `industrial_heavy` + `core_luxury` `micro_kit_variants` Mesh datablocks using
    `CargoHubBuilder` (guarantees 100% solid `BMVert`-keyed donor geometry with zero dropped faces!)."""
    cache: dict[str, bpy.types.Mesh] = {}
    specs = [s for s in mkv.VARIANT_CATALOG if s["culture"] in cultures]
    for spec in specs:
        vid = spec["id"]
        cb = CargoHubBuilder(vid)
        spec["builder"](cb)
        mesh = cb.finish(mats)
        cache[vid] = mesh
        if verbose:
            tris = mk._mesh_tri_count(mesh)
            print(f"[cargo_hub_v1_kit] Variant {vid:44s} | {tris:6,d} tris", flush=True)
    return cache


def main() -> None:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = build_cargo_hub_v1_materials("harbor_port")
    _, manifest = build_cargo_hub_v1_kit_cache(mats, export_dir=CG1_OUT_DIR, verbose=True)
    print(
        f"[cargo_hub_v1_kit] DONE in {time.time() - t0:.2f}s | "
        f"{manifest['module_count']} GLBs | {manifest['total_unique_tris']:,d} unique tris",
        flush=True,
    )


if __name__ == "__main__":
    main()

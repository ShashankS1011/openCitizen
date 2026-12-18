"""Arden Temperate Forest Research Outpost & River-Cliff Landing Complex Kit (`arden_outpost_v1_kit.py`).

Showcases SpaceGame's 5 Permanent Manmade Design Laws (`Docs/MODULAR_GRAMMAR.md`) and
Temperate Climate / Moss PBR shaders on a lush forested mountain-river world
(Frank Lloyd Wright Fallingwater x Star Citizen MicroTech green valleys x Star Wars Andor Aldhani / Takodana):

  - ZERO bare/flat slabs: 100% world-aligned dual-scale CC0 scanned PBR (`concrete_brutalist` w/
    temperate moss & rain patina, `brushed_titanium`, `weathered_wood` cedar soffits,
    `interior_plaster` ceramic, `cliff_rock` mossy granite) + crisp 3D recessed architectural panel seams!
  - Unified purpose-sculpted structures (ZERO awkward side-by-side seam stitching!)
  - ONE cohesive Temperate High-Sci-Fi language (ZERO Earth wood cottages or pitched shingle roofs!)
  - ZERO `dark_metal` (diamond-plate) on smooth armor/concrete/trim/seats; `rusty_grate` strictly on `mk_grate`!
  - ZERO helicopter 'H' markings (`make_scifi_pad_material()` octagonal reticle `PAD 01`!)
  - ZERO blank white screens (`ui_screens_atlas.png` BIO-05 / NAV-01 / PRT-03 / MET-10 & `scifi_signage_atlas.png`)
  - Distinct material datablocks per slot + Blender 5.2.1-safe `foreach_get`/`foreach_set` material remapping!

10 Purpose-Sculpted Nanite-Tier Modules (target 420k-580k unique tris) exported to
`SourceAssets/generated/loc_kit/arden_outpost_v1/`:
  1.  ard_cantilever_research_pavilion_32m  - 32m cantilevered concrete & brushed-titanium gorge pavilion
  2.  ard_botanical_conservatory_dome_18m   - 18m asymmetric ribbed glass-and-titanium xenobotany dome
  3.  ard_cliff_starport_apron_28m          - 28m cantilevered mossy cliff landing pad (`PAD 01`, ZERO 'H'!)
  4.  ard_atmo_sensor_spire_34m             - 34m tapered titanium & ceramic ecological monitoring spire
  5.  ard_river_suspension_walkway_24m      - 24m parabolic titanium-arch & cedar-deck gorge footbridge
  6.  ard_crew_habitat_terrace_18m          - 18m 2-storey hillside eco-crew habitat w/ aerodynamic wing-roof
  7.  ard_hydro_generator_weir_20m          - 20m brutalist concrete & titanium micro-hydro turbine dam
  8.  ard_forest_conifer_hero_cluster       - High-detail layered multi-tier boreal conifers + mossy boulders + ferns
  9.  ard_field_supply_depot_16m            - 16m unified armored field logistics & equipment bay
  10. ard_cantilever_biolab_interior_24m    - 24m x 14m x 7m navigable cantilevered xenobotany & observatory interior

ALWAYS run on live NVIDIA L4 GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/arden_outpost_v1_kit.py \\
      --sync-out SourceAssets/generated/loc_kit/arden_outpost_v1
"""

from __future__ import annotations

import json
import math
import os
import random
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

from loc_kit import greeble_detail_lib as gdl  # noqa: E402
from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

ARD_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "arden_outpost_v1")


# ===========================================================================
# 1. Extended Canonical Material Slots (38 Frontier + 20 Arden Temperate Slots)
# ===========================================================================
ARD_EXTRA_SLOTS: list[str] = [
    "ard_concrete_moss",        # Warm-gray board-formed brutalist concrete w/ temperate moss & rain patina
    "ard_concrete_pier",        # Darker damp riverbed/cliff battered concrete w/ heavier moss & wet stain
    "ard_titanium_roof",        # Sleek satin brushed architectural titanium for sweeping wing-roofs & arches
    "ard_titanium_forged",      # Deep forged slate-titanium for trusses, mullions, haunches (ZERO dark_metal!)
    "ard_titanium_dark",        # Deep recessed architectural shadow-seam & louver steel (brushed_titanium)
    "ard_ceramic_warm",         # Warm stone-ivory architectural ceramic cladding & spire flutes
    "ard_cedar_soffit",         # Rich warm cedar architectural soffits, ceiling ribs & bridge deck planks
    "ard_slate_floor",          # Honed dark alpine slate stone floor / promenade paving
    "ard_accent_copper",        # Restrained architectural bronze-amber anodized trim accent
    "ard_pad_surface",          # make_scifi_pad_material() octagonal PAD 01 reticle (ZERO 'H'!)
    "ard_glass_tinted",         # Exterior forest-tinted architectural glazing (reveals warm interior glow)
    "ard_glass_clear",          # Ultra-clear anti-reflective panoramic glass (Observatory & Conservatory)
    "ard_window_amber",         # Rich warm-amber inhabited interior backing glow (non-uniform subtle warmth)
    "ard_emissive_amber",       # Warm amber hearth strip / lantern / veranda edge glow
    "ard_emissive_bio_teal",    # Soft emerald-teal xenobotanical conservatory & specimen cylinder glow
    "ard_emissive_hydro_cyan",  # Crisp hydro-cyan micro-turbine conduit & PAD 01 guidance glow
    "ard_moss_granite",         # Dual-scale mossy granite boulders & rock outcrops
    "ard_conifer_bark",         # Furrowed boreal pine/spruce bark
    "ard_conifer_needles_deep", # Deep Pacific-Northwest boreal spruce/fir pine needles w/ SSS
    "ard_conifer_needles_tip",  # Sunlit olive-emerald conifer new-growth tips & sword ferns w/ SSS
    "ard_armored_viewport",     # Wave 5A 100% opaque dark-anodized armored viewport (ZERO glass/translucency!)
]

# Wave 5A Tier-3 semantic palette mapping -> native Arden opaque slots (ZERO translucent glass!)
ARD_TIER3_PALETTE: dict[str, str] = {
    "hull": "ard_titanium_roof",
    "gunmetal": "ard_titanium_forged",
    "frame": "ard_titanium_forged",
    "dark": "ard_titanium_dark",
    "chrome": "mk_chrome",
    "brass": "ard_accent_copper",
    "copper": "ard_accent_copper",
    "rubber": "mk_upholstery",
    "fabric": "mk_upholstery",
    "wood": "ard_cedar_soffit",
    "concrete": "ard_concrete_moss",
    "grate": "mk_grate",
    "ceramic": "ard_ceramic_warm",
    "accent": "ard_accent_copper",
    "accent_red": "mk_accent_red",
    "accent_blue": "mk_accent_blue",
    "hazard": "mk_hazard_yellow",
    "emi_cyan": "ard_emissive_hydro_cyan",
    "emi_amber": "ard_emissive_amber",
    "emi_warm": "mk_emissive_warm",
    "emi_red": "mk_emissive_red",
    "emi_green": "ard_emissive_bio_teal",
    "ui_screen": "mk_ui_screen",
    "signage": "mk_signage_plate",
}

ARD_SLOTS: list[str] = list(mkf.FRONTIER_SLOTS) + ARD_EXTRA_SLOTS
ARD_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(ARD_SLOTS)}

ARD_BUCKETS: dict[str, tuple[float, int, float, int]] = {
    **mkf.FRONTIER_BUCKETS,
    "macro_conc":  (0.036, 3, 28.0, 0),  # Board-formed architectural concrete piers, decks & walls (3-seg bevel!)
    "macro_ti":    (0.022, 3, 26.0, 0),  # Sweeping brushed-titanium hoods, ribs & mullions (3-seg bevel!)
    "hull_subd":   (0.0,   0, 62.0, 2),  # Silky Catmull-Clark level-2 sculpted aerodynamic wing-roofs & hoods
    "foliage":     (0.0,   0, 68.0, 0),  # Crisp organic pine fronds, ferns & xenobotanical leaves
}


# ===========================================================================
# 2. World-Aligned Dual-Scale Temperate Moss/Rain PBR Shader System
# ===========================================================================
def _make_arden_world_pbr(
    name: str,
    base_id: str,
    *,
    tint: tuple[float, float, float] = (1.0, 1.0, 1.0),
    macro_scale: float = 0.11,
    detail_scale: float = 0.36,
    detail_blend: float = 0.50,
    metallic: float = 0.0,
    rough_lo: float = 0.55,
    rough_hi: float = 0.94,
    rough_bias: float = 0.0,
    bump_strength: float = 0.90,
    bump_distance: float = 0.10,
    rain_streak: float = 0.24,
    moss_amount: float = 0.36,
    ao_distance: float = 2.4,
    ao_strength: float = 0.68,
    edge_wear: float = 0.28,
    is_metal: bool = False,
    desat_raw: float | None = None,
    val_boost: float = 1.0,
    contrast: float = 0.26,
) -> bpy.types.Material:
    """Photoreal World-Aligned Dual-Scale Box-Projected CC0 Scanned PBR shader
    tailored for Arden's temperate misty forest climate (ZERO flat/bare slabs!).
    """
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
    out.location = (1650, 120)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1320, 120)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.44)
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.0)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1620, 0)

    mp_m = nt.nodes.new("ShaderNodeMapping")
    mp_m.location = (-1340, 320)
    mp_m.inputs["Scale"].default_value = (macro_scale, macro_scale, macro_scale)
    nt.links.new(geom.outputs["Position"], mp_m.inputs["Vector"])

    mp_d = nt.nodes.new("ShaderNodeMapping")
    mp_d.location = (-1340, -40)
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
        n.projection_blend = 0.24
        nt.links.new(vec_out, n.inputs["Vector"])
        return n

    col_m = _box_tex("col", "sRGB", mp_m.outputs["Vector"], (-1020, 560))
    col_d = _box_tex("col", "sRGB", mp_d.outputs["Vector"], (-1020, 260))
    ao_m = _box_tex("ao", "Non-Color", mp_m.outputs["Vector"], (-1020, -20))
    rough_m = _box_tex("rough", "Non-Color", mp_m.outputs["Vector"], (-1020, -280))
    rough_d = _box_tex("rough", "Non-Color", mp_d.outputs["Vector"], (-1020, -540))
    disp_m = _box_tex("disp", "Non-Color", mp_m.outputs["Vector"], (-1020, -800))
    disp_d = _box_tex("disp", "Non-Color", mp_d.outputs["Vector"], (-1020, -1060))

    if col_m is not None and col_d is not None:
        col_sock = pbr._mix_rgba(nt, "MIX", detail_blend, col_m.outputs["Color"], col_d.outputs["Color"], loc=(-740, 460))
    elif col_m is not None:
        col_sock = col_m.outputs["Color"]
    else:
        col_sock = tint

    bc = nt.nodes.new("ShaderNodeBrightContrast")
    bc.location = (-560, 460)
    bc.inputs["Bright"].default_value = 0.01 if not is_metal else 0.02
    bc.inputs["Contrast"].default_value = float(contrast)
    nt.links.new(col_sock, bc.inputs["Color"])
    col_sock = bc.outputs["Color"]

    if desat_raw is not None or abs(val_boost - 1.0) > 1e-3:
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.location = (-400, 460)
        hsv.inputs["Saturation"].default_value = float(desat_raw) if desat_raw is not None else 1.0
        hsv.inputs["Value"].default_value = float(val_boost)
        nt.links.new(col_sock, hsv.inputs["Color"])
        col_sock = hsv.outputs["Color"]

    col_sock = pbr._mix_rgba(nt, "MULTIPLY", 1.0, col_sock, tint, loc=(-240, 460))
    if ao_m is not None:
        col_sock = pbr._mix_rgba(nt, "MULTIPLY", 0.58, col_sock, ao_m.outputs["Color"], loc=(-80, 460))

    n_blotch = nt.nodes.new("ShaderNodeTexNoise")
    n_blotch.location = (-720, 740)
    n_blotch.inputs["Scale"].default_value = 0.055
    n_blotch.inputs["Detail"].default_value = 6.0
    n_blotch.inputs["Roughness"].default_value = 0.64
    nt.links.new(geom.outputs["Position"], n_blotch.inputs["Vector"])
    blotch_col = pbr._mix_rgba(
        nt, "MIX", n_blotch.outputs["Fac"],
        (0.78, 0.80, 0.78), (1.14, 1.13, 1.10),
        loc=(-480, 740), clamp_result=False,
    )
    col_sock = pbr._mix_rgba(nt, "MULTIPLY", 0.78, col_sock, blotch_col, loc=(80, 460))

    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-720, -140)
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    if rough_m is not None and rough_d is not None:
        r_tex = pbr._mix_float(nt, detail_blend, rough_m.outputs["Color"], rough_d.outputs["Color"], loc=(-640, -360))
    elif rough_m is not None:
        r_tex = rough_m.outputs["Color"]
    else:
        r_tex = 0.5 * (rough_lo + rough_hi)
    r_shifted = pbr._math(nt, "ADD", r_tex, rough_bias, loc=(-440, -360))
    r_var = pbr._map_range(nt, n_blotch.outputs["Fac"], 0.0, 1.0, -0.09, +0.09, loc=(-440, -520))
    rough_sock = pbr._map_range(
        nt, pbr._math(nt, "ADD", r_shifted, r_var, loc=(-260, -360)),
        rough_lo, rough_hi, rough_lo, rough_hi, loc=(-100, -360), clamp=True,
    )
    metal_sock = pbr._math(nt, "ADD", metallic, 0.0, loc=(-100, -560), use_clamp=True)

    if rain_streak > 1e-3:
        mp_str = nt.nodes.new("ShaderNodeMapping")
        mp_str.location = (-720, 940)
        mp_str.inputs["Scale"].default_value = (0.14, 0.14, 0.032)
        nt.links.new(geom.outputs["Position"], mp_str.inputs["Vector"])
        n_str = nt.nodes.new("ShaderNodeTexNoise")
        n_str.location = (-500, 940)
        n_str.inputs["Scale"].default_value = 1.0
        n_str.inputs["Detail"].default_value = 7.0
        n_str.inputs["Roughness"].default_value = 0.68
        nt.links.new(mp_str.outputs["Vector"], n_str.inputs["Vector"])
        str_raw = pbr._map_range(nt, n_str.outputs["Fac"], 0.48, 0.84, 0.0, 1.0, loc=(-320, 940), interp="SMOOTHSTEP")
        wall_w = pbr._map_range(nt, sep_n.outputs["Z"], 0.88, 0.30, 0.0, 1.0, loc=(-320, 1100))
        str_mask = pbr._math(
            nt, "MULTIPLY",
            pbr._math(nt, "MULTIPLY", str_raw, wall_w, loc=(-140, 980)),
            rain_streak, loc=(20, 980), use_clamp=True,
        )
        col_sock = pbr._mix_rgba(nt, "MIX", str_mask, col_sock, (0.065, 0.078, 0.060), loc=(240, 460))
        rough_sock = pbr._mix_float(nt, str_mask, rough_sock, 0.44, loc=(240, -360))

    ao_node = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_node.samples = 8
    ao_node.only_local = False
    ao_node.location = (80, 180)
    ao_node.inputs["Distance"].default_value = ao_distance
    ao_inv = pbr._math(nt, "SUBTRACT", 1.0, ao_node.outputs["AO"], loc=(260, 180), use_clamp=True)
    ao_cav = pbr._map_range(nt, ao_inv, 0.05, 0.60, 0.0, 1.0, loc=(420, 180), interp="SMOOTHSTEP")
    ao_fac = pbr._math(nt, "MULTIPLY", ao_cav, ao_strength, loc=(580, 180), use_clamp=True)
    col_sock = pbr._mix_rgba(nt, "MIX", ao_fac, col_sock, (0.032, 0.040, 0.030), loc=(460, 460))
    rough_sock = pbr._mix_float(nt, ao_fac, rough_sock, 0.90, loc=(460, -360))

    if edge_wear > 1e-3:
        n_sc = nt.nodes.new("ShaderNodeTexNoise")
        n_sc.location = (220, -680)
        n_sc.inputs["Scale"].default_value = 3.8
        n_sc.inputs["Detail"].default_value = 5.0
        nt.links.new(geom.outputs["Position"], n_sc.inputs["Vector"])
        pt_e = pbr._map_range(nt, geom.outputs["Pointiness"], 0.514, 0.588, 0.0, 1.0, loc=(400, -680), interp="SMOOTHSTEP")
        ew_fac = pbr._math(
            nt, "MULTIPLY",
            pbr._math(nt, "MULTIPLY", pt_e, n_sc.outputs["Fac"], loc=(560, -680)),
            edge_wear, loc=(700, -680), use_clamp=True,
        )
        edge_rgb = (0.68, 0.70, 0.72) if is_metal else (0.58, 0.56, 0.52)
        col_sock = pbr._mix_rgba(nt, "MIX", ew_fac, col_sock, edge_rgb, loc=(660, 460))
        if is_metal:
            rough_sock = pbr._mix_float(nt, ew_fac, rough_sock, 0.28, loc=(660, -360))
            metal_sock = pbr._mix_float(nt, ew_fac, metal_sock, 0.92, loc=(660, -560))

    normal_sock = None
    if disp_m is not None and bump_strength > 1e-3:
        bm_macro = nt.nodes.new("ShaderNodeBump")
        bm_macro.location = (-220, -960)
        bm_macro.inputs["Strength"].default_value = min(1.0, bump_strength * 0.90)
        bm_macro.inputs["Distance"].default_value = bump_distance * 2.0
        nt.links.new(disp_m.outputs["Color"], bm_macro.inputs["Height"])
        normal_sock = bm_macro.outputs["Normal"]

    if disp_d is not None and bump_strength > 1e-3:
        bm_det = nt.nodes.new("ShaderNodeBump")
        bm_det.location = (60, -960)
        bm_det.inputs["Strength"].default_value = min(1.0, bump_strength * 0.72)
        bm_det.inputs["Distance"].default_value = bump_distance
        nt.links.new(disp_d.outputs["Color"], bm_det.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, bm_det.inputs["Normal"])
        normal_sock = bm_det.outputs["Normal"]

    if moss_amount > 1e-3:
        n_m1 = nt.nodes.new("ShaderNodeTexNoise")
        n_m1.location = (420, -1040)
        n_m1.inputs["Scale"].default_value = 0.22
        n_m1.inputs["Detail"].default_value = 7.0
        n_m1.inputs["Roughness"].default_value = 0.68
        nt.links.new(geom.outputs["Position"], n_m1.inputs["Vector"])

        n_m2 = nt.nodes.new("ShaderNodeTexNoise")
        n_m2.location = (420, -1240)
        n_m2.inputs["Scale"].default_value = 2.6
        n_m2.inputs["Detail"].default_value = 6.0
        n_m2.inputs["Roughness"].default_value = 0.66
        nt.links.new(geom.outputs["Position"], n_m2.inputs["Vector"])

        m_drift = pbr._mix_float(nt, 0.40, n_m1.outputs["Fac"], n_m2.outputs["Fac"], loc=(620, -1100))
        m_off = pbr._math(nt, "MULTIPLY", pbr._math(nt, "SUBTRACT", m_drift, 0.5, loc=(760, -1100)), 0.50, loc=(880, -1100))
        up_mod = pbr._math(nt, "ADD", sep_n.outputs["Z"], m_off, loc=(880, -920))
        t_lo = 0.86 - moss_amount * 0.54
        t_hi = min(0.98, t_lo + 0.24)
        moss_up = pbr._map_range(nt, up_mod, t_lo, t_hi, 0.0, 1.0, loc=(1020, -920), interp="SMOOTHSTEP")
        moss_crev = pbr._math(nt, "MULTIPLY", ao_cav, moss_amount * 0.42, loc=(1020, -1100), use_clamp=True)
        moss_mask = pbr._math(
            nt, "MULTIPLY",
            pbr._math(nt, "MAXIMUM", moss_up, moss_crev, loc=(1120, -980)),
            min(1.0, moss_amount * 1.45),
            loc=(1220, -980), use_clamp=True,
        )
        moss_col = pbr._mix_rgba(
            nt, "MIX", n_m2.outputs["Fac"],
            (0.055, 0.130, 0.036), (0.145, 0.220, 0.068),
            loc=(880, 620),
        )
        col_sock = pbr._mix_rgba(nt, "MIX", moss_mask, col_sock, moss_col, loc=(980, 460))
        rough_sock = pbr._mix_float(nt, moss_mask, rough_sock, 0.78, loc=(980, -360))
        metal_sock = pbr._mix_float(nt, moss_mask, metal_sock, 0.0, loc=(980, -560))

        if normal_sock is not None:
            mb = nt.nodes.new("ShaderNodeBump")
            mb.location = (820, -760)
            mb.inputs["Strength"].default_value = 0.36
            mb.inputs["Distance"].default_value = 0.025
            nt.links.new(n_m2.outputs["Fac"], mb.inputs["Height"])
            mix_n = nt.nodes.new("ShaderNodeMix")
            mix_n.data_type = "VECTOR"
            mix_n.clamp_factor = True
            mix_n.location = (1060, -760)
            nt.links.new(pbr._math(nt, "MULTIPLY", moss_mask, 0.65, use_clamp=True), mix_n.inputs[0])
            nt.links.new(normal_sock, mix_n.inputs[4])
            nt.links.new(mb.outputs["Normal"], mix_n.inputs[5])
            normal_sock = mix_n.outputs[1]

    nt.links.new(col_sock, bsdf.inputs["Base Color"])
    nt.links.new(rough_sock, bsdf.inputs["Roughness"])
    nt.links.new(metal_sock, bsdf.inputs["Metallic"])
    if normal_sock is not None:
        nt.links.new(normal_sock, bsdf.inputs["Normal"])

    return mat


def _make_clear_arch_glass(
    name: str,
    tint: tuple[float, float, float] = (0.91, 0.96, 0.97),
    reflect_blend: float = 0.055,
) -> bpy.types.Material:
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
    glossy.inputs["Color"].default_value = (0.95, 0.98, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = 0.032
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(reflect_blend)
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


def _make_tinted_forest_glass(
    name: str,
    tint: tuple[float, float, float] = (0.16, 0.25, 0.24),
    reflect_blend: float = 0.20,
) -> bpy.types.Material:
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
    transp.inputs["Color"].default_value = (
        min(1.0, tint[0] * 2.3 + 0.34),
        min(1.0, tint[1] * 2.2 + 0.36),
        min(1.0, tint[2] * 2.1 + 0.34),
        1.0,
    )
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (0.78, 0.90, 0.88, 1.0)
    glossy.inputs["Roughness"].default_value = 0.040
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(reflect_blend)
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


def _make_ard_armored_viewport(
    name: str,
    tint: tuple[float, float, float] = (0.045, 0.068, 0.075),
    emit_rgb: tuple[float, float, float] = (0.96, 0.56, 0.18),
    emit_str: float = 0.28,
) -> bpy.types.Material:
    """Wave 5A 100% opaque Nanite-safe dark-anodized armored viewport (ZERO transparency/transmission)."""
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
    bsdf.inputs["Metallic"].default_value = 0.70
    bsdf.inputs["Roughness"].default_value = 0.14
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.72)
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.45)
    pbr._set_input_if_exists(bsdf, "Coat Roughness", 0.08)
    if bsdf.inputs.get("Emission Color") is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_warm_inhabited_window_mat(
    name: str,
    col_a: tuple[float, float, float] = (1.00, 0.54, 0.16),
    col_b: tuple[float, float, float] = (1.00, 0.82, 0.44),
    strength: float = 3.6,
) -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.42
    noise.inputs["Detail"].default_value = 4.0
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])
    col_mix = pbr._mix_rgba(nt, "MIX", noise.outputs["Fac"], col_a, col_b)
    str_mod = pbr._map_range(nt, noise.outputs["Fac"], 0.18, 0.85, strength * 0.48, strength * 1.32)
    bsdf.inputs["Base Color"].default_value = (0.14, 0.09, 0.05, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.55
    if bsdf.inputs.get("Emission Color") is not None:
        nt.links.new(col_mix, bsdf.inputs["Emission Color"])
        nt.links.new(str_mod, bsdf.inputs["Emission Strength"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_conifer_needle_material(
    name: str,
    deep_rgb: tuple[float, float, float],
    tip_rgb: tuple[float, float, float],
    roughness: float = 0.48,
    sss: float = 0.16,
) -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.36)
    pbr._set_input_if_exists(bsdf, "Subsurface Weight", sss)
    pbr._set_input_if_exists(bsdf, "Subsurface Scale", 0.025)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.45
    n_macro.inputs["Detail"].default_value = 6.0
    n_macro.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 22.0
    n_fine.inputs["Detail"].default_value = 6.0
    n_fine.inputs["Roughness"].default_value = 0.68
    nt.links.new(geom.outputs["Position"], n_fine.inputs["Vector"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.only_local = True
    ao.inputs["Distance"].default_value = 1.6

    col = pbr._mix_rgba(nt, "MIX", n_macro.outputs["Fac"], deep_rgb, tip_rgb)
    col = pbr._mix_rgba(nt, "MULTIPLY", 0.62, col, ao.outputs["AO"])
    nt.links.new(col, bsdf.inputs["Base Color"])

    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.52
    bm.inputs["Distance"].default_value = 0.032
    nt.links.new(n_fine.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_arden_palette(mode: str = "morning") -> dict[str, bpy.types.Material]:
    """Builds ALL 58 distinct material datablocks (`38` micro_kit+frontier + `20` Arden Temperate slots).
    Every slot owns a UNIQUE `bpy.types.Material` pointer (ZERO aliasing!) so `join()` never shifts indices!
    """
    twilight = (mode == "twilight")
    interior = (mode == "interior")
    pfx = f"ARD_{mode}"

    mats = mkf.build_theme_materials(
        "biodome_colony",
        climate="none" if interior else "temperate",
        climate_amount=0.0 if interior else 0.24,
        wealth=0.90 if interior else 0.80,
        wear=0.14 if interior else 0.26,
    )

    mats["mk_concrete"] = _make_arden_world_pbr(
        f"{pfx}_mk_concrete", "concrete_brutalist",
        tint=(0.64, 0.62, 0.58), macro_scale=0.12, detail_scale=0.38, detail_blend=0.52,
        metallic=0.0, rough_lo=0.64, rough_hi=0.94, bump_strength=0.92, bump_distance=0.10,
        rain_streak=0.0 if interior else 0.20, moss_amount=0.0 if interior else 0.30,
        ao_distance=2.2, ao_strength=0.68, edge_wear=0.26, is_metal=False, desat_raw=0.42, val_boost=1.18,
    )
    mats["mk_armor_hull"] = _make_arden_world_pbr(
        f"{pfx}_mk_armor_hull", "brushed_titanium",
        tint=(0.74, 0.76, 0.78), macro_scale=0.18, detail_scale=0.52, detail_blend=0.35,
        metallic=0.82, rough_lo=0.26, rough_hi=0.60, rough_bias=-0.06, bump_strength=0.62, bump_distance=0.04,
        rain_streak=0.0 if interior else 0.08, moss_amount=0.0 if interior else 0.10,
        ao_distance=1.6, ao_strength=0.58, edge_wear=0.30, is_metal=True, desat_raw=0.22, val_boost=2.10,
    )
    mats["mk_gunmetal"] = _make_arden_world_pbr(
        f"{pfx}_mk_gunmetal", "brushed_titanium",
        tint=(0.18, 0.21, 0.24), macro_scale=0.20, detail_scale=0.55, detail_blend=0.35,
        metallic=0.86, rough_lo=0.28, rough_hi=0.64, rough_bias=-0.04, bump_strength=0.62, bump_distance=0.04,
        rain_streak=0.0 if interior else 0.08, moss_amount=0.0 if interior else 0.10,
        ao_distance=1.4, ao_strength=0.60, edge_wear=0.36, is_metal=True, desat_raw=0.20, val_boost=1.95,
    )
    mats["mk_steel_frame"] = _make_arden_world_pbr(
        f"{pfx}_mk_steel_frame", "brushed_titanium",
        tint=(0.30, 0.34, 0.37), macro_scale=0.20, detail_scale=0.55, detail_blend=0.35,
        metallic=0.82, rough_lo=0.30, rough_hi=0.66, rough_bias=-0.04, bump_strength=0.64, bump_distance=0.04,
        rain_streak=0.0 if interior else 0.08, moss_amount=0.0 if interior else 0.12,
        ao_distance=1.5, ao_strength=0.60, edge_wear=0.36, is_metal=True, desat_raw=0.20, val_boost=1.95,
    )
    mats["mk_steel_dark"] = _make_arden_world_pbr(
        f"{pfx}_mk_steel_dark", "brushed_titanium",
        tint=(0.09, 0.11, 0.13), macro_scale=0.22, detail_scale=0.58, detail_blend=0.35,
        metallic=0.78, rough_lo=0.36, rough_hi=0.72, rough_bias=0.02, bump_strength=0.55, bump_distance=0.035,
        rain_streak=0.0, moss_amount=0.0,
        ao_distance=1.2, ao_strength=0.58, edge_wear=0.24, is_metal=True, desat_raw=0.18, val_boost=1.80,
    )
    mats["mk_upholstery"] = pbr.get_layered_material(
        f"{pfx}_mk_upholstery", "canvas_tarp",
        tint=(0.48, 0.32, 0.20), climate="none", climate_amount=0.0,
        wealth=0.84, wear=0.18, uv_scale=1.65, triplanar=True,
        rough_bias=0.16, metallic_override=0.0, bump_strength=0.58,
    )
    mats["mk_accent_paint"] = _make_arden_world_pbr(
        f"{pfx}_mk_accent_paint", "brushed_titanium",
        tint=(0.74, 0.44, 0.20), macro_scale=0.24, detail_scale=0.58, detail_blend=0.32,
        metallic=0.36, rough_lo=0.34, rough_hi=0.68, bump_strength=0.50, bump_distance=0.03,
        rain_streak=0.0, moss_amount=0.0, ao_distance=1.2, ao_strength=0.45, edge_wear=0.28,
        is_metal=False, desat_raw=0.22, val_boost=1.85,
    )
    mats["mkf_weathered_wood"] = _make_arden_world_pbr(
        f"{pfx}_mkf_cedar", "weathered_wood",
        tint=(0.64, 0.40, 0.22), macro_scale=0.24, detail_scale=0.62, detail_blend=0.50,
        metallic=0.0, rough_lo=0.56, rough_hi=0.88, bump_strength=0.84, bump_distance=0.045,
        rain_streak=0.0, moss_amount=0.0 if interior else 0.08,
        ao_distance=1.4, ao_strength=0.55, edge_wear=0.18, is_metal=False, desat_raw=0.88, val_boost=1.18,
    )
    mats["mk_glass"] = _make_clear_arch_glass(
        f"{pfx}_mk_glass", tint=(0.88, 0.95, 0.96), reflect_blend=0.07,
    )

    em_mult = 2.15 if twilight else 1.0
    mats["mk_emissive_amber"] = pbr.get_emissive_material(f"{pfx}_mk_amber", (1.00, 0.62, 0.22), strength=7.5 * em_mult)
    mats["mk_emissive_warm"] = pbr.get_emissive_material(f"{pfx}_mk_warm", (1.00, 0.84, 0.56), strength=7.0 * em_mult)
    mats["mk_emissive_cyan"] = pbr.get_emissive_material(f"{pfx}_mk_cyan", (0.12, 0.90, 1.00), strength=8.5 * em_mult)
    mats["mk_emissive_red"] = pbr.get_emissive_material(f"{pfx}_mk_red", (1.00, 0.16, 0.08), strength=9.5 * em_mult)
    mats["mkf_emissive_green"] = pbr.get_emissive_material(f"{pfx}_mkf_green", (0.20, 0.96, 0.58), strength=6.8 * em_mult)

    mats["mk_ui_screen"] = mk._make_atlas_material(
        f"{pfx}_mk_ui", mk.UI_ATLAS_PATH,
        emission_strength=4.6 if interior else 3.4, roughness=0.12, base_mult=0.20,
    )
    mats["mk_signage_plate"] = mk._make_atlas_material(
        f"{pfx}_mk_signage", mk.SIGNAGE_ATLAS_PATH,
        emission_strength=2.4 * (1.35 if twilight else 1.0), roughness=0.28, base_mult=0.52,
    )

    # --- 20 Dedicated Arden Temperate Outpost Slots (100% Distinct Datablocks!) ---
    mats["ard_concrete_moss"] = _make_arden_world_pbr(
        f"{pfx}_ard_concrete_moss", "concrete_brutalist",
        tint=(0.66, 0.64, 0.59),
        macro_scale=0.11, detail_scale=0.35, detail_blend=0.52,
        metallic=0.0, rough_lo=0.64, rough_hi=0.95, rough_bias=0.02,
        bump_strength=0.96, bump_distance=0.11,
        rain_streak=0.0 if interior else 0.22,
        moss_amount=0.0 if interior else 0.34,
        ao_distance=2.6, ao_strength=0.72, edge_wear=0.30,
        is_metal=False, desat_raw=0.44, val_boost=1.22, contrast=0.34,
    )
    mats["ard_concrete_pier"] = _make_arden_world_pbr(
        f"{pfx}_ard_concrete_pier", "concrete_brutalist",
        tint=(0.50, 0.49, 0.46),
        macro_scale=0.10, detail_scale=0.32, detail_blend=0.54,
        metallic=0.0, rough_lo=0.58, rough_hi=0.94, rough_bias=0.0,
        bump_strength=1.05, bump_distance=0.13,
        rain_streak=0.32, moss_amount=0.48,
        ao_distance=3.0, ao_strength=0.76, edge_wear=0.28,
        is_metal=False, desat_raw=0.38, val_boost=1.10, contrast=0.38,
    )
    mats["ard_titanium_roof"] = _make_arden_world_pbr(
        f"{pfx}_ard_titanium_roof", "brushed_titanium",
        tint=(0.78, 0.80, 0.82),
        macro_scale=0.14, detail_scale=0.42, detail_blend=0.32,
        metallic=0.84, rough_lo=0.22, rough_hi=0.54, rough_bias=-0.08,
        bump_strength=0.68, bump_distance=0.048,
        rain_streak=0.0 if interior else 0.08,
        moss_amount=0.0 if interior else 0.08,
        ao_distance=2.0, ao_strength=0.58, edge_wear=0.34,
        is_metal=True, desat_raw=0.18, val_boost=2.20, contrast=0.24,
    )
    mats["ard_titanium_forged"] = _make_arden_world_pbr(
        f"{pfx}_ard_titanium_forged", "brushed_titanium",
        tint=(0.22, 0.25, 0.28),
        macro_scale=0.18, detail_scale=0.48, detail_blend=0.34,
        metallic=0.86, rough_lo=0.26, rough_hi=0.60, rough_bias=-0.04,
        bump_strength=0.66, bump_distance=0.045,
        rain_streak=0.0 if interior else 0.08,
        moss_amount=0.0 if interior else 0.08,
        ao_distance=1.8, ao_strength=0.62, edge_wear=0.40,
        is_metal=True, desat_raw=0.20, val_boost=1.98, contrast=0.24,
    )
    mats["ard_titanium_dark"] = _make_arden_world_pbr(
        f"{pfx}_ard_titanium_dark", "brushed_titanium",
        tint=(0.09, 0.11, 0.13),
        macro_scale=0.20, detail_scale=0.54, detail_blend=0.32,
        metallic=0.80, rough_lo=0.36, rough_hi=0.72, rough_bias=0.02,
        bump_strength=0.58, bump_distance=0.038,
        rain_streak=0.0, moss_amount=0.0,
        ao_distance=1.4, ao_strength=0.62, edge_wear=0.26,
        is_metal=True, desat_raw=0.18, val_boost=1.80, contrast=0.22,
    )
    mats["ard_ceramic_warm"] = _make_arden_world_pbr(
        f"{pfx}_ard_ceramic_warm", "interior_plaster",
        tint=(0.88, 0.86, 0.82),
        macro_scale=0.16, detail_scale=0.48, detail_blend=0.42,
        metallic=0.04, rough_lo=0.36, rough_hi=0.70, rough_bias=-0.10,
        bump_strength=0.52, bump_distance=0.035,
        rain_streak=0.0 if interior else 0.08,
        moss_amount=0.0 if interior else 0.08,
        ao_distance=1.8, ao_strength=0.50, edge_wear=0.18,
        is_metal=False, desat_raw=0.42, val_boost=1.12, contrast=0.20,
    )
    mats["ard_cedar_soffit"] = _make_arden_world_pbr(
        f"{pfx}_ard_cedar_soffit", "weathered_wood",
        tint=(0.64, 0.39, 0.21),
        macro_scale=0.26, detail_scale=0.68, detail_blend=0.52,
        metallic=0.0, rough_lo=0.52, rough_hi=0.84, rough_bias=-0.04,
        bump_strength=0.86, bump_distance=0.048,
        rain_streak=0.0, moss_amount=0.0 if interior else 0.05,
        ao_distance=1.4, ao_strength=0.55, edge_wear=0.18,
        is_metal=False, desat_raw=0.92, val_boost=1.24, contrast=0.26,
    )
    mats["ard_slate_floor"] = _make_arden_world_pbr(
        f"{pfx}_ard_slate_floor", "concrete_brutalist",
        tint=(0.24, 0.26, 0.28),
        macro_scale=0.14, detail_scale=0.44, detail_blend=0.50,
        metallic=0.08, rough_lo=0.28 if interior else 0.44, rough_hi=0.68 if interior else 0.84,
        rough_bias=-0.12 if interior else -0.02,
        bump_strength=0.74, bump_distance=0.055,
        rain_streak=0.0, moss_amount=0.0 if interior else 0.12,
        ao_distance=1.8, ao_strength=0.62, edge_wear=0.20,
        is_metal=False, desat_raw=0.28, val_boost=1.10, contrast=0.30,
    )
    mats["ard_accent_copper"] = _make_arden_world_pbr(
        f"{pfx}_ard_accent_copper", "brushed_titanium",
        tint=(0.80, 0.50, 0.22),
        macro_scale=0.24, detail_scale=0.62, detail_blend=0.32,
        metallic=0.76, rough_lo=0.24, rough_hi=0.56, rough_bias=-0.10,
        bump_strength=0.54, bump_distance=0.032,
        rain_streak=0.0, moss_amount=0.0,
        ao_distance=1.2, ao_strength=0.50, edge_wear=0.34,
        is_metal=True, desat_raw=0.26, val_boost=2.10, contrast=0.20,
    )
    mats["ard_pad_surface"] = pbr.make_scifi_pad_material(
        f"{pfx}_ard_pad_surface", climate="temperate", wealth=0.82,
    )
    mats["ard_glass_tinted"] = _make_tinted_forest_glass(
        f"{pfx}_ard_glass_tinted",
        tint=(0.14, 0.22, 0.23),
        reflect_blend=0.18 if not twilight else 0.10,
    )
    mats["ard_glass_clear"] = _make_clear_arch_glass(
        f"{pfx}_ard_glass_clear",
        tint=(0.92, 0.97, 0.98),
        reflect_blend=0.045,
    )
    mats["ard_window_amber"] = _make_warm_inhabited_window_mat(
        f"{pfx}_ard_window_amber",
        col_a=(1.00, 0.44, 0.10) if twilight else (0.94, 0.48, 0.14),
        col_b=(1.00, 0.74, 0.30) if twilight else (1.00, 0.72, 0.30),
        strength=11.5 if twilight else 1.75,
    )
    mats["ard_emissive_amber"] = pbr.get_emissive_material(
        f"{pfx}_ard_em_amber", (1.00, 0.62, 0.20), strength=15.0 if twilight else 7.6,
    )
    mats["ard_emissive_bio_teal"] = pbr.get_emissive_material(
        f"{pfx}_ard_em_bio_teal", (0.14, 0.96, 0.64), strength=15.0 if twilight else 7.4,
    )
    mats["ard_emissive_hydro_cyan"] = pbr.get_emissive_material(
        f"{pfx}_ard_em_hydro_cyan", (0.10, 0.88, 1.00), strength=18.0 if twilight else 9.2,
    )
    mats["ard_moss_granite"] = _make_arden_world_pbr(
        f"{pfx}_ard_moss_granite", "cliff_rock",
        tint=(0.44, 0.46, 0.45),
        macro_scale=0.14, detail_scale=0.42, detail_blend=0.52,
        metallic=0.0, rough_lo=0.72, rough_hi=0.96,
        bump_strength=1.08, bump_distance=0.16,
        rain_streak=0.22, moss_amount=0.62,
        ao_distance=2.2, ao_strength=0.72, edge_wear=0.16,
        is_metal=False, desat_raw=0.52, val_boost=1.08, contrast=0.34,
    )
    mats["ard_conifer_bark"] = _make_arden_world_pbr(
        f"{pfx}_ard_conifer_bark", "weathered_wood",
        tint=(0.28, 0.20, 0.14),
        macro_scale=0.45, detail_scale=1.25, detail_blend=0.55,
        metallic=0.0, rough_lo=0.76, rough_hi=0.96,
        bump_strength=1.05, bump_distance=0.07,
        rain_streak=0.12, moss_amount=0.20,
        ao_distance=1.2, ao_strength=0.64, edge_wear=0.10,
        is_metal=False, desat_raw=0.82, val_boost=0.86, contrast=0.32,
    )
    mats["ard_conifer_needles_deep"] = _make_conifer_needle_material(
        f"{pfx}_ard_needles_deep",
        deep_rgb=(0.025, 0.088, 0.036),
        tip_rgb=(0.072, 0.172, 0.058),
        roughness=0.50, sss=0.14,
    )
    mats["ard_conifer_needles_tip"] = _make_conifer_needle_material(
        f"{pfx}_ard_needles_tip",
        deep_rgb=(0.055, 0.155, 0.048),
        tip_rgb=(0.140, 0.285, 0.082),
        roughness=0.44, sss=0.22,
    )
    mats["ard_armored_viewport"] = _make_ard_armored_viewport(
        f"{pfx}_ard_armored_viewport",
        tint=(0.042, 0.068, 0.074),
        emit_rgb=(0.98, 0.58, 0.18),
        emit_str=0.42 if twilight else 0.26,
    )
    return mats


# ===========================================================================
# 3. ArdenBuilder (58 Unified Slots + Blender 5.2.1-Safe Material Indexing + Lush Foliage)
# ===========================================================================
def _superellipse_ring(
    rx: float, ry: float, z: float, segs: int = 36, power: float = 2.8, cx: float = 0.0, cy: float = 0.0
) -> list[Vector]:
    pts: list[Vector] = []
    exp = 2.0 / max(1.0, power)
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        x = math.copysign(abs(ca) ** exp, ca) * rx + cx
        y = math.copysign(abs(sa) ** exp, sa) * ry + cy
        pts.append(Vector((x, y, z)))
    return pts


class ArdenBuilder(mkf.FrontierMicroBuilder):
    """High-craft sculptural temperate-sci-fi builder with 58 slots, exact pad/atlas UVs,
    parabolic arches, architectural panel reveals, gnarled bonsai, mossy boulders, and lush boreal conifers.
    """

    def __init__(self, name: str):
        super().__init__(name)
        self.uv_polys: list[tuple[list[tuple[float, float, float]], str, list[tuple[float, float]]]] = []

    def _tag(self, faces, mat: str) -> None:
        idx = ARD_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def pad_octagon_deck(
        self,
        center: tuple[float, float, float],
        radius: float,
        mat: str = "ard_pad_surface",
        uv_span: float | None = None,
    ) -> None:
        cx, cy, cz = center
        span = (radius * 2.0) if uv_span is None else float(uv_span)
        pts: list[tuple[float, float, float]] = []
        uvs: list[tuple[float, float]] = []
        for i in range(8):
            a = math.radians(22.5 + i * 45.0)
            lx = math.cos(a) * radius
            ly = math.sin(a) * radius
            p_world = self.xform @ Vector((cx + lx, cy + ly, cz))
            pts.append(tuple(p_world))
            uvs.append((0.5 + lx / span, 0.5 + ly / span))
        self.uv_polys.append((pts, mat, uvs))

    def loft_rings(
        self,
        rings: list[list[Vector]],
        mat: str = "ard_titanium_roof",
        bucket: str = "smooth",
        cap_start: bool = True,
        cap_end: bool = True,
    ) -> None:
        if len(rings) < 2:
            return
        n = len(rings[0])
        bm = self._bm(bucket)
        v_rings = [[bm.verts.new(self.xform @ p) for p in r] for r in rings]
        faces = []
        for ri in range(len(v_rings) - 1):
            r0, r1 = v_rings[ri], v_rings[ri + 1]
            for i in range(n):
                j = (i + 1) % n
                try:
                    faces.append(bm.faces.new([r0[i], r0[j], r1[j], r1[i]]))
                except ValueError:
                    pass
        if cap_start:
            try:
                faces.append(bm.faces.new(list(reversed(v_rings[0]))))
            except ValueError:
                pass
        if cap_end:
            try:
                faces.append(bm.faces.new(v_rings[-1]))
            except ValueError:
                pass
        self._tag(faces, mat)

    def sweep_rect_profile(
        self,
        pts: list[Vector],
        width: float,
        height: float,
        mat: str = "ard_titanium_roof",
        bucket: str = "macro_ti",
        cap_ends: bool = True,
        taper_ends: float = 1.0,
    ) -> None:
        if len(pts) < 2:
            return
        rings: list[list[Vector]] = []
        n_pts = len(pts)
        for i, p in enumerate(pts):
            if i == 0:
                t = (pts[1] - pts[0]).normalized()
            elif i == n_pts - 1:
                t = (pts[-1] - pts[-2]).normalized()
            else:
                t = (pts[i + 1] - pts[i - 1]).normalized()
            up_ref = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.92 else Vector((0.0, 1.0, 0.0))
            side = t.cross(up_ref).normalized()
            up = side.cross(t).normalized()
            s_param = 1.0 - abs(2.0 * i / max(1, n_pts - 1) - 1.0)
            sc = taper_ends + (1.0 - taper_ends) * (s_param ** 0.7)
            hw = width * 0.5 * sc
            hh = height * 0.5 * sc
            rings.append([
                p - side * hw - up * hh,
                p + side * hw - up * hh,
                p + side * hw + up * hh,
                p - side * hw + up * hh,
            ])
        self.loft_rings(rings, mat=mat, bucket=bucket, cap_start=cap_ends, cap_end=cap_ends)

    def add_panel_seam_grooves(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        z_levels: list[float],
        *,
        axis: str = "Y",
        depth: float = 0.08,
        groove_h: float = 0.075,
        mat: str = "ard_titanium_dark",
    ) -> None:
        cx, cy, _ = center
        for zl in z_levels:
            if axis == "Y":
                self.box((cx, cy, zl), (width, depth, groove_h), mat=mat, bucket="raw")
            else:
                self.box((cx, cy, zl), (depth, width, groove_h), mat=mat, bucket="raw")

    def sculpted_boulder(
        self,
        center: tuple[float, float, float],
        radii: tuple[float, float, float],
        seed: int = 1,
        mat: str = "ard_moss_granite",
        subdiv: int = 4,
    ) -> None:
        """High-poly organically faceted, moss-ready granite boulder (subdiv=4 for crisp craggy silhouette!)."""
        bm = self._bm("smooth")
        res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
        verts = res["verts"]
        rx, ry, rz = radii
        cx, cy, cz = center
        p1 = seed * 1.37
        p2 = seed * 2.91
        for v in verts:
            nx, ny, nz = v.co.x, v.co.y, v.co.z
            d1 = 0.22 * math.sin(nx * 2.7 + p1) * math.cos(ny * 2.4 - p2)
            d2 = 0.14 * math.sin((ny * 4.3 + nz * 3.9) + p1 * 1.7)
            d3 = 0.07 * math.cos((nx * 6.5 - nz * 5.6) + p2)
            r_mod = 1.0 + d1 + d2 + d3
            lx, ly, lz = nx * rx * r_mod, ny * ry * r_mod, nz * rz * r_mod
            if lz < -rz * 0.42:
                lz = -rz * 0.42 + (lz + rz * 0.42) * 0.25
            v.co = self.xform @ Vector((cx + lx, cy + ly, cz + lz))
        vset = set(verts)
        self._tag([f for f in bm.faces if all(v in vset for v in f.verts)], mat)

    def sculpted_fern_tuft(
        self,
        origin: tuple[float, float, float],
        radius: float = 0.85,
        fronds: int = 14,
        seed: int = 1,
    ) -> None:
        rng = random.Random(seed)
        ox, oy, oz = origin
        bm = self._bm("foliage")
        for fi in range(fronds):
            ang = (2.0 * math.pi * fi / fronds) + rng.uniform(-0.20, 0.20)
            f_len = radius * rng.uniform(0.68, 1.18)
            f_w = f_len * rng.uniform(0.17, 0.24)
            pitch = rng.uniform(0.32, 0.92)
            ca, sa = math.cos(ang), math.sin(ang)
            mat = "ard_conifer_needles_tip" if (fi % 2 == 0) else "ard_conifer_needles_deep"
            segs = 7
            rows = []
            for s in range(segs + 1):
                t = s / segs
                r_dist = f_len * t
                z_arch = f_len * (math.sin(pitch) * t - 0.56 * (t ** 2.05))
                w_prof = (math.sin(t * math.pi) ** 0.70) * f_w * (1.0 - 0.20 * t)
                v_fold = w_prof * 0.25
                mid = Vector((ox + ca * r_dist, oy + sa * r_dist, oz + max(0.02, z_arch)))
                side = Vector((-sa, ca, 0.0)) * w_prof
                up_v = Vector((0.0, 0.0, v_fold))
                rows.append((
                    bm.verts.new(self.xform @ (mid - side + up_v)),
                    bm.verts.new(self.xform @ mid),
                    bm.verts.new(self.xform @ (mid + side + up_v)),
                ))
            faces = []
            for s in range(segs):
                l0, c0, r0 = rows[s]
                l1, c1, r1 = rows[s + 1]
                for q in ((l0, c0, c1, l1), (c0, r0, r1, c1)):
                    try:
                        faces.append(bm.faces.new(q))
                    except ValueError:
                        pass
            self._tag(faces, mat)

    def _needle_bough_spray(
        self,
        base: Vector,
        direction: Vector,
        length: float,
        width: float,
        droop: float,
        mat: str,
        seed: int,
        dense: bool = True,
    ) -> None:
        """Builds a lush multi-frond 3D pine-needle bough cluster with 5 angled feathery sub-sprays!"""
        bm = self._bm("foliage")
        d = direction.normalized()
        up = Vector((0.0, 0.0, 1.0))

        # 5 overlapping feathery angled needle shootlets per bough (3 for lightweight scatter trees!)
        if dense:
            sub_configs = [
                (0.00,  0.00, 1.00, 0.90, 0.00),
                (-0.44, -0.10, 0.78, 0.72, 0.20),
                (+0.44, -0.08, 0.78, 0.72, 0.24),
                (-0.68, +0.14, 0.56, 0.58, 0.44),
                (+0.68, +0.12, 0.56, 0.58, 0.48),
            ]
        else:
            sub_configs = [
                (0.00,  0.00, 1.00, 0.92, 0.00),
                (-0.48, -0.08, 0.74, 0.72, 0.22),
                (+0.48, -0.06, 0.74, 0.72, 0.26),
            ]

        for s_idx, (yaw_off, pitch_off, len_m, w_m, start_t) in enumerate(sub_configs):
            cy, sy = math.cos(yaw_off), math.sin(yaw_off)
            sd = Vector((d.x * cy - d.y * sy, d.x * sy + d.y * cy, d.z + pitch_off)).normalized()
            s_side = Vector((-sd.y, sd.x, 0.0))
            if s_side.length > 1e-4:
                s_side.normalize()
            else:
                s_side = Vector((1.0, 0.0, 0.0))
            # Natural roll twist so boughs aren't flat horizontal pancakes!
            roll = math.sin(seed * 1.3 + s_idx * 2.1) * 0.35
            s_up = (up * math.cos(roll) + s_side * math.sin(roll)).normalized()
            s_side = sd.cross(s_up).normalized()

            p_start = base + d * (length * start_t) - up * (droop * start_t * start_t)
            sl = length * len_m
            sw = width * w_m
            segs = 4
            top_rows = []
            bot_rows = []
            for i in range(segs + 1):
                t = i / segs
                z_curve = -droop * (t * (1.0 - 0.32 * t)) + 0.16 * sl * (t ** 2.8)
                p = p_start + sd * (sl * t) + up * z_curve
                # Feathery irregular serrated width profile
                w_env = (0.28 + 0.92 * math.sin(t * math.pi * 0.92)) * sw * (1.0 - 0.62 * (t ** 1.7))
                w_env *= 0.80 + 0.34 * math.sin((i * 1.9 + seed + s_idx) * 2.3)
                thick = max(0.035, w_env * 0.34)
                v_l = bm.verts.new(self.xform @ (p - s_side * w_env - s_up * (thick * 0.30)))
                v_c = bm.verts.new(self.xform @ (p + s_up * thick))
                v_r = bm.verts.new(self.xform @ (p + s_side * w_env - s_up * (thick * 0.30)))
                v_b = bm.verts.new(self.xform @ (p - s_up * (thick * 0.55)))
                top_rows.append((v_l, v_c, v_r))
                bot_rows.append((v_l, v_b, v_r))
            faces = []
            for i in range(segs):
                tl0, tc0, tr0 = top_rows[i]
                tl1, tc1, tr1 = top_rows[i + 1]
                bl0, bc0, br0 = bot_rows[i]
                bl1, bc1, br1 = bot_rows[i + 1]
                for q in (
                    (tl0, tc0, tc1, tl1),
                    (tc0, tr0, tr1, tc1),
                    (bl1, bc1, bc0, bl0),
                    (bc1, br1, br0, bc0),
                ):
                    try:
                        faces.append(bm.faces.new(q))
                    except ValueError:
                        pass
            self._tag(faces, mat)

    def sculpted_conifer_tree(
        self,
        base_pos: tuple[float, float, float],
        height: float = 16.0,
        crown_radius: float = 3.4,
        trunk_r: float = 0.36,
        whorls: int = 16,
        seed: int = 1,
        dense: bool = True,
    ) -> None:
        """Lush, full-bodied Pacific-Northwest boreal Douglas-fir / Sitka-spruce (ZERO primitive cones!)."""
        rng = random.Random(seed)
        bx, by, bz = base_pos
        lean_x = rng.uniform(-0.32, 0.32)
        lean_y = rng.uniform(-0.32, 0.32)

        def _trunk_pt(t: float) -> Vector:
            bend = math.sin(t * math.pi) * 0.24
            return Vector((
                bx + lean_x * t + bend * math.cos(seed * 1.7),
                by + lean_y * t + bend * math.sin(seed * 2.1),
                bz + height * t,
            ))

        # 1. Organic Tapered Bark Trunk + 5 Flared Surface Roots
        trunk_rings: list[list[Vector]] = []
        t_steps = 12
        segs = 12 if dense else 8
        for si in range(t_steps + 1):
            t = si / t_steps
            c = _trunk_pt(t)
            flare = 1.0 + 0.56 * ((1.0 - t) ** 4.0)
            r = max(0.030, trunk_r * ((1.0 - 0.90 * t) ** 0.85) * flare)
            ring = []
            for k in range(segs):
                a = 2.0 * math.pi * k / segs
                flute = 1.0 + (0.24 * math.sin(a * 5.0 + seed) * ((1.0 - t) ** 3.0))
                ring.append(Vector((c.x + math.cos(a) * r * flute, c.y + math.sin(a) * r * flute, c.z)))
            trunk_rings.append(ring)
        self.loft_rings(trunk_rings, mat="ard_conifer_bark", bucket="smooth", cap_start=True, cap_end=True)

        for ri in range(5):
            ra = (2.0 * math.pi * ri / 5.0) + rng.uniform(-0.25, 0.25)
            p_top = Vector((bx + math.cos(ra) * trunk_r * 0.7, by + math.sin(ra) * trunk_r * 0.7, bz + 0.75))
            p_bot = Vector((bx + math.cos(ra) * trunk_r * 2.8, by + math.sin(ra) * trunk_r * 2.8, bz - 0.35))
            self.tube(tuple(p_top), tuple(p_bot), trunk_r * 0.34, "ard_conifer_bark", segs=7, bucket="smooth", r1=trunk_r * 0.14)

        # 2. Dense Irregular Overlapping Multi-Tier Whorls (natural feathery tapering right up to apex!)
        crown_start = rng.uniform(0.14, 0.20)
        for wi in range(whorls):
            wt = wi / max(1, whorls - 1)
            t_h = crown_start + wt * (0.98 - crown_start) + rng.uniform(-0.012, 0.012)
            t_h = max(0.12, min(0.985, t_h))
            origin = _trunk_pt(t_h)

            # Natural full-bodied evergreen silhouette tapering gracefully to a feathered spire point
            env = ((1.0 - wt * 0.92) ** 0.78) * (0.84 + 0.30 * math.sin(wt * 8.2 + seed))
            tier_len = max(0.32, crown_radius * env)
            n_branches = max(4, int(round(7.6 - wt * 3.4)))
            base_yaw = wi * 2.39996 + rng.uniform(-0.22, 0.22)

            for bi in range(n_branches):
                ang = base_yaw + (2.0 * math.pi * bi / n_branches) + rng.uniform(-0.26, 0.26)
                b_len = tier_len * rng.uniform(0.76, 1.24)
                # Lower boughs sweep down gracefully; upper spire limbs lift subtly
                pitch_z = -0.32 * (1.0 - wt) + 0.24 * wt + rng.uniform(-0.12, 0.12)
                b_dir = Vector((math.cos(ang), math.sin(ang), pitch_z)).normalized()

                if wt < 0.65:
                    p_tip = origin + b_dir * (b_len * 0.72)
                    b_rad = max(0.022, trunk_r * 0.22 * (1.0 - wt * 0.68))
                    self.tube(tuple(origin), tuple(p_tip), b_rad, "ard_conifer_bark", segs=6, bucket="smooth", r1=b_rad * 0.32)

                droop = b_len * (0.26 * (1.0 - wt * 0.72))
                mat_needle = "ard_conifer_needles_tip" if ((wi + bi) % 3 == 0 or wt > 0.72) else "ard_conifer_needles_deep"
                self._needle_bough_spray(
                    origin + b_dir * (trunk_r * 0.35),
                    b_dir,
                    length=b_len,
                    width=max(0.24, b_len * 0.46),
                    droop=droop,
                    mat=mat_needle,
                    seed=seed * 31 + wi * 13 + bi,
                    dense=dense,
                )

    def sculpted_gnarled_bonsai(
        self,
        base_pos: tuple[float, float, float],
        height: float = 3.8,
        seed: int = 99,
    ) -> None:
        """Sculpts a museum-grade twisted gnarled indoor architectural bonsai tree with sweeping S-curve
        trunk, spreading sculptural branches, and dense organic curved 3D leaf canopies!
        """
        rng = random.Random(seed)
        bx, by, bz = base_pos
        trunk_pts = [
            Vector((bx, by, bz)),
            Vector((bx - 0.18, by + 0.10, bz + height * 0.22)),
            Vector((bx + 0.28, by - 0.14, bz + height * 0.48)),
            Vector((bx - 0.12, by - 0.22, bz + height * 0.74)),
            Vector((bx + 0.16, by - 0.08, bz + height * 0.94)),
        ]
        t_rings: list[list[Vector]] = []
        n_steps = 22
        for si in range(n_steps + 1):
            t = si / n_steps
            seg_f = t * (len(trunk_pts) - 1)
            i0 = min(len(trunk_pts) - 2, int(seg_f))
            lt = seg_f - i0
            c = trunk_pts[i0].lerp(trunk_pts[i0 + 1], lt)
            c.x += 0.14 * math.sin(t * math.pi * 2.2)
            c.y += 0.10 * math.cos(t * math.pi * 1.8)
            r = 0.25 * ((1.0 - 0.74 * t) ** 0.8) * (1.0 + 0.48 * ((1.0 - t) ** 3.5))
            ring = []
            for k in range(16):
                a = 2.0 * math.pi * k / 16.0
                gnarl = 1.0 + 0.16 * math.sin(a * 4.0 + t * 8.0)
                ring.append(Vector((c.x + math.cos(a) * r * gnarl, c.y + math.sin(a) * r * gnarl, c.z)))
            t_rings.append(ring)
        self.loft_rings(t_rings, mat="ard_conifer_bark", bucket="smooth", cap_start=True, cap_end=True)

        # Exposed gnarled surface roots gripping the basalt stones
        for ri in range(6):
            ra = 2.0 * math.pi * ri / 6.0 + 0.2
            p_r0 = Vector((bx + math.cos(ra) * 0.18, by + math.sin(ra) * 0.18, bz + 0.32))
            p_r1 = Vector((bx + math.cos(ra) * 0.58, by + math.sin(ra) * 0.58, bz + 0.12))
            p_r2 = Vector((bx + math.cos(ra) * 0.96, by + math.sin(ra) * 0.96, bz - 0.05))
            self.sweep_polyline([p_r0, p_r1, p_r2], radius=0.055, ring_segs=10, mat="ard_conifer_bark", bucket="smooth")

        limbs = [
            (trunk_pts[1], Vector((bx - 1.32, by - 0.42, bz + height * 0.44)), 0.92),
            (trunk_pts[2], Vector((bx + 1.44, by - 0.32, bz + height * 0.62)), 1.02),
            (trunk_pts[2], Vector((bx + 0.35, by + 1.10, bz + height * 0.58)), 0.86),
            (trunk_pts[3], Vector((bx - 1.12, by + 0.42, bz + height * 0.82)), 0.90),
            (trunk_pts[3], Vector((bx + 0.82, by - 0.88, bz + height * 0.86)), 0.84),
            (trunk_pts[4], Vector((bx + 0.12, by - 0.10, bz + height * 1.02)), 1.08),
        ]
        bm_f = self._bm("foliage")
        for li, (p0, p1, pad_r) in enumerate(limbs):
            mid = p0.lerp(p1, 0.52) + Vector((0.0, 0.0, 0.24))
            self.sweep_polyline([p0, mid, p1], radius=0.068 - li * 0.005, ring_segs=12, mat="ard_conifer_bark", bucket="smooth")
            # Sub-twigs radiating into each cloud-pruned canopy pad
            for ti in range(4):
                ta = 2.0 * math.pi * ti / 4.0 + li * 0.8
                twig_end = p1 + Vector((math.cos(ta) * pad_r * 0.55, math.sin(ta) * pad_r * 0.55, 0.08))
                self.tube(tuple(p1), tuple(twig_end), 0.028, "ard_conifer_bark", segs=8, r1=0.012)
            # Dense layered cloud-pruned organic curved leaf canopy (120 curved 3D leaves per pad!)
            for ki in range(120):
                ang = rng.uniform(0.0, 2.0 * math.pi)
                rad = pad_r * (rng.random() ** 0.55)
                z_off = 0.26 * (1.0 - (rad / max(pad_r, 0.01)) ** 2) + rng.uniform(-0.10, 0.12)
                l_orig = p1 + Vector((math.cos(ang) * rad, math.sin(ang) * rad, z_off))
                l_dir = Vector((math.cos(ang + rng.uniform(-0.6, 0.6)), math.sin(ang + rng.uniform(-0.6, 0.6)), rng.uniform(0.05, 0.52))).normalized()
                l_side = Vector((-l_dir.y, l_dir.x, 0.0))
                if l_side.length > 1e-4:
                    l_side.normalize()
                else:
                    l_side = Vector((1.0, 0.0, 0.0))
                l_up = l_side.cross(l_dir).normalized()
                ll = rng.uniform(0.24, 0.42)
                lw = ll * rng.uniform(0.42, 0.58)
                mat_l = "ard_conifer_needles_tip" if (ki % 3 != 0) else "ard_conifer_needles_deep"
                rows = []
                for s in range(4):
                    t = s / 3.0
                    p = l_orig + l_dir * (ll * t) - Vector((0, 0, 0.06 * t * t))
                    w = math.sin(t * math.pi) * lw * 0.5
                    fold = w * 0.28
                    rows.append((
                        bm_f.verts.new(self.xform @ (p - l_side * w + l_up * fold)),
                        bm_f.verts.new(self.xform @ p),
                        bm_f.verts.new(self.xform @ (p + l_side * w + l_up * fold)),
                    ))
                faces = []
                for s in range(3):
                    l0, c0, r0 = rows[s]
                    l1, c1, r1 = rows[s + 1]
                    for q in ((l0, c0, c1, l1), (c0, r0, r1, c1)):
                        try:
                            faces.append(bm_f.faces.new(q))
                        except ValueError:
                            pass
                self._tag(faces, mat_l)

    def _build_bucket_obj(
        self,
        bucket: str,
        bm: bmesh.types.BMesh,
        theme_mats: dict[str, bpy.types.Material],
    ) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for slot_name in ARD_SLOTS:
            mesh.materials.append(theme_mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg, subd_lvl = ARD_BUCKETS[bucket]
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

        if bucket not in ("raw", "smooth", "subd1", "subd2", "hull_subd", "foliage"):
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
        if not self.atlas_quads and not self.uv_polys:
            return None
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.verify()
        for pts, mat, (u0, v0, u1, v1) in self.atlas_quads:
            vs = [bm.verts.new(Vector(p)) for p in pts]
            try:
                f = bm.faces.new(vs)
                f.material_index = ARD_SLOT_IDX[mat]
                for lp, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        for pts, mat, uvs in self.uv_polys:
            vs = [bm.verts.new(Vector(p)) for p in pts]
            try:
                f = bm.faces.new(vs)
                f.material_index = ARD_SLOT_IDX[mat]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_uvexact")
        bm.to_mesh(mesh)
        bm.free()
        for slot_name in ARD_SLOTS:
            mesh.materials.append(theme_mats[slot_name])
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def finish(self, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
        """Joins all bevel/SubD/foliage buckets & exact-UV quads/pads into one cached Mesh datablock.

        CRITICAL BLENDER 5.2.1 FIX:
          Saves `orig_mat_indices` via `foreach_get` BEFORE `mesh.materials.clear()`, resolves each
          surviving slot by `m.as_pointer()` back to canonical `ARD_SLOTS`, re-appends compacted
          materials, and THEN writes remapped indices via `foreach_set`!
        """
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
        self.atlas_quads.clear()
        self.uv_polys.clear()

        if not bucket_objs:
            empty_m = bpy.data.meshes.new(self.name)
            empty_m["mk_slot_keys"] = json.dumps([])
            return empty_m

        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()
        joined = bpy.context.view_layer.objects.active
        mesh = joined.data

        # Map material pointers back to canonical slot keys (100% immune to join() dedup!)
        mat_to_slot: dict[int, str] = {}
        for sk in ARD_SLOTS:
            m = theme_mats[sk]
            if m.as_pointer() not in mat_to_slot:
                mat_to_slot[m.as_pointer()] = sk

        orig_mats = list(mesh.materials)
        orig_mat_indices = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", orig_mat_indices)
        used_indices = sorted(set(orig_mat_indices))
        remap = {old_i: new_i for new_i, old_i in enumerate(used_indices)}
        slot_keys = [
            mat_to_slot.get(orig_mats[i].as_pointer(), ARD_SLOTS[i])
            if (i < len(orig_mats) and orig_mats[i] is not None)
            else ARD_SLOTS[min(i, len(ARD_SLOTS) - 1)]
            for i in used_indices
        ]

        # ALWAYS clear & repopulate materials FIRST, then restore remapped polygon indices!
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
# 3B. Wave 5A Tier-3 Architectural Dressing Helpers (100% Opaque — ZERO Glass!)
# ===========================================================================
def _ard_armored_viewport_bay(
    b: ArdenBuilder,
    center: tuple[float, float, float],
    width: float,
    height: float,
    *,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    n_bays: int = 4,
    add_louvers: bool = True,
    add_bolts: bool = True,
) -> None:
    """Recessed dark-anodized armored viewport bay with sill/head frames, mullions, warm cove & opaque louvers."""
    a = t3.Tier3Adapter(b, palette=ARD_TIER3_PALETTE)
    a.push_tr(center, rot)
    hw, hh = width * 0.5, height * 0.5
    # Deep recessed opaque dark-anodized armored viewport backing (ZERO translucent glass!)
    b.box((0.0, 0.06, 0.0), (width - 0.14, 0.10, height - 0.14), "ard_armored_viewport", bucket="raw")
    # Heavy perimeter sill, head lintel & recessed interior shadow reveal frame
    b.chamfer_box((0.0, -0.06, -hh + 0.07), (width + 0.08, 0.28, 0.16), cut=0.03, mat="ard_titanium_forged", bucket="mech")
    b.chamfer_box((0.0, -0.06, +hh - 0.07), (width + 0.08, 0.28, 0.16), cut=0.03, mat="ard_titanium_forged", bucket="mech")
    b.box((0.0, 0.01, +hh - 0.18), (width - 0.36, 0.06, 0.055), "ard_emissive_amber", bucket="raw")
    # Horizontal architectural transom bar & recessed dark reveal
    b.chamfer_box((0.0, -0.04, hh * 0.36), (width - 0.10, 0.20, 0.10), cut=0.02, mat="ard_titanium_roof", bucket="mech")
    # Internal vertical armored mullion dividers + upper opaque louver vents
    n_bays = max(2, int(n_bays))
    bay_w = width / n_bays
    for mi in range(1, n_bays):
        mx = -hw + mi * bay_w
        b.chamfer_box((mx, -0.03, 0.0), (0.11, 0.22, height - 0.12), cut=0.02, mat="ard_titanium_forged", bucket="mech")
    if add_louvers and height >= 2.0 and bay_w >= 1.2:
        louver_h = min(0.68, height * 0.22)
        for bi in range(n_bays):
            bx = -hw + (bi + 0.5) * bay_w
            t3.add_angled_louver_vent_grille(
                a,
                center=(bx, -0.02, hh - louver_h * 0.5 - 0.22),
                width=min(bay_w - 0.28, 1.85),
                height=louver_h,
                depth=0.10,
                blade_count=5,
                angle_deg=28.0,
            )
    if add_bolts:
        for sx in (-1.0, 1.0):
            t3.add_recessed_hex_bolt_plate(
                a,
                center=(sx * (hw - 0.22), -0.14, -hh + 0.08),
                width=0.26, height=0.18, thick=0.020,
                rot=(math.pi * 0.5, 0.0, 0.0),
            )
    a.pop_xform()


def _ard_opaque_parapet_segment(
    b: ArdenBuilder,
    p0: Vector,
    p1: Vector,
    z_base: float,
    height: float = 1.06,
    *,
    slat_mat: str = "ard_cedar_soffit",
) -> None:
    """Opaque titanium-and-cedar architectural safety balustrade replacing translucent glass railings."""
    a = t3.Tier3Adapter(b, palette=ARD_TIER3_PALETTE)
    seg_v = Vector((p1.x - p0.x, p1.y - p0.y, 0.0))
    seg_l = seg_v.length
    if seg_l < 0.25:
        return
    mid = Vector(((p0.x + p1.x) * 0.5, (p0.y + p1.y) * 0.5, z_base))
    yaw = math.atan2(seg_v.y, seg_v.x)
    # Lower armored kick-curb & coping drip rail
    b.box((mid.x, mid.y, z_base + 0.10), (seg_l, 0.16, 0.20), "ard_titanium_forged", bucket="mech", rot=(0, 0, yaw))
    b.box((mid.x, mid.y, z_base + height), (seg_l, 0.10, 0.075), "ard_titanium_roof", bucket="mech", rot=(0, 0, yaw))
    # Opaque horizontal architectural slats + tensioned chrome mid-bars (ZERO glass!)
    for z_frac, smat, sth in ((0.36, slat_mat, 0.11), (0.56, slat_mat, 0.11), (0.76, "ard_titanium_forged", 0.075)):
        b.box((mid.x, mid.y, z_base + height * z_frac), (seg_l - 0.14, 0.055, sth), smat, bucket="mech", rot=(0, 0, yaw))
    # Stanchion posts + machined base anchor plates
    n_st = max(2, int(seg_l / 2.2))
    for k in range(n_st + 1):
        sp = p0.lerp(p1, k / n_st)
        b.box((sp.x, sp.y, z_base + height * 0.52), (0.085, 0.13, height), "ard_titanium_forged", bucket="mech", rot=(0, 0, yaw))
    t3.add_architectural_coping_drip_trim(
        a,
        center=(mid.x, mid.y, z_base + height + 0.02),
        length=seg_l, width=0.16, height=0.055,
        joints=max(1, int(seg_l / 4.5)),
        rot=(0.0, 0.0, yaw),
        coping_mat="hull", trim_mat="gunmetal",
    )


def _ard_dress_airlock_door_surround(
    b: ArdenBuilder,
    center: tuple[float, float, float],
    door_w: float,
    door_h: float,
    *,
    yaw_z: float = 0.0,
) -> None:
    """Eye-level Tier-3 armored airlock entrance surround (faces -Y in local space; never blocks doorway!)."""
    a = t3.Tier3Adapter(b, palette=ARD_TIER3_PALETTE)
    a.push_tr(center, (0.0, 0.0, yaw_z))
    hw = door_w * 0.5
    # Overhead sliding door roller track & rubber pressure seal
    t3.add_sliding_door_track_and_seal(
        a, center=(0.0, -0.06, door_h + 0.12), length=door_w + 0.55,
        track_w=0.18, track_h=0.10, is_overhead=True,
    )
    # Recessed grated threshold trench cleanly flush at doorway floor
    t3.add_grated_trench_frame(
        a, center=(0.0, -0.32, 0.02), length=door_w - 0.10, width=0.46, depth=0.04, bar_pitch=0.075,
    )
    # Flanking security keypad terminal, toggle breaker panel & NEMA cable junction box at eye level
    t3.add_keypad_access_terminal(a, center=(hw + 0.28, -0.08, 1.38), width=0.22, height=0.34, depth=0.07)
    t3.add_industrial_toggle_breaker_panel(a, center=(-hw - 0.34, -0.08, 1.48), width=0.38, height=0.28, depth=0.055)
    t3.add_cable_gland_junction_box(a, center=(-hw - 0.34, -0.08, 0.92), width=0.30, height=0.24, depth=0.11)
    # Armored hinge knuckles + compression latch + twin Fresnel lintel warning strobes
    for hz in (0.65, door_h * 0.52, door_h - 0.55):
        t3.add_hinge_knuckle_pin(a, center=(-hw - 0.06, -0.08, hz), length=0.32, leaf_w=0.10)
    t3.add_compression_latch_handle(a, center=(hw - 0.18, -0.09, 1.18), width=0.16, height=0.24, depth=0.045)
    for sx in (-1.0, 1.0):
        t3.add_fresnel_strobe_beacon(
            a, center=(sx * (hw + 0.24), -0.06, door_h + 0.18),
            radius=0.085, height=0.20, emitter_mat="emi_amber",
        )
    a.pop_xform()


# ===========================================================================
# 4. Ten Purpose-Sculpted Nanite-Tier Arden Temperate Research Outpost Modules
# ===========================================================================

# ---------------------------------------------------------------------------
# MODULE 1: `ard_cantilever_research_pavilion_32m` (~52k tris)
# ---------------------------------------------------------------------------
def build_ard_cantilever_research_pavilion_32m(b: ArdenBuilder) -> None:
    # 1. Twin Massive Battered Mossy Concrete Cliff-Gorge Piers (Z = -12.0 .. +0.2m)
    for sx in (-8.2, +8.2):
        bot = [(-2.6, -4.2), (2.6, -4.2), (2.6, 5.4), (-2.6, 5.4)]
        top = [(-1.9, -3.0), (1.9, -3.0), (1.9, 4.6), (-1.9, 4.6)]
        b.tapered_prism(bot, top, -12.0, 0.2, mat="ard_concrete_pier", bucket="macro_conc", center=(sx, 2.2, 0.0))
        for zl in (-10.0, -8.0, -6.0, -4.0, -2.0, -0.4):
            t_lerp = (zl + 12.0) / 12.2
            w_p = 5.2 - 1.4 * t_lerp
            d_p = 9.6 - 2.0 * t_lerp
            b.box((sx, 2.2 + 0.2 * t_lerp, zl), (w_p + 0.08, d_p + 0.08, 0.11), "ard_titanium_dark", bucket="raw")
        # Angled forged-titanium diagonal cantilever haunch trusses + gussets + bolt plates!
        for dx in (-1.35, 0.0, +1.35):
            b.beam((sx + dx, -0.6, -5.8), (sx + dx, -7.8, -0.35), 0.48, 0.64, "ard_titanium_forged", bucket="macro_ti")
            b.beam((sx + dx, -0.4, -3.2), (sx + dx, -4.6, -0.35), 0.34, 0.42, "ard_titanium_forged", bucket="mech")
            b.chamfer_box((sx + dx, -0.6, -5.8), (0.82, 0.92, 1.12), cut=0.08, mat="ard_titanium_forged", bucket="heavy")
        # Cross-bracing under cantilever piers
        b.beam((sx - 1.35, -3.8, -3.2), (sx + 1.35, -3.8, -3.2), 0.24, 0.26, "ard_titanium_forged", bucket="mech")
        # Track M1: Dress tall battered concrete gorge pier +/-X flanks w/ vertical titanium conduit chases & louvers!
        sgn_p = -1.0 if sx < 0 else 1.0
        gdl.dress_blank_wall_quad(
            b,
            (sx + sgn_p * 2.55, -1.4, -11.4), (sx + sgn_p * 2.55, +6.8, -11.4),
            (sx + sgn_p * 1.92, +6.2, -0.6), (sx + sgn_p * 1.92, -0.4, -0.6),
            outward_hint=(sgn_p, 0.0, 0.0),
            pal=gdl.ARDEN_OUTPOST_PAL,
            add_buttresses=True, add_louvers=True, add_pipes=True,
            add_catwalk=False, add_ladder=(sx > 0), add_hatch=False, add_floods=True,
            bay_width_target=4.6,
        )

    # Rear Cliff-Anchor Concrete Retaining Core Wall w/ Fluted Pilasters & Expansion Seams
    b.chamfer_box((0.0, 6.4, 0.4), (27.6, 5.2, 16.8), cut=0.55, mat="ard_concrete_moss", bucket="macro_conc")
    b.add_panel_seam_grooves((0.0, 3.78, 0.0), 26.8, 0.12, [-5.0, -3.2, -1.4, 0.4, 2.2, 4.0, 5.8, 7.6], axis="Y")
    for fx in (-12.4, -8.2, -4.2, +4.2, +8.2, +12.4):
        b.chamfer_box((fx, 4.8, 4.4), (1.15, 4.2, 10.6), cut=0.18, mat="ard_concrete_moss", bucket="macro_conc")
    # Track M1: Dress blank rear (+Y=9.0m) & end (+/-X=13.8m) walls of the concrete retaining core!
    gdl.dress_blank_wall_quad(
        b,
        (-13.2, 9.02, -3.2), (+13.2, 9.02, -3.2),
        (+13.2, 9.02, +8.4), (-13.2, 9.02, +8.4),
        outward_hint=(0.0, 1.0, 0.0),
        pal=gdl.ARDEN_OUTPOST_PAL,
        add_buttresses=True, add_louvers=True, add_pipes=True,
        add_catwalk=False, add_ladder=False, add_hatch=True, add_floods=True,
        bay_width_target=8.5,
    )
    for sx_c in (-1.0, 1.0):
        gdl.dress_blank_wall_quad(
            b,
            (sx_c * 13.82, 4.2, -3.2), (sx_c * 13.82, 8.6, -3.2),
            (sx_c * 13.82, 8.6, +8.2), (sx_c * 13.82, 4.2, +8.2),
            outward_hint=(sx_c, 0.0, 0.0),
            pal=gdl.ARDEN_OUTPOST_PAL,
            add_buttresses=False, add_louvers=True, add_pipes=True,
            add_catwalk=False, add_ladder=False, add_hatch=False, add_floods=True,
            bay_width_target=5.0,
        )

    # 2. Lower Dramatic Cantilevered Concrete Terrace Slab (32m x 14.5m, jutting to Y = -8.2m!)
    lower_poly = [(-16.0, 5.5), (16.0, 5.5), (16.0, -4.2), (13.4, -8.2), (-13.4, -8.2), (-16.0, -4.2)]
    lower_bot = [(-14.8, 5.2), (14.8, 5.2), (14.8, -3.4), (12.0, -6.8), (-12.0, -6.8), (-14.8, -3.4)]
    b.tapered_prism(lower_bot, lower_poly, -1.05, -0.10, mat="ard_concrete_moss", bucket="macro_conc")
    b.tapered_prism(
        [(x * 0.97, y * 0.97) for x, y in lower_poly],
        [(x * 0.97, y * 0.97) for x, y in lower_poly],
        -0.10, 0.02, mat="ard_slate_floor", bucket="macro_conc",
    )
    b.tapered_prism(
        [(x * 1.005, y * 1.005) for x, y in lower_poly],
        [(x * 1.005, y * 1.005) for x, y in lower_poly],
        -0.55, -0.22, mat="ard_titanium_roof", bucket="macro_ti",
    )
    # Dense warm architectural cedar slatted soffit under the lower cantilever!
    for sx in range(-18, 19):
        b.box((sx * 0.72, -2.4, -1.08), (0.28, 8.6, 0.08), "ard_cedar_soffit", bucket="mech")
    b.box((0.0, -7.2, -1.08), (22.0, 0.22, 0.12), "ard_emissive_amber", bucket="raw")

    # Opaque Titanium & Cedar Architectural Parapet wrapping the Lower Cantilevered Overlook (ZERO glass!)
    rail_pts = [(-15.5, 4.0), (-15.5, -4.0), (-13.0, -7.8), (13.0, -7.8), (15.5, -4.0), (15.5, 4.0)]
    for i in range(len(rail_pts) - 1):
        p0, p1 = Vector((*rail_pts[i], 0.02)), Vector((*rail_pts[i + 1], 0.02))
        _ard_opaque_parapet_segment(b, p0, p1, z_base=0.02, height=1.12, slat_mat="ard_cedar_soffit")

    # 3. Level 1 Main Armored-Viewport Research Hall (Z = 0.0 .. 4.3m — ZERO translucent glass!)
    b.box((0.0, 1.8, 2.15), (21.6, 5.2, 4.05), "ard_window_amber", bucket="raw")
    for ix in (-9.2, -5.5, -1.8, +1.8, +5.5, +9.2):
        b.cylinder((ix, -1.6, 2.15), 0.26, 4.1, "ard_ceramic_warm", segs=24, bucket="smooth")
    b.box((0.0, -0.2, 3.88), (22.8, 6.2, 0.24), "ard_cedar_soffit", bucket="plate")

    _ard_armored_viewport_bay(
        b, (0.0, -3.22, 2.18), 23.4, 4.22,
        rot=(math.radians(-8.0), 0.0, 0.0), n_bays=6, add_louvers=True, add_bolts=True,
    )
    for mx in (-11.7, -9.75, -7.8, -5.85, -3.9, -1.95, 0.0, 1.95, 3.9, 5.85, 7.8, 9.75, 11.7):
        b.beam((mx, -2.95, 0.0), (mx, -3.55, 4.30), 0.16, 0.34, "ard_titanium_forged", bucket="mech")
    b.box((0.0, -3.30, 2.18), (23.6, 0.24, 0.14), "ard_titanium_forged", bucket="mech")
    for sx in (-1.0, 1.0):
        _ard_armored_viewport_bay(
            b, (sx * 11.7, 0.2, 2.18), 6.8, 4.22,
            rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            n_bays=3, add_louvers=True, add_bolts=True,
        )
        for my in (-2.0, -0.6, 0.8, 2.2, 3.6):
            b.box((sx * 11.7, my, 2.18), (0.28, 0.18, 4.25), "ard_titanium_forged", bucket="mech")

    # 4. Level 2 Staggered Upper Cantilevered Mezzanine & Observatory Deck (Z = 4.3 .. 9.0m)
    upper_poly = [(-14.6, 6.0), (14.6, 6.0), (14.6, -2.8), (11.2, -6.4), (-11.2, -6.4), (-14.6, -2.8)]
    b.tapered_prism(
        [(x * 0.96, y * 0.96) for x, y in upper_poly],
        upper_poly, 4.25, 5.05, mat="ard_concrete_moss", bucket="macro_conc",
    )
    b.tapered_prism(
        [(x * 1.004, y * 1.004) for x, y in upper_poly],
        [(x * 1.004, y * 1.004) for x, y in upper_poly],
        4.60, 4.92, mat="ard_titanium_roof", bucket="macro_ti",
    )
    for sx in range(-15, 16):
        b.box((sx * 0.72, -4.4, 4.22), (0.28, 3.6, 0.08), "ard_cedar_soffit", bucket="mech")
    b.box((0.0, -5.6, 4.22), (19.6, 0.18, 0.10), "ard_emissive_amber", bucket="raw")

    # Upper Terrace Opaque Titanium & Cedar Parapet along cantilevered rim (ZERO glass!)
    _ard_opaque_parapet_segment(b, Vector((-10.8, -6.22, 5.05)), Vector((+10.8, -6.22, 5.05)), z_base=5.05, height=0.98)

    b.box((0.0, 1.8, 7.0), (18.4, 4.8, 3.7), "ard_window_amber", bucket="raw")
    _ard_armored_viewport_bay(
        b, (0.0, -2.62, 7.0), 19.6, 3.82,
        rot=(math.radians(-10.0), 0.0, 0.0), n_bays=5, add_louvers=True, add_bolts=True,
    )
    for mx in (-9.8, -7.84, -5.88, -3.92, -1.96, 0.0, 1.96, 3.92, 5.88, 7.84, 9.8):
        b.beam((mx, -2.30, 5.05), (mx, -2.98, 8.95), 0.16, 0.34, "ard_titanium_forged", bucket="mech")
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 11.4, 1.6, 7.0), (3.4, 7.8, 4.0), cut=0.38, mat="ard_concrete_moss", bucket="macro_conc")
        b.box((sx * 11.4, -2.32, 7.0), (2.4, 0.12, 2.4), "ard_titanium_dark", bucket="plate")
        for lz in (5.9, 6.26, 6.62, 6.98, 7.34, 7.70, 8.06):
            b.box((sx * 11.4, -2.38, lz), (2.2, 0.18, 0.08), "ard_titanium_forged", bucket="mech", rot=(math.radians(24), 0, 0))

    # 5. ICONIC SWEEPING CURVED BRUSHED-TITANIUM AERODYNAMIC WING-ROOF HOOD (SubD Level-2!)
    wing_rings: list[list[Vector]] = []
    n_x = 24
    for xi in range(n_x + 1):
        u = (xi / n_x) * 2.0 - 1.0
        x = u * 17.4
        camber_z = 9.0 + 0.98 * (1.0 - u * u) + 1.18 * (abs(u) ** 2.6)
        chord_f = 1.0 - 0.30 * (u * u)
        y_front = -7.8 * chord_f - 0.6
        y_back = 7.4 * chord_f + 1.2
        thick = 0.92 * (1.0 - 0.45 * (u * u)) + 0.28
        ring = [
            Vector((x, y_front, camber_z + 0.12)),
            Vector((x, y_front + 2.2 * chord_f, camber_z + thick * 0.92)),
            Vector((x, 0.0, camber_z + thick * 1.40)),
            Vector((x, y_back - 2.4 * chord_f, camber_z + thick * 0.96)),
            Vector((x, y_back, camber_z + 0.18)),
            Vector((x, y_back - 2.0 * chord_f, camber_z - 0.18)),
            Vector((x, -0.5, camber_z - 0.28)),
            Vector((x, y_front + 2.4 * chord_f, camber_z - 0.14)),
        ]
        wing_rings.append(ring)
    b.loft_rings(wing_rings, mat="ard_titanium_roof", bucket="hull_subd", cap_start=True, cap_end=True)

    for rx in (-14.0, -10.5, -7.0, -3.5, 0.0, 3.5, 7.0, 10.5, 14.0):
        u = rx / 17.4
        cz = 8.95 + 0.98 * (1.0 - u * u) + 1.18 * (abs(u) ** 2.6)
        cf = 1.0 - 0.30 * (u * u)
        b.box((rx, -0.4, cz - 0.30), (0.34, 13.8 * cf, 0.24), "ard_titanium_forged", bucket="macro_ti")
    for sx in range(-18, 19):
        u = (sx * 0.78) / 17.4
        cz = 8.92 + 0.98 * (1.0 - u * u) + 1.18 * (abs(u) ** 2.6)
        cf = 1.0 - 0.30 * (u * u)
        b.box((sx * 0.78, -2.6 * cf, cz - 0.24), (0.28, 7.4 * cf, 0.08), "ard_cedar_soffit", bucket="mech")

    for sx in (-5.2, +5.2):
        b.chamfer_box((sx, 3.2, 11.45), (3.2, 5.2, 1.35), cut=0.28, mat="ard_titanium_forged", bucket="macro_ti")
        b.box((sx, 0.56, 11.45), (2.4, 0.16, 0.85), "ard_titanium_dark", bucket="plate")
        for lz in (11.1, 11.35, 11.6, 11.85):
            b.box((sx, 0.48, lz), (2.2, 0.14, 0.07), "ard_titanium_roof", bucket="mech")
        b.cylinder((sx, 4.8, 12.45), 0.22, 1.2, "ard_titanium_roof", segs=20, bucket="smooth")
    # Concrete formwork tie-rod anchor bolts & recessed vertical architectural shadow-joint pilasters
    for bx in (-11.0, -7.5, -4.0, 0.0, 4.0, 7.5, 11.0):
        for bz in (-4.2, -2.4, -0.6, 1.2, 3.0, 5.2, 7.0):
            b.cylinder((bx, 3.76, bz), 0.09, 0.14, "ard_titanium_forged", segs=12, bucket="mech", rot=(math.pi * 0.5, 0, 0))
    # Roofline brushed-titanium solar-thermal acoustic baffle array between dorsal cowls!
    for bi in range(14):
        bx = -3.2 + bi * 0.50
        b.chamfer_box((bx, 3.4, 11.35), (0.14, 4.4, 0.58), cut=0.03, mat="ard_titanium_forged", bucket="mech", rot=(0, math.radians(18), 0))
    b.chamfer_box((0.0, -7.85, -0.32), (4.6, 0.32, 0.96), cut=0.06, mat="ard_titanium_forged", bucket="mech")
    b.atlas_quad((0.0, -8.03, -0.32), 4.1, 0.72, atlas="signage", region="sector_07_transit", facing="-Y")

    # Wave 5A Tier-3 Eye-Level Terrace, Parapet & Dorsal Mechanical Upgrades
    a = t3.Tier3Adapter(b, palette=ARD_TIER3_PALETTE)
    for tx in (-8.2, 0.0, +8.2):
        t3.add_grated_trench_frame(a, center=(tx, -5.2, 0.02), length=4.2, width=0.52, depth=0.05, bar_pitch=0.08)
    for sx in (-1.0, 1.0):
        # Terrace entry access terminal, junction box & Fresnel corner beacons
        t3.add_keypad_access_terminal(a, center=(sx * 12.1, -3.15, 1.42), width=0.22, height=0.34, depth=0.07)
        t3.add_cable_gland_junction_box(a, center=(sx * 12.6, -3.15, 0.88), width=0.32, height=0.24, depth=0.11)
        t3.add_fresnel_strobe_beacon(a, center=(sx * 12.8, -7.65, 1.18), radius=0.10, height=0.24, emitter_mat="emi_amber")
        # Cantilever haunch gussets & bolted splice plates at terrace corners
        t3.add_gusset_bracket_rib(a, center=(sx * 8.2, -3.5, -1.15), length=0.85, height=0.72, thick=0.08, rot=(0.0, 0.0, math.pi * 0.5))
        t3.add_recessed_hex_bolt_plate(a, center=(sx * 11.4, -2.36, 5.45), width=0.46, height=0.32, thick=0.025, rot=(math.pi * 0.5, 0.0, 0.0))
        # Dorsal roof cowl heatsink fins & flanged exhaust manifold elbows
        t3.add_cooling_fin_heatsink_block(a, center=(sx * 5.2, 3.2, 12.18), width=1.6, depth=0.45, height=0.32, fin_count=12)
        t3.add_flanged_pipe_elbow_manifold(a, center=(sx * 6.9, 3.8, 11.45), pipe_r=0.14, bend_r=0.36, rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi))
        t3.add_rivet_seam_strip(a, p0=(sx * 12.4, 3.74, 0.5), p1=(sx * 12.4, 3.74, 8.2), width=0.10, pitch=0.38, up=(0.0, -1.0, 0.0))


# ---------------------------------------------------------------------------
# MODULE 2: `ard_botanical_conservatory_dome_18m` (~66k tris)
# ---------------------------------------------------------------------------
def build_ard_botanical_conservatory_dome_18m(b: ArdenBuilder) -> None:
    R = 8.8
    bot_r = _superellipse_ring(R + 1.45, R + 1.45, -6.0, segs=36, power=2.0)
    top_r = _superellipse_ring(R + 0.45, R + 0.45, 1.55, segs=36, power=2.0)
    b.loft_rings([bot_r, top_r], mat="ard_concrete_moss", bucket="macro_conc", cap_start=True, cap_end=True)
    for zl in (-4.2, -2.4, -0.6, 0.85):
        t = (zl + 6.0) / 7.55
        rr = (R + 1.45) * (1.0 - t) + (R + 0.45) * t + 0.04
        b.ring((0.0, 0.0, zl), rr, rr - 0.14, 0.11, "ard_titanium_dark", segs=36, bucket="raw")
    b.ring((0.0, 0.0, 1.68), R + 0.54, R - 0.25, 0.46, "ard_titanium_roof", segs=40, bucket="macro_ti")

    n_ribs = 16
    n_v = 12
    # Wave 6B Zero-Glass Open-Ribbed Frontier Geodesic Canopy (replaces translucent ard_glass_clear shell!)
    # Solid lower armored storm-spandrel band + sweeping titanium meridian ribs & purlin rings keep the
    # xenobotanical fern terraces & specimen tree 100% visible with ZERO translucent glass on Nanite!
    spandrel_rings: list[list[Vector]] = []
    for vi in range(3):
        phi = (vi / n_v) * (math.pi * 0.46)
        r_ring = R * math.cos(phi)
        z_base = 1.68 + 9.2 * math.sin(phi)
        ring = []
        for si in range(32):
            th = 2.0 * math.pi * si / 32.0
            asym = 1.0 + 0.11 * math.sin(th) * math.sin(phi * 1.4)
            ring.append(Vector((math.cos(th) * r_ring, math.sin(th) * r_ring, z_base * asym)))
        spandrel_rings.append(ring)
    b.loft_rings(spandrel_rings, mat="ard_armored_viewport", bucket="raw", cap_start=False, cap_end=False)

    for ri in range(n_ribs):
        th = 2.0 * math.pi * ri / n_ribs
        pts = []
        for vi in range(n_v + 1):
            phi = (vi / n_v) * (math.pi * 0.46)
            r_ring = (R + 0.14) * math.cos(phi)
            z_base = 1.68 + 9.2 * math.sin(phi)
            asym = 1.0 + 0.11 * math.sin(th) * math.sin(phi * 1.4)
            pts.append(Vector((math.cos(th) * r_ring, math.sin(th) * r_ring, z_base * asym)))
        b.sweep_rect_profile(pts, width=0.26, height=0.38, mat="ard_titanium_roof", bucket="macro_ti", taper_ends=0.66)
        ax, ay = math.cos(th) * (R + 0.56), math.sin(th) * (R + 0.56)
        b.chamfer_box((ax, ay, 1.35), (0.56, 0.92, 1.25), cut=0.08, mat="ard_titanium_forged", bucket="mech", rot=(0, 0, th + math.pi * 0.5))

    for phi_f in (0.14, 0.28, 0.42):
        phi = phi_f * math.pi
        rr = (R + 0.10) * math.cos(phi)
        zz = 1.68 + 9.2 * math.sin(phi)
        ring_pts = [Vector((math.cos(2 * math.pi * k / 40) * rr, math.sin(2 * math.pi * k / 40) * rr, zz * (1.0 + 0.11 * math.sin(2 * math.pi * k / 40) * math.sin(phi * 1.4)))) for k in range(41)]
        b.sweep_rect_profile(ring_pts, width=0.18, height=0.22, mat="ard_titanium_forged", bucket="mech", cap_ends=False)

    b.ring((0.0, 0.0, 10.85), 2.38, 1.45, 0.68, "ard_titanium_roof", segs=32, bucket="macro_ti")
    b.cylinder((0.0, 0.0, 11.48), 1.98, 0.44, "ard_titanium_forged", segs=32, bucket="macro_ti", r_top=1.25)
    b.ring((0.0, 0.0, 10.62), 2.18, 1.94, 0.18, "ard_emissive_bio_teal", segs=32, bucket="raw")

    # Recessed Armored Frontier Airlock Vestibule on -Y Front (ZERO translucent glass!)
    b.chamfer_box((0.0, -R - 1.1, 3.2), (4.6, 3.2, 3.8), cut=0.28, mat="ard_concrete_moss", bucket="macro_conc")
    b.chamfer_box((0.0, -R - 1.6, 5.25), (5.4, 4.4, 0.48), cut=0.14, mat="ard_titanium_roof", bucket="macro_ti")
    _ard_armored_viewport_bay(b, (0.0, -R - 2.65, 2.95), 2.8, 2.9, n_bays=2, add_louvers=True, add_bolts=True)
    b.box((0.0, -R - 2.68, 4.58), (3.4, 0.18, 0.56), "ard_titanium_forged", bucket="mech")
    b.atlas_quad((0.0, -R - 2.79, 4.58), 2.9, 0.44, atlas="signage", region="hydro_dome_a", facing="-Y")
    b.box((0.0, -R - 2.2, 4.95), (4.2, 0.14, 0.10), "ard_emissive_amber", bucket="raw")

    # Illuminated Terraced Interior Xenobotanical Flora Beds & Central Specimen Tree
    b.cylinder((0.0, 0.0, 1.58), R - 0.2, 0.24, "ard_slate_floor", segs=32, bucket="macro_conc")
    for ti, (rad, z_top) in enumerate(((6.2, 2.05), (4.2, 2.75), (2.2, 3.55))):
        b.ring((0.0, 0.0, z_top - 0.35), rad, rad - 1.35, 0.72, "ard_ceramic_warm", segs=32, bucket="macro_conc")
        b.ring((0.0, 0.0, z_top - 0.04), rad - 0.12, rad - 1.24, 0.16, "mkf_soil_mulch", segs=32, bucket="smooth")
        b.ring((0.0, 0.0, z_top + 0.06), rad + 0.05, rad - 0.07, 0.12, "ard_emissive_bio_teal", segs=32, bucket="raw")
        n_cl = 14 - ti * 3
        for ci in range(n_cl):
            ang = 2.0 * math.pi * ci / n_cl + ti * 0.5
            r_mid = rad - 0.68
            b.sculpted_fern_tuft((math.cos(ang) * r_mid, math.sin(ang) * r_mid, z_top + 0.06), radius=1.0 + 0.15 * ti, fronds=11, seed=101 + ti * 23 + ci)

    b.sculpted_conifer_tree((0.0, 0.0, 3.55), height=5.8, crown_radius=1.95, trunk_r=0.22, whorls=14, seed=77, dense=True)
    # Suspended Ring Grow-Light & Mist Nozzle Halo + 16 Machined Hydro-Mist Nozzles!
    b.ring((0.0, 0.0, 6.85), 4.6, 4.25, 0.24, "ard_titanium_forged", segs=40, bucket="mech")
    b.ring((0.0, 0.0, 6.72), 4.52, 4.32, 0.12, "ard_emissive_bio_teal", segs=40, bucket="raw")
    for k in range(16):
        ang = 2.0 * math.pi * k / 16.0
        b.cylinder((math.cos(ang) * 4.42, math.sin(ang) * 4.42, 6.52), 0.09, 0.28, "ard_titanium_roof", segs=16, bucket="smooth")
        if k % 2 == 0:
            b.tube((math.cos(ang) * 4.4, math.sin(ang) * 4.4, 6.95), (math.cos(ang) * 3.1, math.sin(ang) * 3.1, 9.8), 0.05, "ard_titanium_forged", segs=12)
    # Exterior 4-pod environmental climate heat-exchanger fin banks flanking the dome plinth
    for ang_d in (55.0, 125.0, 235.0, 305.0):
        ar = math.radians(ang_d)
        cx, cy = math.cos(ar) * (R + 1.15), math.sin(ar) * (R + 1.15)
        b.push_xform(Matrix.Translation(Vector((cx, cy, 0.65))) @ Matrix.Rotation(ar, 4, "Z"))
        b.chamfer_box((0.0, 0.0, 0.0), (1.15, 2.2, 1.85), cut=0.10, mat="ard_titanium_forged", bucket="mech")
        for fi in range(7):
            b.box((0.52, -0.78 + fi * 0.26, 0.0), (0.24, 0.06, 1.45), "ard_titanium_roof", bucket="mech")
        b.pop_xform()

    # Wave 6B Tier-3 Rugged Frontier Conservatory: Airlock Hardware, Coolant Loops, Rib Flanges & Climate Pods
    a = t3.Tier3Adapter(b, palette=ARD_TIER3_PALETTE)
    _ard_dress_airlock_door_surround(b, (0.0, -R - 2.66, 1.50), door_w=2.8, door_h=2.9)
    t3.add_recessed_mfd_bezel_screen(a, center=(-2.35, -R - 1.1, 2.85), width=0.95, height=0.62, tile="hydroponic", rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -R - 3.65, 5.48), length=5.2, width=0.28, height=0.08, joints=2)
    for sx in (-1.0, 1.0):
        t3.add_gusset_bracket_rib(a, center=(sx * 2.25, -R - 2.5, 4.92), length=0.62, height=0.52, thick=0.06, rot=(0.0, 0.0, math.pi * 0.5))
        t3.add_fresnel_strobe_beacon(a, center=(sx * 2.45, -R - 3.45, 5.58), radius=0.10, height=0.22, emitter_mat="emi_green")
    # Geodesic rib anchor flanges & insulated coolant/nutrient climate-pod manifolds around dome plinth
    for ri in range(0, n_ribs, 2):
        th = 2.0 * math.pi * ri / n_ribs
        ax, ay = math.cos(th) * (R + 0.28), math.sin(th) * (R + 0.28)
        t3.add_machined_anchor_flange(a, center=(ax, ay, 1.92), outer_r=0.42, inner_r=0.22, height=0.09, bolt_count=6)
    for ang_d in (55.0, 125.0, 235.0, 305.0):
        ar = math.radians(ang_d)
        cx, cy = math.cos(ar) * (R + 0.85), math.sin(ar) * (R + 0.85)
        t3.add_cooling_fin_heatsink_block(a, center=(cx, cy, 0.65), width=1.45, depth=0.20, height=0.92, fin_count=12, rot=(0.0, 0.0, ar + math.pi * 0.5))
        t3.add_flanged_pipe_elbow_manifold(a, center=(math.cos(ar) * (R + 0.55), math.sin(ar) * (R + 0.55), 1.85), pipe_r=0.14, bend_r=0.30, rot=(0.0, 0.0, ar))
        t3.add_rotary_handwheel_valve(a, center=(math.cos(ar + 0.14) * (R + 0.72), math.sin(ar + 0.14) * (R + 0.72), 1.45), radius=0.18, rot=(math.pi * 0.5, 0.0, ar + math.pi * 0.5))
        t3.add_braided_hose_loom(
            a,
            p0=(math.cos(ar - 0.10) * (R + 0.65), math.sin(ar - 0.10) * (R + 0.65), 1.65),
            p1=(math.cos(ar - 0.05) * (R + 0.92), math.sin(ar - 0.05) * (R + 0.92), 1.35),
            p2=(math.cos(ar + 0.05) * (R + 0.92), math.sin(ar + 0.05) * (R + 0.92), 1.05),
            p3=(math.cos(ar + 0.10) * (R + 0.65), math.sin(ar + 0.10) * (R + 0.65), 0.85),
            radius=0.036, strands=2, n_clamps=2,
        )
    # Upper crown exhaust vent louver & weather telemetry beacon
    t3.add_angled_louver_vent_grille(a, center=(0.0, +R + 0.42, 0.65), width=2.4, height=0.82, depth=0.14, blade_count=5, rot=(0.0, 0.0, math.pi))
    t3.add_fresnel_strobe_beacon(a, center=(0.0, 0.0, 11.72), radius=0.12, height=0.26, emitter_mat="emi_green")


# ---------------------------------------------------------------------------
# MODULE 3: `ard_cliff_starport_apron_28m` (~30k tris)
# ---------------------------------------------------------------------------
def build_ard_cliff_starport_apron_28m(b: ArdenBuilder) -> None:
    R = 13.6
    abut_bot = [(-11.5, 4.0), (11.5, 4.0), (13.2, 16.5), (-13.2, 16.5)]
    abut_top = [(-10.0, 5.2), (10.0, 5.2), (11.8, 15.8), (-11.8, 15.8)]
    b.tapered_prism(abut_bot, abut_top, -14.0, -0.35, mat="ard_concrete_pier", bucket="macro_conc")
    for zl in (-12.0, -9.6, -7.2, -4.8, -2.4):
        b.box((0.0, 4.6, zl), (21.8, 0.18, 0.14), "ard_titanium_dark", bucket="raw")
    # Track M1: Dress the massive 23m x 14m blank cliff concrete abutment wall (-Y front & +/-X flanks)
    # with titanium counterfort pilasters, recessed intake louvers, vertical fueling/power conduits, catwalk & floods!
    for x0_a, x1_a in ((-6.5, -3.1), (-1.7, +1.7), (+3.1, +6.5)):
        gdl.dress_blank_wall_quad(
            b,
            (x0_a, 4.0, -13.4), (x1_a, 4.0, -13.4),
            (x1_a * 0.90, 5.2, -1.0), (x0_a * 0.90, 5.2, -1.0),
            outward_hint=(0.0, -1.0, 0.0),
            pal=gdl.ARDEN_OUTPOST_PAL,
            add_buttresses=False, add_louvers=True, add_pipes=True,
            add_catwalk=False, add_ladder=False, add_hatch=False, add_floods=True,
            bay_width_target=4.0,
        )
    for sx_a in (-1.0, 1.0):
        gdl.dress_blank_wall_quad(
            b,
            (sx_a * 11.5, 4.2, -13.4), (sx_a * 13.1, 16.0, -13.4),
            (sx_a * 11.7, 15.4, -0.8), (sx_a * 10.0, 5.4, -0.8),
            outward_hint=(sx_a, 0.0, 0.0),
            pal=gdl.ARDEN_OUTPOST_PAL,
            add_buttresses=True, add_louvers=True, add_pipes=True,
            add_catwalk=True, add_ladder=(sx_a > 0), add_hatch=False, add_floods=True,
            bay_width_target=6.0,
        )

    oct_top = [(math.cos(math.radians(22.5 + i * 45)) * (R + 0.65), math.sin(math.radians(22.5 + i * 45)) * (R + 0.65)) for i in range(8)]
    oct_bot = [(math.cos(math.radians(22.5 + i * 45)) * (R - 1.65), math.sin(math.radians(22.5 + i * 45)) * (R - 1.65)) for i in range(8)]
    b.tapered_prism(oct_bot, oct_top, -2.25, -0.06, mat="ard_concrete_moss", bucket="macro_conc")
    b.ring((0.0, 0.0, -0.32), R + 0.88, R - 0.18, 0.68, "ard_titanium_roof", segs=8, bucket="macro_ti", rot=(0, 0, math.radians(22.5)))
    b.ring((0.0, 0.0, -2.35), R - 1.4, R - 2.3, 0.48, "ard_titanium_forged", segs=8, bucket="macro_ti", rot=(0, 0, math.radians(22.5)))

    for hx in (-7.2, -2.4, +2.4, +7.2):
        b.beam((hx, 5.2, -11.4), (hx, -8.2, -2.2), 0.72, 0.86, "ard_titanium_forged", bucket="macro_ti")
        b.beam((hx, 4.8, -6.4), (hx, -2.2, -2.2), 0.44, 0.52, "ard_titanium_forged", bucket="mech")
        b.beam((hx, -3.2, -5.6), (hx, -3.2, -2.2), 0.36, 0.42, "ard_titanium_forged", bucket="mech")
        b.beam((hx, 1.4, -8.8), (hx, 1.4, -2.2), 0.38, 0.44, "ard_titanium_forged", bucket="mech")
        b.chamfer_box((hx, 5.2, -11.4), (1.25, 1.45, 1.65), cut=0.16, mat="ard_titanium_forged", bucket="heavy")
        b.chamfer_box((hx, -8.2, -2.35), (1.10, 1.20, 0.85), cut=0.12, mat="ard_titanium_roof", bucket="heavy")
    for (ty, tz) in ((-3.2, -5.6), (1.4, -8.8)):
        b.beam((-7.2, ty, tz), (+7.2, ty, tz), 0.34, 0.38, "ard_titanium_forged", bucket="mech")

    # EXACT `PAD 01` Sci-Fi Octagonal Landing Deck (make_scifi_pad_material() — ZERO helicopter 'H'!)
    b.pad_octagon_deck((0.0, 0.0, 0.014), R - 0.15, mat="ard_pad_surface", uv_span=(R - 0.15) * 2.02)
    b.ring((0.0, 0.0, -0.008), R + 0.10, R - 0.52, 0.05, "mk_grate", segs=8, bucket="raw", rot=(0, 0, math.radians(22.5)))

    # 8 Sculpted Perimeter Floodlight & Guidance Beacon Pods + Guard Bollards
    for i in range(8):
        a = math.radians(22.5 + i * 45.0)
        px, py = math.cos(a) * (R + 0.32), math.sin(a) * (R + 0.32)
        b.chamfer_box((px, py, 0.46), (1.22, 0.88, 0.94), cut=0.10, mat="ard_titanium_forged", bucket="mech", rot=(0, 0, a))
        b.chamfer_box((px, py, 0.96), (0.92, 0.62, 0.18), cut=0.05, mat="ard_titanium_roof", bucket="mech", rot=(0, 0, a))
        b.box((px - math.cos(a) * 0.38, py - math.sin(a) * 0.38, 0.72), (0.14, 0.68, 0.18), "ard_emissive_hydro_cyan", bucket="raw", rot=(0, 0, a))
        b.cylinder((px, py, 1.12), 0.13, 0.18, "ard_emissive_amber", segs=16, bucket="raw")

    # 3 Sculpted Low-Profile Angled Jet-Blast Deflector Shields on +Y Cliff Side
    for bx in (-5.6, 0.0, +5.6):
        b.push_xform(Matrix.Translation(Vector((bx, 11.4, 0.95))) @ Matrix.Rotation(math.radians(28.0), 4, "X"))
        b.chamfer_box((0.0, 0.0, 0.0), (4.4, 0.28, 1.95), cut=0.06, mat="ard_titanium_forged", bucket="plate")
        for rx in (-1.6, -0.8, 0.0, 0.8, 1.6):
            b.box((rx, -0.16, 0.0), (0.11, 0.12, 1.68), "ard_titanium_roof", bucket="mech")
        b.pop_xform()
        for dx in (-1.4, +1.4):
            b.beam((bx + dx, 12.2, 0.0), (bx + dx, 11.8, 1.45), 0.18, 0.22, "ard_titanium_forged", bucket="mech")

    # Articulated Cliffside Fueling & Power Umbilical Boom + Swept Hoses
    b.chamfer_box((10.4, 8.6, 1.35), (2.2, 2.2, 2.7), cut=0.18, mat="ard_concrete_moss", bucket="macro_conc")
    b.cylinder((10.4, 8.6, 3.2), 0.44, 1.4, "ard_titanium_roof", segs=24, bucket="smooth")
    b.beam((10.4, 8.6, 3.7), (7.6, 5.8, 5.2), 0.34, 0.40, "ard_titanium_roof", bucket="macro_ti")
    b.beam((7.6, 5.8, 5.2), (6.4, 4.4, 3.2), 0.24, 0.28, "ard_accent_copper", bucket="mech")
    for h_off in (-0.18, 0.18):
        hose_pts = [
            Vector((10.1 + h_off, 8.4, 3.4)), Vector((8.6 + h_off, 6.8, 4.5)),
            Vector((7.0 + h_off, 5.2, 3.7)), Vector((6.5 + h_off, 4.5, 2.2)),
        ]
        b.sweep_polyline(hose_pts, radius=0.085, ring_segs=14, mat="ard_titanium_dark", bucket="smooth")
    # Perimeter bolted pad tie-down lugs, deck drainage grates & recessed perimeter conduit collars
    for i in range(16):
        a = math.radians(i * 22.5)
        tx, ty = math.cos(a) * (R - 0.85), math.sin(a) * (R - 0.85)
        b.ring((tx, ty, 0.05), 0.28, 0.14, 0.10, "ard_titanium_forged", segs=18, bucket="mech")
        b.cylinder((tx, ty, 0.06), 0.10, 0.08, "ard_accent_copper", segs=12, bucket="smooth")
    for i in range(8):
        a = math.radians(i * 45.0)
        ex, ey = math.cos(a) * (R + 0.50), math.sin(a) * (R + 0.50)
        b.box((ex, ey, -0.42), (0.16, 4.6, 0.18), "ard_emissive_hydro_cyan", bucket="raw", rot=(0, 0, a))
        # Under-rim structural bracket ribs every 45 deg
        for off in (-1.8, 0.0, +1.8):
            ca, sa = math.cos(a), math.sin(a)
            bx = ex - sa * off - ca * 0.4
            by = ey + ca * off - sa * off * 0.0
            b.chamfer_box((bx, by, -1.25), (0.95, 0.24, 1.45), cut=0.05, mat="ard_titanium_forged", bucket="mech", rot=(0, 0, a))

    # Wave 5A Tier-3 Landing Pad Hardware: Fresnel Strobe Beacons, Hydraulic Blast Deflector Actuators,
    # Fueling Manifold Pedestal Controls & Flush Deck Tie-Down D-Rings (keeps ship touchdown zone R<11.5 clear!)
    a = t3.Tier3Adapter(b, palette=ARD_TIER3_PALETTE)
    for i in range(8):
        ang = math.radians(22.5 + i * 45.0)
        ca, sa = math.cos(ang), math.sin(ang)
        t3.add_fresnel_strobe_beacon(
            a, center=(ca * (R + 0.32), sa * (R + 0.32), 1.06),
            radius=0.11, height=0.24, emitter_mat="emi_amber" if i % 2 == 0 else "emi_cyan",
        )
        t3.add_tie_down_d_ring_recess(
            a, center=(ca * (R - 1.35), sa * (R - 1.35), 0.02),
            size=0.34, depth=0.045, ring_r=0.095, rot=(0.0, 0.0, ang),
        )
    for bx in (-5.6, 0.0, +5.6):
        for dx in (-1.4, +1.4):
            t3.add_telescoping_hydraulic_piston(
                a, p0=(bx + dx, 12.15, 0.04), p1=(bx + dx, 11.75, 1.48),
                barrel_r=0.09, extend_frac=0.42, stages=2,
            )
            t3.add_gusset_bracket_rib(a, center=(bx + dx, 12.25, 0.02), length=0.42, height=0.38, thick=0.04, rot=(0.0, 0.0, math.pi * 0.5))
        t3.add_rivet_seam_strip(a, p0=(bx - 2.0, 11.15, 0.55), p1=(bx + 2.0, 11.15, 0.55), width=0.08, pitch=0.22, up=(0.0, -1.0, 0.0))
    # Fueling boom pedestal Tier-3 manifold, valves, breaker panel & braided umbilical loom
    t3.add_machined_anchor_flange(a, center=(10.4, 8.6, 2.70), outer_r=0.72, inner_r=0.44, height=0.14, bolt_count=12)
    t3.add_flanged_pipe_elbow_manifold(a, center=(9.25, 8.6, 1.85), pipe_r=0.14, bend_r=0.36, rot=(0.0, 0.0, math.pi))
    t3.add_rotary_handwheel_valve(a, center=(9.22, 7.65, 1.35), radius=0.22, rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_industrial_toggle_breaker_panel(a, center=(10.4, 7.45, 1.55), width=0.52, height=0.38, depth=0.065)
    t3.add_cable_gland_junction_box(a, center=(10.4, 7.45, 0.92), width=0.38, height=0.28, depth=0.12)
    t3.add_cooling_fin_heatsink_block(a, center=(11.55, 8.6, 1.45), width=0.95, depth=0.22, height=0.65, fin_count=12, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_braided_hose_loom(
        a, p0=(10.2, 8.2, 3.35), p1=(8.9, 6.9, 4.35), p2=(7.3, 5.4, 3.85), p3=(6.6, 4.5, 2.55),
        radius=0.055, strands=2, n_clamps=4,
    )
    for gx, gy, gyaw in ((-10.2, -7.2, 0.0), (10.2, -7.2, 0.0), (-7.2, 9.8, 0.0), (7.2, 9.8, 0.0)):
        t3.add_grated_trench_frame(a, center=(gx, gy, 0.02), length=2.4, width=0.44, depth=0.04, bar_pitch=0.08, rot=(0.0, 0.0, gyaw))


# ---------------------------------------------------------------------------
# MODULE 4: `ard_atmo_sensor_spire_34m` (~38k tris)
# ---------------------------------------------------------------------------
def build_ard_atmo_sensor_spire_34m(b: ArdenBuilder) -> None:
    hex_bot = [(math.cos(math.radians(30 + i * 60)) * 5.8, math.sin(math.radians(30 + i * 60)) * 5.8) for i in range(6)]
    hex_top = [(math.cos(math.radians(30 + i * 60)) * 4.0, math.sin(math.radians(30 + i * 60)) * 4.0) for i in range(6)]
    b.tapered_prism(hex_bot, hex_top, -6.0, 4.8, mat="ard_concrete_moss", bucket="macro_conc")
    for zl in (-4.0, -2.0, 0.0, 2.0, 3.8):
        t = (zl + 6.0) / 10.8
        rr = 5.8 * (1.0 - t) + 4.0 * t + 0.05
        b.ring((0.0, 0.0, zl), rr, rr - 0.14, 0.11, "ard_titanium_dark", segs=6, bucket="raw", rot=(0, 0, math.radians(30)))
    b.chamfer_box((0.0, -4.4, 1.75), (2.4, 0.95, 3.1), cut=0.14, mat="ard_titanium_forged", bucket="mech")
    b.box((0.0, -4.85, 1.70), (1.75, 0.16, 2.55), "ard_titanium_dark", bucket="plate")
    b.box((0.0, -4.92, 3.15), (1.6, 0.12, 0.14), "ard_emissive_amber", bucket="raw")
    b.ring((0.0, 0.0, 4.90), 4.45, 2.6, 0.34, "ard_titanium_roof", segs=24, bucket="macro_ti")
    # Wave 5A Zero-Glass Opaque Titanium & Armored-Viewport Gallery Parapet (replaces ard_glass_clear!)
    b.ring((0.0, 0.0, 5.18), 4.40, 4.24, 0.24, "ard_titanium_forged", segs=24, bucket="mech")
    b.ring((0.0, 0.0, 5.58), 4.38, 4.30, 0.42, "ard_armored_viewport", segs=24, bucket="raw")
    b.ring((0.0, 0.0, 5.84), 4.42, 4.28, 0.07, "ard_accent_copper", segs=24, bucket="mech")
    b.ring((0.0, 0.0, 6.10), 4.42, 4.28, 0.09, "ard_titanium_roof", segs=24, bucket="mech")
    for pi in range(12):
        pa = 2.0 * math.pi * pi / 12.0
        b.box((math.cos(pa) * 4.35, math.sin(pa) * 4.35, 5.58), (0.10, 0.14, 1.08), "ard_titanium_forged", bucket="mech", rot=(0, 0, pa))

    # Wave 5A Tier-3 Airlock Surround, Plinth Cooling/Telemetry Manifolds & Spire Fin Anchor Flanges
    a = t3.Tier3Adapter(b, palette=ARD_TIER3_PALETTE)
    _ard_dress_airlock_door_surround(b, (0.0, -4.90, 0.22), door_w=1.82, door_h=2.72, yaw_z=0.0)
    for fi_p in range(6):
        ang_f = math.radians(fi_p * 60.0)
        if fi_p == 4:  # skip front doorway face (-Y = 240..300 deg)
            continue
        ca, sa = math.cos(ang_f), math.sin(ang_f)
        fx, fy = ca * 4.18, sa * 4.18
        rot_z = ang_f + math.pi * 0.5
        t3.add_angled_louver_vent_grille(
            a, center=(fx, fy, 2.25), width=1.65, height=0.95, depth=0.14, blade_count=6,
            rot=(0.0, 0.0, rot_z),
        )
        t3.add_recessed_hex_bolt_plate(
            a, center=(ca * 4.45, sa * 4.45, 0.72), width=0.52, height=0.34, thick=0.028,
            rot=(math.pi * 0.5, 0.0, rot_z),
        )
        t3.add_gusset_bracket_rib(
            a, center=(ca * 3.85, sa * 3.85, 4.28), length=0.55, height=0.48, thick=0.06,
            rot=(0.0, 0.0, ang_f),
        )
    # Eye-level pressurized atmospheric sampling manifold on +X plinth flank
    t3.add_cooling_fin_heatsink_block(a, center=(4.25, 0.0, 1.35), width=0.88, depth=0.22, height=0.52, fin_count=12, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_flanged_pipe_elbow_manifold(a, center=(4.15, 0.95, 1.55), pipe_r=0.11, bend_r=0.28, rot=(0.0, 0.0, 0.0))
    t3.add_rotary_handwheel_valve(a, center=(4.32, 0.95, 1.12), radius=0.16, rot=(0.0, math.pi * 0.5, 0.0))
    t3.add_braided_hose_loom(
        a, p0=(4.18, -0.55, 1.65), p1=(4.38, -0.15, 2.05), p2=(4.38, 0.45, 2.05), p3=(4.18, 0.85, 1.65),
        radius=0.036, strands=2, n_clamps=3,
    )
    for fi_b in range(3):
        af = math.radians(90.0 + fi_b * 120.0)
        t3.add_machined_anchor_flange(a, center=(math.cos(af) * 2.25, math.sin(af) * 2.25, 5.06), outer_r=0.52, inner_r=0.28, height=0.12, bolt_count=8)
        t3.add_fresnel_strobe_beacon(a, center=(math.cos(af) * 4.18, math.sin(af) * 4.18, 6.14), radius=0.10, height=0.24, emitter_mat="emi_cyan")

    b.cylinder((0.0, 0.0, 16.6), 1.65, 23.6, "ard_ceramic_warm", segs=36, bucket="smooth", r_top=0.62)
    for fi in range(3):
        ang = math.radians(90.0 + fi * 120.0)
        b.push_xform(Matrix.Rotation(ang, 4, "Z"))
        fin_pts = [(0.95, 4.8), (3.45, 4.8), (2.85, 11.5), (2.10, 19.0), (1.35, 25.5), (0.68, 28.2), (0.55, 28.2)]
        b.extrude_poly(fin_pts, 0.56, axis="Y", center=(0.0, 0.0, 0.0), mat="ard_titanium_roof", bucket="macro_ti")
        b.beam((2.82, 0.0, 11.6), (1.42, 0.0, 25.2), 0.12, 0.14, "ard_emissive_hydro_cyan", bucket="raw")
        b.tube((1.72, 0.45, 4.8), (0.82, 0.25, 27.5), 0.09, "ard_titanium_forged", segs=14)
        b.tube((1.72, -0.45, 4.8), (0.82, -0.25, 27.5), 0.07, "ard_accent_copper", segs=12)
        b.pop_xform()

    for ti, (zr, r_ring, n_arms) in enumerate(((14.5, 3.6, 8), (20.5, 2.9, 8), (25.5, 2.2, 6))):
        b.ring((0.0, 0.0, zr), r_ring, r_ring - 0.34, 0.42, "ard_titanium_forged", segs=32, bucket="macro_ti")
        b.ring((0.0, 0.0, zr + 0.18), r_ring + 0.06, r_ring - 0.06, 0.10, "ard_emissive_amber" if ti == 1 else "ard_emissive_hydro_cyan", segs=32, bucket="raw")
        for ai in range(n_arms):
            a = 2.0 * math.pi * ai / n_arms + ti * 0.4
            ca, sa = math.cos(a), math.sin(a)
            b.beam((ca * 0.85, sa * 0.85, zr - 0.65), (ca * (r_ring - 0.1), sa * (r_ring - 0.1), zr), 0.18, 0.20, "ard_titanium_forged", bucket="mech")
            px, py = ca * (r_ring + 0.25), sa * (r_ring + 0.25)
            b.cylinder((px, py, zr + 0.35), 0.16, 0.72, "ard_titanium_roof", segs=16, bucket="smooth")
            b.sphere((px, py, zr + 0.76), 0.20, "ard_ceramic_warm", u_segs=18, v_segs=12, bucket="smooth")

    b.ring((0.0, 0.0, 28.4), 1.68, 0.65, 0.55, "ard_titanium_forged", segs=32, bucket="macro_ti")
    b.sphere((0.0, 0.0, 29.85), (1.58, 1.58, 1.48), "ard_ceramic_warm", u_segs=32, v_segs=22, bucket="smooth")
    for ki in range(8):
        a = math.pi * ki / 8.0
        b.ring((0.0, 0.0, 29.85), 1.62, 1.52, 0.12, "ard_titanium_forged", segs=32, bucket="mech", rot=(math.pi * 0.5, 0.0, a))
    b.cylinder((0.0, 0.0, 32.6), 0.14, 3.4, "ard_titanium_roof", segs=16, bucket="smooth", r_top=0.03)
    b.sphere((0.0, 0.0, 34.35), 0.14, "ard_emissive_amber", u_segs=16, v_segs=12, bucket="raw")


# ---------------------------------------------------------------------------
# MODULE 5: `ard_river_suspension_walkway_24m` (~48k tris)
# ---------------------------------------------------------------------------
def build_ard_river_suspension_walkway_24m(b: ArdenBuilder) -> None:
    L = 24.0
    half_L = L * 0.5
    deck_w = 3.8
    half_w = deck_w * 0.5

    def _deck_z(x: float) -> float:
        u = max(-1.0, min(1.0, x / half_L))
        return 0.62 * (1.0 - u * u)

    def _arch_z(x: float) -> float:
        u = max(-1.0, min(1.0, x / half_L))
        return 0.20 + 5.25 * (1.0 - u * u)

    for sx in (-1.0, 1.0):
        ab_bot = [(-1.8, -3.2), (1.8, -3.2), (1.8, 3.2), (-1.8, 3.2)]
        ab_top = [(-1.3, -2.5), (1.3, -2.5), (1.3, 2.5), (-1.3, 2.5)]
        b.tapered_prism(ab_bot, ab_top, -9.5, 0.25, mat="ard_concrete_pier", bucket="macro_conc", center=(sx * (half_L + 0.6), 0.0, 0.0))
        for zl in (-7.5, -5.5, -3.5, -1.5):
            b.box((sx * (half_L + 0.6), 0.0, zl), (3.1, 5.9, 0.10), "ard_titanium_dark", bucket="raw")
        for sy in (-half_w - 0.32, +half_w + 0.32):
            b.chamfer_box((sx * (half_L - 0.15), sy, 0.85), (0.68, 0.58, 1.75), cut=0.08, mat="ard_concrete_moss", bucket="macro_conc")
            b.box((sx * (half_L - 0.15), sy, 1.48), (0.72, 0.62, 0.16), "ard_emissive_amber", bucket="raw")

    n_seg = 32
    for sy in (-1.0, 1.0):
        arch_pts, edge_pts, hand_pts = [], [], []
        for i in range(n_seg + 1):
            x = -half_L + L * (i / n_seg)
            u = x / half_L
            y_arch = sy * (half_w + 0.34 - 0.44 * (1.0 - u * u))
            arch_pts.append(Vector((x, y_arch, _arch_z(x))))
            edge_pts.append(Vector((x, sy * (half_w + 0.14), _deck_z(x) - 0.22)))
            hand_pts.append(Vector((x, sy * (half_w + 0.04), _deck_z(x) + 1.12)))
        b.sweep_rect_profile(arch_pts, width=0.38, height=0.52, mat="ard_titanium_roof", bucket="macro_ti", taper_ends=1.18)
        b.sweep_rect_profile(edge_pts, width=0.34, height=0.46, mat="ard_titanium_forged", bucket="macro_ti")
        b.sweep_rect_profile(hand_pts, width=0.09, height=0.07, mat="ard_titanium_roof", bucket="mech")

    for x_cross in (-6.5, -3.2, 0.0, 3.2, 6.5):
        u = x_cross / half_L
        ya = half_w + 0.34 - 0.44 * (1.0 - u * u)
        za = _arch_z(x_cross)
        b.beam((x_cross, -ya, za), (x_cross, +ya, za), 0.24, 0.20, "ard_titanium_forged", bucket="mech")

    for i in range(2, n_seg - 1, 2):
        x = -half_L + L * (i / n_seg)
        u = x / half_L
        ya = half_w + 0.34 - 0.44 * (1.0 - u * u)
        za = _arch_z(x)
        zd = _deck_z(x)
        for sy in (-1.0, 1.0):
            b.tube((x, sy * (half_w + 0.14), zd - 0.08), (x, sy * ya, za - 0.12), 0.040, "ard_titanium_forged", segs=12)
            b.cylinder((x, sy * (half_w + 0.14), zd + 0.08), 0.09, 0.18, "ard_titanium_roof", segs=14, bucket="mech")
            b.cylinder((x, sy * ya, za - 0.24), 0.09, 0.18, "ard_titanium_roof", segs=14, bucket="mech")
        b.box((x, 0.0, zd - 0.42), (0.28, deck_w + 0.35, 0.32), "ard_titanium_forged", bucket="mech")

    n_planks = 64
    plank_pitch = L / n_planks
    for pi in range(n_planks):
        x = -half_L + (pi + 0.5) * plank_pitch
        zd = _deck_z(x)
        dz_dx = -1.24 * x / (half_L * half_L)
        pitch_y = -math.atan(dz_dx)
        b.box((x, 0.0, zd - 0.06), (plank_pitch - 0.032, deck_w - 0.16, 0.11), "ard_cedar_soffit", bucket="plate", rot=(0.0, pitch_y, 0.0))

    # Wave 6B Zero-Glass Opaque Cedar-and-Titanium Safety Balustrades (replaces translucent ard_glass_clear panels!)
    n_gl = 14
    gl_l = L / n_gl
    for gi in range(n_gl):
        x = -half_L + (gi + 0.5) * gl_l
        zd = _deck_z(x)
        dz_dx = -1.24 * x / (half_L * half_L)
        pitch_y = -math.atan(dz_dx)
        for sy in (-1.0, 1.0):
            # Opaque horizontal cedar safety slats + forged-titanium kick-curb & tension mid-bar (ZERO glass!)
            b.box((x, sy * (half_w + 0.03), zd + 0.28), (gl_l - 0.10, 0.06, 0.11), "ard_cedar_soffit", bucket="mech", rot=(0.0, pitch_y, 0.0))
            b.box((x, sy * (half_w + 0.03), zd + 0.58), (gl_l - 0.10, 0.06, 0.11), "ard_cedar_soffit", bucket="mech", rot=(0.0, pitch_y, 0.0))
            b.box((x, sy * (half_w + 0.03), zd + 0.86), (gl_l - 0.10, 0.05, 0.075), "ard_titanium_forged", bucket="mech", rot=(0.0, pitch_y, 0.0))
            b.box((x - gl_l * 0.48, sy * (half_w + 0.04), zd + 0.56), (0.075, 0.10, 1.08), "ard_titanium_forged", bucket="mech", rot=(0.0, pitch_y, 0.0))
            b.box((x, sy * (half_w - 0.08), zd + 0.08), (gl_l - 0.14, 0.06, 0.07), "ard_emissive_amber", bucket="raw", rot=(0.0, pitch_y, 0.0))

    # Wave 6B Tier-3 Rugged Frontier Bridge Hardware: Seismic Dampers, Under-Deck Coolant Pipe, Threshold Grates & Beacons
    # Keeps entire 3.8m wide arched cedar walkway (Y in [-1.8, +1.8]) 100% unobstructed and walkable!
    a = t3.Tier3Adapter(b, palette=ARD_TIER3_PALETTE)
    for sx in (-1.0, 1.0):
        # Flush grated expansion-joint deck trenches at both bridge entry thresholds
        t3.add_grated_trench_frame(a, center=(sx * (half_L - 0.55), 0.0, 0.04), length=3.4, width=0.46, depth=0.04, bar_pitch=0.075, rot=(0.0, 0.0, math.pi * 0.5))
        # Abutment anchor flanges, seismic bridge dampers, splice plates & navigation beacons
        for sy in (-1.0, 1.0):
            t3.add_machined_anchor_flange(a, center=(sx * (half_L + 0.45), sy * (half_w + 0.25), 0.28), outer_r=0.44, inner_r=0.22, height=0.09, bolt_count=6)
            t3.add_telescoping_hydraulic_piston(
                a,
                p0=(sx * (half_L + 0.35), sy * (half_w - 0.25), -0.95),
                p1=(sx * (half_L - 0.85), sy * (half_w - 0.25), -0.22),
                barrel_r=0.11, extend_frac=0.55, stages=2,
            )
            t3.add_fresnel_strobe_beacon(a, center=(sx * (half_L - 0.15), sy * (half_w + 0.32), 1.76), radius=0.095, height=0.22, emitter_mat="emi_amber")
            t3.add_recessed_hex_bolt_plate(a, center=(sx * (half_L + 0.6), sy * 2.55, -0.55), width=0.62, height=0.42, thick=0.028, rot=(math.pi * 0.5, 0.0, 0.0 if sy < 0 else math.pi))
        # Abutment lighting junction box & breaker panel tucked onto outer flank (clear of walkway!)
        t3.add_cable_gland_junction_box(a, center=(sx * (half_L + 0.6), -2.55, -1.65), width=0.38, height=0.28, depth=0.12)
        t3.add_industrial_toggle_breaker_panel(a, center=(sx * (half_L + 0.6), +2.55, -1.65), width=0.44, height=0.32, depth=0.06, rot=(0.0, 0.0, math.pi))
    # Insulated frontier coolant/utility pipeline & braided loom tucked along under-deck -Y stringer
    t3.add_flanged_pipe_elbow_manifold(a, center=(-half_L + 0.85, -half_w - 0.28, -0.35), pipe_r=0.12, bend_r=0.26, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_rotary_handwheel_valve(a, center=(+half_L - 0.85, -half_w - 0.38, -0.35), radius=0.18, rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_braided_hose_loom(
        a,
        p0=(-6.0, -half_w - 0.24, 0.05), p1=(-2.0, -half_w - 0.32, 0.32),
        p2=(+2.0, -half_w - 0.32, 0.32), p3=(+6.0, -half_w - 0.24, 0.05),
        radius=0.036, strands=2, n_clamps=4,
    )
    # Arch crown gusset ribs & rivet seam strips along outer steel edge girders
    for x_g in (-6.5, 0.0, +6.5):
        u_g = x_g / half_L
        ya_g = half_w + 0.34 - 0.44 * (1.0 - u_g * u_g)
        za_g = _arch_z(x_g)
        for sy in (-1.0, 1.0):
            t3.add_gusset_bracket_rib(a, center=(x_g, sy * (ya_g - 0.24), za_g - 0.22), length=0.48, height=0.42, thick=0.055, rot=(0.0, 0.0, math.pi * 0.5 if sy > 0 else -math.pi * 0.5))
    t3.add_rivet_seam_strip(a, p0=(-10.5, -half_w - 0.32, 0.02), p1=(+10.5, -half_w - 0.32, 0.02), width=0.10, pitch=0.55, up=(0.0, -1.0, 0.0))


# ---------------------------------------------------------------------------
# MODULE 6: `ard_crew_habitat_terrace_18m` (~30k tris)
# ---------------------------------------------------------------------------
def build_ard_crew_habitat_terrace_18m(b: ArdenBuilder) -> None:
    pl_bot = [(-9.4, -5.8), (9.4, -5.8), (9.8, 5.8), (-9.8, 5.8)]
    pl_top = [(-8.6, -5.0), (8.6, -5.0), (9.0, 5.2), (-9.0, 5.2)]
    b.tapered_prism(pl_bot, pl_top, -6.0, 0.35, mat="ard_concrete_moss", bucket="macro_conc")
    for zl in (-4.2, -2.4, -0.8):
        b.box((0.0, -5.3, zl), (17.8, 0.14, 0.10), "ard_titanium_dark", bucket="raw")
    b.box((0.0, -0.2, 0.38), (17.2, 9.8, 0.10), "ard_slate_floor", bucket="macro_conc")

    b.chamfer_box((0.0, 1.2, 2.25), (15.6, 7.6, 3.7), cut=0.35, mat="ard_concrete_moss", bucket="macro_conc")
    b.add_panel_seam_grooves((0.0, -2.62, 0.0), 15.0, 0.10, [1.5, 2.8], axis="Y")
    b.box((0.0, -1.6, 2.2), (11.8, 1.8, 2.65), "ard_window_amber", bucket="raw")
    _ard_armored_viewport_bay(b, (0.0, -2.66, 2.2), 12.4, 2.75, n_bays=4, add_louvers=True, add_bolts=True)
    for mx in (-6.2, -4.65, -3.1, -1.55, 0.0, 1.55, 3.1, 4.65, 6.2):
        b.box((mx, -2.68, 2.2), (0.16, 0.28, 2.85), "ard_titanium_forged", bucket="mech")
    b.chamfer_box((6.4, -3.2, 2.0), (2.8, 1.8, 3.2), cut=0.14, mat="ard_titanium_forged", bucket="macro_ti")
    b.box((6.4, -4.12, 3.35), (2.2, 0.14, 0.12), "ard_emissive_amber", bucket="raw")

    b.chamfer_box((0.0, -0.4, 4.32), (17.6, 10.6, 0.56), cut=0.22, mat="ard_concrete_moss", bucket="macro_conc")
    b.chamfer_box((0.0, -0.4, 4.38), (17.8, 10.8, 0.26), cut=0.20, mat="ard_titanium_roof", bucket="macro_ti")
    for sx in range(-11, 12):
        b.box((sx * 0.72, -4.1, 4.02), (0.28, 2.8, 0.08), "ard_cedar_soffit", bucket="mech")
    # Wave 5A Zero-Glass Opaque Architectural Terrace Parapet (replaces ard_glass_clear!)
    _ard_opaque_parapet_segment(b, Vector((-8.4, -5.52, 4.60)), Vector((+8.4, -5.52, 4.60)), z_base=4.60, height=0.98)

    b.chamfer_box((-0.6, 0.8, 6.25), (14.8, 7.2, 3.45), cut=0.45, mat="ard_ceramic_warm", bucket="macro_conc")
    b.box((-0.6, -1.8, 6.25), (12.2, 1.6, 2.45), "ard_window_amber", bucket="raw")
    _ard_armored_viewport_bay(
        b, (-0.6, -2.84, 6.25), 12.6, 2.55,
        rot=(math.radians(-6.0), 0.0, 0.0), n_bays=4, add_louvers=True, add_bolts=True,
    )
    for mx in (-6.8, -5.0, -3.2, -1.4, 0.4, 2.2, 4.0, 5.8):
        b.box((mx, -2.86, 6.25), (0.16, 0.28, 2.68), "ard_titanium_forged", bucket="mech")

    roof_rings = []
    for xi in range(19):
        u = (xi / 18.0) * 2.0 - 1.0
        x = u * 9.9
        z_lift = 8.05 + 0.58 * (1.0 - u * u) + 0.48 * (abs(u) ** 2.4)
        cf = 1.0 - 0.16 * (u * u)
        roof_rings.append([
            Vector((x, -6.8 * cf, z_lift + 0.18)),
            Vector((x, -2.0 * cf, z_lift + 0.94)),
            Vector((x, 4.8 * cf, z_lift + 0.52)),
            Vector((x, 6.2 * cf, z_lift - 0.12)),
            Vector((x, -5.8 * cf, z_lift - 0.14)),
        ])
    b.loft_rings(roof_rings, mat="ard_titanium_roof", bucket="hull_subd", cap_start=True, cap_end=True)
    for sx in range(-12, 13):
        b.box((sx * 0.72, -3.2, 7.95), (0.28, 5.6, 0.07), "ard_cedar_soffit", bucket="mech")
    b.box((0.0, -5.6, 7.95), (15.8, 0.14, 0.09), "ard_emissive_amber", bucket="raw")

    b.chamfer_box((8.0, 1.8, 2.2), (2.2, 3.6, 3.2), cut=0.18, mat="ard_titanium_forged", bucket="macro_ti")
    for cy in (0.9, 2.7):
        b.cylinder((8.2, cy, 4.35), 0.52, 1.15, "ard_titanium_roof", segs=28, bucket="smooth")
    # Architectural veranda privacy louvers, bolted concrete tie-pins & roof thermal baffles!
    for li in range(16):
        lx = -7.2 + li * 0.96
        b.chamfer_box((lx, 0.8, 9.15), (0.16, 3.8, 0.34), cut=0.03, mat="ard_titanium_forged", bucket="mech", rot=(0, math.radians(16), 0))
    for sx in (-1.0, 1.0):
        for ly in (-4.8, -4.2, -3.6, -3.0, -2.4):
            b.chamfer_box((sx * 8.45, ly, 6.25), (0.16, 0.32, 3.25), cut=0.03, mat="ard_cedar_soffit", bucket="mech")
    for bx in (-7.5, -5.0, -2.5, 0.0, 2.5, 5.0, 7.5):
        for bz in (-3.6, -1.8, 0.0):
            b.cylinder((bx, -5.18, bz), 0.09, 0.14, "ard_titanium_forged", segs=14, bucket="mech", rot=(math.pi * 0.5, 0, 0))
    # Track M1: Dress blank rear (+Y=5.0m) & -X flank concrete walls of crew habitat w/ pilasters, louvers, pipes & hatch!
    gdl.dress_blank_wall_quad(
        b,
        (-7.4, 5.02, 0.4), (+7.4, 5.02, 0.4),
        (+7.4, 5.02, 7.8), (-7.4, 5.02, 7.8),
        outward_hint=(0.0, 1.0, 0.0),
        pal=gdl.ARDEN_OUTPOST_PAL,
        add_buttresses=True, add_louvers=True, add_pipes=True,
        add_catwalk=False, add_ladder=False, add_hatch=True, add_floods=True,
        bay_width_target=6.0,
    )
    gdl.dress_blank_wall_quad(
        b,
        (-7.82, -2.2, 0.4), (-7.82, +4.6, 0.4),
        (-7.82, +4.6, 4.1), (-7.82, -2.2, 4.1),
        outward_hint=(-1.0, 0.0, 0.0),
        pal=gdl.ARDEN_OUTPOST_PAL,
        add_buttresses=True, add_louvers=True, add_pipes=True,
        add_catwalk=False, add_ladder=False, add_hatch=False, add_floods=False,
        bay_width_target=5.0,
    )
    # Wave 5A Tier-3 Entry Airlock Surround, Cantilever Gussets & +X Environmental Utility Bank
    a = t3.Tier3Adapter(b, palette=ARD_TIER3_PALETTE)
    _ard_dress_airlock_door_surround(b, (6.4, -4.12, 0.44), door_w=1.85, door_h=2.75, yaw_z=0.0)
    for gx in (-6.4, -2.4, +1.6):
        t3.add_gusset_bracket_rib(a, center=(gx, -2.65, 3.65), length=0.58, height=0.52, thick=0.055, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_rivet_seam_strip(a, p0=(-7.4, -2.64, 3.72), p1=(+4.8, -2.64, 3.72), width=0.09, pitch=0.32, up=(0.0, -1.0, 0.0))
    # +X Utility HVAC/Hydronic Module Tier-3 manifolds, valves & cooling fins
    t3.add_cooling_fin_heatsink_block(a, center=(9.12, 1.8, 2.25), width=1.45, depth=0.24, height=0.72, fin_count=14, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_flanged_pipe_elbow_manifold(a, center=(8.45, 0.0, 2.45), pipe_r=0.12, bend_r=0.28, rot=(0.0, 0.0, 0.0))
    t3.add_rotary_handwheel_valve(a, center=(8.45, -0.18, 1.85), radius=0.18, rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_braided_hose_loom(
        a, p0=(8.35, 0.55, 3.2), p1=(8.65, 1.25, 3.55), p2=(8.65, 2.15, 3.55), p3=(8.35, 2.85, 3.2),
        radius=0.042, strands=2, n_clamps=3,
    )
    t3.add_recessed_hex_bolt_plate(a, center=(-7.6, -5.05, 0.12), width=0.44, height=0.30, thick=0.024, rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_recessed_hex_bolt_plate(a, center=(+7.6, -5.05, 0.12), width=0.44, height=0.30, thick=0.024, rot=(math.pi * 0.5, 0.0, 0.0))


# ---------------------------------------------------------------------------
# MODULE 7: `ard_hydro_generator_weir_20m` (~42k tris)
# ---------------------------------------------------------------------------
def build_ard_hydro_generator_weir_20m(b: ArdenBuilder) -> None:
    weir_bot = [(-10.6, -4.6), (10.6, -4.6), (10.6, 4.4), (-10.6, 4.4)]
    weir_top = [(-10.2, -2.0), (10.2, -2.0), (10.2, 2.6), (-10.2, 2.6)]
    b.tapered_prism(weir_bot, weir_top, -5.5, 2.2, mat="ard_concrete_pier", bucket="macro_conc")
    for px in (-8.4, -2.8, +2.8, +8.4):
        p_bot = [(-1.25, -4.8), (1.25, -4.8), (1.25, 3.8), (-1.25, 3.8)]
        p_top = [(-0.92, -2.6), (0.92, -2.6), (0.92, 2.9), (-0.92, 2.9)]
        b.tapered_prism(p_bot, p_top, -5.5, 4.6, mat="ard_concrete_moss", bucket="macro_conc", center=(px, 0.0, 0.0))
        for zl in (-2.5, -0.5, 1.5, 3.2):
            b.box((px, -2.7, zl), (2.05, 0.14, 0.10), "ard_titanium_dark", bucket="raw")
        b.chamfer_box((px, 0.2, 5.25), (1.35, 1.65, 1.25), cut=0.14, mat="ard_titanium_forged", bucket="mech")
        b.cylinder((px, 0.2, 6.2), 0.22, 0.95, "ard_titanium_roof", segs=20, bucket="smooth")
        b.ring((px, 0.2, 6.55), 0.28, 0.20, 0.14, "ard_emissive_hydro_cyan", segs=20, bucket="raw")

    for tx in (-5.6, 0.0, +5.6):
        b.ring((tx, -2.1, 1.35), 1.95, 1.48, 2.8, "ard_titanium_forged", segs=36, bucket="macro_ti", rot=(math.pi * 0.5, 0, 0))
        b.ring((tx, -3.45, 1.35), 2.08, 1.52, 0.36, "ard_titanium_roof", segs=36, bucket="macro_ti", rot=(math.pi * 0.5, 0, 0))
        b.ring((tx, -3.22, 1.35), 1.52, 1.36, 0.22, "ard_emissive_hydro_cyan", segs=36, bucket="raw", rot=(math.pi * 0.5, 0, 0))
        b.cylinder((tx, -2.2, 1.35), 0.44, 2.2, "ard_titanium_roof", segs=24, bucket="smooth", rot=(math.pi * 0.5, 0, 0), r_top=0.18)
        for bi in range(8):
            ba = 2.0 * math.pi * bi / 8.0
            b.push_xform(
                Matrix.Translation(Vector((tx, -2.5, 1.35)))
                @ Matrix.Rotation(ba, 4, "Y")
                @ Matrix.Rotation(math.radians(32.0), 4, "Z")
            )
            b.chamfer_box((0.88, 0.0, 0.0), (1.02, 0.44, 0.11), cut=0.02, mat="ard_titanium_roof", bucket="plate")
            b.pop_xform()

    b.box((0.0, -0.2, 4.65), (20.8, 2.1, 0.22), "mk_grate", bucket="raw")
    for sy in (-1.12, +0.92):
        b.box((0.0, sy, 4.65), (21.0, 0.18, 0.34), "ard_titanium_forged", bucket="mech")
        b.box((0.0, sy, 5.72), (21.0, 0.08, 0.07), "ard_titanium_roof", bucket="mech")
        b.box((0.0, sy, 5.22), (21.0, 0.05, 0.05), "ard_titanium_forged", bucket="mech")
        for rx in range(-10, 11, 2):
            b.box((float(rx), sy, 5.18), (0.07, 0.07, 1.08), "ard_titanium_forged", bucket="mech")

    # 4. Armored Bank Transformer Housing (+X End) & Glowing Cyan Pressurized Power Conduits!
    b.chamfer_box((11.6, 0.4, 3.6), (3.4, 4.8, 4.4), cut=0.24, mat="ard_concrete_moss", bucket="macro_conc")
    b.chamfer_box((11.6, 0.4, 5.95), (3.8, 5.2, 0.42), cut=0.12, mat="ard_titanium_roof", bucket="macro_ti")
    # High-voltage ceramic insulator stacks & cooling radiator fins on bank transformer housing
    for iy in (-1.0, 0.0, +1.0, +2.0):
        b.cylinder((11.6, iy, 6.75), 0.22, 1.25, "ard_ceramic_warm", segs=20, bucket="smooth")
        for rz in (6.35, 6.60, 6.85, 7.10):
            b.ring((11.6, iy, rz), 0.34, 0.20, 0.07, "ard_titanium_roof", segs=20, bucket="mech")
    for cz in (3.65, 4.10):
        pts = [Vector((-8.4, -2.55, cz)), Vector((0.0, -2.55, cz)), Vector((8.6, -2.55, cz)), Vector((10.6, -1.2, cz + 0.4))]
        b.sweep_polyline(pts, radius=0.14, ring_segs=18, mat="ard_emissive_hydro_cyan", bucket="raw")
        for cx in (-7.2, -4.8, -2.4, 0.0, 2.4, 4.8, 7.2):
            b.ring((cx, -2.55, cz), 0.24, 0.14, 0.22, "ard_titanium_forged", segs=18, bucket="mech", rot=(0, math.pi * 0.5, 0))

    # Wave 6B Tier-3 Frontier Hydro Weir: Sluice Pistons, Turbine Flanges, Transformer Radiators & Controls
    # Keeps top grated maintenance catwalk (Z=4.65m, Y in [-1.1,+0.9]) 100% unobstructed and walkable!
    a = t3.Tier3Adapter(b, palette=ARD_TIER3_PALETTE)
    for px in (-8.4, -2.8, +2.8, +8.4):
        # Telescoping hydraulic sluice-gate actuator pistons & pier anchor splice plates
        t3.add_telescoping_hydraulic_piston(
            a, p0=(px, -2.65, 4.45), p1=(px, -3.15, 2.15),
            barrel_r=0.12, extend_frac=0.58, stages=2,
        )
        t3.add_fresnel_strobe_beacon(a, center=(px, 0.2, 6.72), radius=0.11, height=0.24, emitter_mat="emi_cyan")
        t3.add_recessed_hex_bolt_plate(a, center=(px, -2.72, 2.85), width=0.58, height=0.42, thick=0.028, rot=(math.pi * 0.5, 0.0, 0.0))
    for tx in (-5.6, 0.0, +5.6):
        # Turbine shroud anchor flanges & overhead maintenance gussets
        t3.add_machined_anchor_flange(a, center=(tx, -3.48, 1.35), outer_r=2.12, inner_r=1.54, height=0.14, bolt_count=12, rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_grated_trench_frame(a, center=(tx, -0.2, 4.68), length=3.2, width=1.65, depth=0.04, bar_pitch=0.085)
        t3.add_gusset_bracket_rib(a, center=(tx, -1.18, 4.32), length=0.56, height=0.46, thick=0.06, rot=(0.0, 0.0, -math.pi * 0.5))
    # Armored +X Bank Transformer Housing: cooling-fin oil radiators, switchgear, coolant elbows & telemetry
    t3.add_cooling_fin_heatsink_block(a, center=(13.28, +0.4, 3.65), width=2.4, depth=0.24, height=1.35, fin_count=16, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_angled_louver_vent_grille(a, center=(11.6, +2.82, 3.85), width=2.4, height=1.25, depth=0.16, blade_count=6, rot=(0.0, 0.0, math.pi))
    t3.add_recessed_mfd_bezel_screen(a, center=(11.2, -2.02, 3.85), width=0.92, height=0.58, tile="power_grid")
    t3.add_industrial_toggle_breaker_panel(a, center=(12.35, -2.02, 3.65), width=0.46, height=0.34, depth=0.06)
    t3.add_cable_gland_junction_box(a, center=(12.35, -2.02, 3.05), width=0.38, height=0.26, depth=0.11)
    t3.add_keypad_access_terminal(a, center=(10.35, -2.02, 3.65), width=0.22, height=0.34, depth=0.07)
    t3.add_flanged_pipe_elbow_manifold(a, center=(9.85, -2.42, 3.65), pipe_r=0.16, bend_r=0.34, rot=(0.0, 0.0, math.pi))
    t3.add_rotary_handwheel_valve(a, center=(9.65, -2.55, 4.10), radius=0.22, rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_braided_hose_loom(
        a,
        p0=(9.85, -2.35, 3.45), p1=(10.45, -2.55, 2.95),
        p2=(11.15, -2.55, 2.65), p3=(11.65, -2.05, 2.45),
        radius=0.042, strands=2, n_clamps=3,
    )
    t3.add_architectural_coping_drip_trim(a, center=(11.6, -2.12, 6.14), length=3.6, width=0.26, height=0.07, joints=2)


# ---------------------------------------------------------------------------
# MODULE 8: `ard_forest_conifer_hero_cluster` (~105k tris!)
# High-detail lush multi-tier boreal conifers (3 varied heights) + mossy boulders + ferns!
# ---------------------------------------------------------------------------
def build_ard_forest_conifer_hero_cluster(b: ArdenBuilder) -> None:
    b.sculpted_conifer_tree((0.0, 0.0, 0.0), height=17.4, crown_radius=3.75, trunk_r=0.39, whorls=21, seed=11, dense=True)
    b.sculpted_conifer_tree((-3.8, 2.4, -0.15), height=13.6, crown_radius=3.05, trunk_r=0.31, whorls=18, seed=29, dense=True)
    b.sculpted_conifer_tree((3.4, 1.9, -0.10), height=10.2, crown_radius=2.45, trunk_r=0.24, whorls=15, seed=47, dense=True)

    b.sculpted_boulder((-2.1, -1.8, 0.45), (1.75, 1.35, 1.05), seed=5, subdiv=4)
    b.sculpted_boulder((2.5, -1.2, 0.30), (1.30, 1.15, 0.82), seed=17, subdiv=4)
    b.sculpted_boulder((0.4, 2.9, 0.35), (1.45, 1.05, 0.78), seed=31, subdiv=4)
    b.sculpted_boulder((-3.5, 0.9, 0.25), (1.15, 0.95, 0.72), seed=53, subdiv=4)

    fern_sites = [
        (-1.2, -2.6, 0.0, 1.12, 16, 3),
        (1.6, -2.1, 0.0, 1.02, 15, 7),
        (-3.2, -0.4, 0.0, 0.96, 14, 13),
        (3.5, 0.2, 0.0, 0.94, 14, 19),
        (-0.8, 2.2, 0.0, 1.06, 15, 23),
        (1.9, 2.6, 0.0, 0.90, 13, 29),
        (0.2, -2.9, 0.0, 0.88, 12, 37),
    ]
    for fx, fy, fz, fr, nf, fseed in fern_sites:
        b.sculpted_fern_tuft((fx, fy, fz), radius=fr, fronds=nf, seed=fseed)

    # Wave 6B Tier-3 Frontier Ecological Survey Micro-Beacon bolted into foreground mossy granite boulder
    # Adds rugged planetary frontier storytelling while staying 100% inside the natural grove footprint!
    a = t3.Tier3Adapter(b, palette=ARD_TIER3_PALETTE)
    sx_b, sy_b, sz_b = -2.1, -1.8, 1.38
    t3.add_machined_anchor_flange(a, center=(sx_b, sy_b, sz_b), outer_r=0.28, inner_r=0.12, height=0.06, bolt_count=6)
    b.cylinder((sx_b, sy_b, sz_b + 0.52), 0.065, 0.96, "ard_titanium_forged", segs=14, bucket="smooth")
    t3.add_cable_gland_junction_box(a, center=(sx_b, sy_b - 0.10, sz_b + 0.42), width=0.28, height=0.22, depth=0.10)
    t3.add_keypad_access_terminal(a, center=(sx_b + 0.10, sy_b, sz_b + 0.44), width=0.16, height=0.24, depth=0.055, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_cooling_fin_heatsink_block(a, center=(sx_b, sy_b + 0.10, sz_b + 0.46), width=0.26, depth=0.09, height=0.22, fin_count=6, rot=(0.0, 0.0, math.pi))
    t3.add_angled_louver_vent_grille(a, center=(sx_b - 0.10, sy_b, sz_b + 0.44), width=0.20, height=0.18, depth=0.06, blade_count=4, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_fresnel_strobe_beacon(a, center=(sx_b, sy_b, sz_b + 1.02), radius=0.075, height=0.18, emitter_mat="emi_green")
    t3.add_recessed_hex_bolt_plate(a, center=(sx_b + 0.55, sy_b - 0.35, 0.85), width=0.24, height=0.18, thick=0.022, rot=(math.pi * 0.25, 0.0, 0.0))
    t3.add_tie_down_d_ring_recess(a, center=(sx_b - 0.55, sy_b - 0.42, 0.78), size=0.22, depth=0.035, ring_r=0.07)
    t3.add_braided_hose_loom(
        a,
        p0=(sx_b, sy_b - 0.12, sz_b + 0.30), p1=(sx_b + 0.25, sy_b - 0.28, 1.25),
        p2=(sx_b + 0.45, sy_b - 0.36, 1.02), p3=(sx_b + 0.55, sy_b - 0.35, 0.86),
        radius=0.022, strands=2, n_clamps=2,
    )


# ---------------------------------------------------------------------------
# MODULE 9: `ard_field_supply_depot_16m` (~28k tris)
# ---------------------------------------------------------------------------
def build_ard_field_supply_depot_16m(b: ArdenBuilder) -> None:
    fp_bot = [(-8.8, -6.8), (8.8, -6.8), (8.8, 5.8), (-8.8, 5.8)]
    fp_top = [(-8.2, -6.2), (8.2, -6.2), (8.2, 5.2), (-8.2, 5.2)]
    b.tapered_prism(fp_bot, fp_top, -4.0, 0.0, mat="ard_concrete_moss", bucket="macro_conc")
    b.box((0.0, -5.6, 0.02), (10.4, 1.6, 0.05), "ard_slate_floor", bucket="macro_conc")
    b.box((0.0, -4.75, 0.01), (9.6, 0.45, 0.05), "mk_grate", bucket="raw")

    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 6.0, 0.2, 2.8), (3.8, 9.4, 5.6), cut=0.32, mat="ard_concrete_moss", bucket="macro_conc")
        b.add_panel_seam_grooves((sx * 6.0, -4.52, 0.0), 3.2, 0.09, [1.4, 2.8, 4.2], axis="Y")
        b.box((sx * 7.92, 0.4, 3.0), (0.14, 4.4, 2.4), "ard_titanium_dark", bucket="plate")
        for lz in (2.0, 2.33, 2.66, 3.0, 3.33, 3.66, 4.0):
            b.box((sx * 7.98, 0.4, lz), (0.18, 4.2, 0.08), "ard_titanium_forged", bucket="mech")
    b.chamfer_box((0.0, 3.8, 2.8), (8.6, 2.2, 5.6), cut=0.25, mat="ard_concrete_moss", bucket="macro_conc")
    b.box((0.0, 1.2, 2.5), (7.6, 4.6, 4.6), "ard_window_amber", bucket="raw")

    b.chamfer_box((0.0, -4.3, 4.95), (8.6, 0.95, 1.35), cut=0.16, mat="ard_titanium_forged", bucket="macro_ti")
    for sz_i in range(12):
        sz = 2.45 + sz_i * 0.20
        b.box((0.0, -4.15, sz), (7.6, 0.18, 0.14), "ard_titanium_forged", bucket="mech")
        b.box((0.0, -4.22, sz + 0.07), (7.6, 0.08, 0.06), "ard_titanium_dark", bucket="raw")
    b.atlas_quad((0.0, -4.80, 4.98), 4.4, 0.72, atlas="signage", region="hangar_bay_01", facing="-Y")
    b.box((0.0, -4.65, 4.35), (7.2, 0.14, 0.12), "ard_emissive_amber", bucket="raw")

    can_rings = []
    for xi in range(17):
        u = (xi / 16.0) * 2.0 - 1.0
        x = u * 8.9
        zl = 5.65 + 0.36 * (1.0 - u * u)
        can_rings.append([
            Vector((x, -6.9, zl + 0.12)),
            Vector((x, -2.0, zl + 0.68)),
            Vector((x, 5.2, zl + 0.45)),
            Vector((x, 5.8, zl - 0.14)),
            Vector((x, -6.2, zl - 0.16)),
        ])
    b.loft_rings(can_rings, mat="ard_titanium_roof", bucket="hull_subd", cap_start=True, cap_end=True)
    for sx in range(-11, 12):
        b.box((sx * 0.72, -5.5, 5.52), (0.28, 2.2, 0.07), "ard_cedar_soffit", bucket="mech")

    for rx in (-3.2, 0.0, +3.2):
        b.cylinder((rx, 2.2, 6.95), 0.78, 4.4, "ard_ceramic_warm", segs=28, bucket="smooth", rot=(math.pi * 0.5, 0, 0))
        for sy in (0.6, 1.6, 2.8, 3.8):
            b.ring((rx, sy, 6.95), 0.86, 0.76, 0.18, "ard_titanium_forged", segs=28, bucket="mech", rot=(math.pi * 0.5, 0, 0))
    # Exterior vertical armored power & fluid conduit manifold + roof solar-thermal collector louvers
    for py in (-2.4, -1.8, -1.2, -0.6):
        b.tube((-8.15, py, 0.0), (-8.15, py, 5.5), 0.11, "ard_accent_copper" if py in (-1.8, -0.6) else "ard_titanium_forged", segs=18)
        for bz in (1.2, 2.6, 4.0):
            b.chamfer_box((-8.10, py, bz), (0.34, 0.34, 0.24), cut=0.04, mat="ard_titanium_roof", bucket="mech")
    for li in range(18):
        lx = -6.8 + li * 0.80
        b.chamfer_box((lx, -3.2, 6.22), (0.16, 2.6, 0.36), cut=0.03, mat="ard_titanium_forged", bucket="mech", rot=(0, math.radians(22), 0))
    # Track M1: Dress blank rear concrete wall (+Y=4.92m) & plinth flanks w/ pilasters, louvers, pipes & rear service hatch!
    gdl.dress_blank_wall_quad(
        b,
        (-7.5, 4.92, 0.2), (+7.5, 4.92, 0.2),
        (+7.5, 4.92, 5.4), (-7.5, 4.92, 5.4),
        outward_hint=(0.0, 1.0, 0.0),
        pal=gdl.ARDEN_OUTPOST_PAL,
        add_buttresses=True, add_louvers=True, add_pipes=True,
        add_catwalk=False, add_ladder=False, add_hatch=True, add_floods=True,
        bay_width_target=6.0,
    )
    # Wave 5A Tier-3 Blast-Shutter Bay Surround, Apron Tie-Downs, Side HVAC Louvers & Conduit Manifolds
    a = t3.Tier3Adapter(b, palette=ARD_TIER3_PALETTE)
    t3.add_sliding_door_track_and_seal(a, center=(0.0, -4.32, 4.38), length=8.1, track_w=0.22, track_h=0.12, is_overhead=True)
    t3.add_grated_trench_frame(a, center=(0.0, -4.75, 0.02), length=7.8, width=0.52, depth=0.045, bar_pitch=0.075)
    for sx in (-1.0, 1.0):
        # Eye-level security access, breaker & junction controls flanking the shutter mouth
        if sx > 0:
            t3.add_keypad_access_terminal(a, center=(4.55, -4.55, 1.42), width=0.22, height=0.34, depth=0.07)
            t3.add_cable_gland_junction_box(a, center=(5.25, -4.55, 1.38), width=0.34, height=0.26, depth=0.12)
        else:
            t3.add_industrial_toggle_breaker_panel(a, center=(-4.75, -4.55, 1.48), width=0.44, height=0.32, depth=0.06)
            t3.add_compression_latch_handle(a, center=(-4.25, -4.55, 1.15), width=0.18, height=0.26, depth=0.048)
        t3.add_fresnel_strobe_beacon(a, center=(sx * 4.25, -4.55, 4.48), radius=0.10, height=0.24, emitter_mat="emi_amber")
        t3.add_recessed_hex_bolt_plate(a, center=(sx * 6.0, -4.56, 0.72), width=0.52, height=0.36, thick=0.026, rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_rivet_seam_strip(a, p0=(sx * 4.35, -4.56, 0.35), p1=(sx * 4.35, -4.56, 5.15), width=0.09, pitch=0.32, up=(0.0, -1.0, 0.0))
        t3.add_gusset_bracket_rib(a, center=(sx * 5.8, -4.58, 4.95), length=0.68, height=0.58, thick=0.06, rot=(0.0, 0.0, -math.pi * 0.5))
        t3.add_tie_down_d_ring_recess(a, center=(sx * 4.4, -5.55, 0.03), size=0.30, depth=0.04, ring_r=0.085)
        # Side flank Tier-3 louvered HVAC intake grilles & cooling fin blocks
        t3.add_angled_louver_vent_grille(
            a, center=(sx * 7.98, 0.4, 3.0), width=3.8, height=1.85, depth=0.14, blade_count=7,
            rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
        )
        t3.add_cooling_fin_heatsink_block(
            a, center=(sx * 7.98, 3.6, 2.2), width=1.15, depth=0.22, height=0.72, fin_count=12,
            rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
        )
    # -X exterior pressurized conduit valve & elbow manifold + braided hose loom
    t3.add_flanged_pipe_elbow_manifold(a, center=(-8.15, -1.8, 1.35), pipe_r=0.12, bend_r=0.28, rot=(0.0, 0.0, math.pi))
    t3.add_rotary_handwheel_valve(a, center=(-8.32, -1.2, 1.48), radius=0.18, rot=(0.0, -math.pi * 0.5, 0.0))
    t3.add_braided_hose_loom(
        a, p0=(-8.15, -2.4, 2.2), p1=(-8.38, -1.9, 2.6), p2=(-8.38, -1.1, 2.6), p3=(-8.15, -0.6, 2.2),
        radius=0.042, strands=2, n_clamps=3,
    )
    for rx in (-3.2, 0.0, +3.2):
        t3.add_machined_anchor_flange(a, center=(rx, 0.0, 6.95), outer_r=0.62, inner_r=0.36, height=0.12, bolt_count=8, rot=(math.pi * 0.5, 0.0, 0.0))


# ---------------------------------------------------------------------------
# MODULE 10: `ard_cantilever_biolab_interior_24m` (~76k tris!)
# Soaring 24m x 14m x 7m navigable Cantilevered Xenobotany & Observatory Interior!
# ---------------------------------------------------------------------------
def build_ard_cantilever_biolab_interior_24m(b: ArdenBuilder) -> None:
    W, D, H = 24.0, 14.0, 7.0

    # 1. Polished Dark-Slate & Warm-Stone Architectural Floor w/ Grated Channels & Dais
    b.box((0.0, 0.0, -0.25), (W + 0.6, D + 0.6, 0.50), "ard_slate_floor", bucket="macro_conc")
    b.box((0.0, -4.8, 0.008), (22.0, 0.52, 0.03), "mk_grate", bucket="raw")
    for gx in (-7.2, 0.0, +7.2):
        b.box((gx, 0.8, 0.008), (0.48, 10.6, 0.03), "mk_grate", bucket="raw")
    b.chamfer_box((-3.2, -0.8, 0.16), (9.2, 6.6, 0.32), cut=0.45, mat="ard_ceramic_warm", bucket="macro_conc")
    b.chamfer_box((-3.2, -0.8, 0.33), (8.7, 6.1, 0.04), cut=0.42, mat="ard_slate_floor", bucket="plate")
    b.box((-3.2, -4.12, 0.06), (8.2, 0.06, 0.06), "ard_emissive_amber", bucket="raw")

    # 2. Rear Architectural Wall (+Y = +7.0m) w/ Ceramic Panels, Cedar Slats & Command Data Wall
    b.box((0.0, 7.25, H * 0.5), (W + 0.6, 0.50, H + 0.4), "ard_concrete_moss", bucket="macro_conc")
    b.add_panel_seam_grooves((0.0, 6.98, 0.0), W - 0.6, 0.09, [1.4, 2.8, 4.2, 5.6], axis="Y")
    for px in (-8.4, 0.0, +8.4):
        b.chamfer_box((px, 6.86, 3.4), (5.8, 0.24, 5.6), cut=0.14, mat="ard_ceramic_warm", bucket="plate")
    for sx in range(-10, 11):
        if abs(sx) in (3, 4, 5):
            b.box((sx * 0.95, 6.88, 3.4), (0.24, 0.22, 5.8), "ard_cedar_soffit", bucket="mech")
    b.chamfer_box((0.0, 6.72, 3.4), (6.4, 0.32, 2.55), cut=0.10, mat="ard_titanium_forged", bucket="mech")
    b.atlas_quad((-1.95, 6.54, 3.4), 1.85, 1.95, atlas="ui", region="hydroponic", facing="-Y")
    b.atlas_quad((0.0, 6.54, 3.4), 1.95, 1.95, atlas="ui", region="nav_starchart", facing="-Y")
    b.atlas_quad((+1.95, 6.54, 3.4), 1.85, 1.95, atlas="ui", region="flight_departures", facing="-Y")

    for sx in (-1.0, 1.0):
        b.box((sx * 12.25, 3.2, H * 0.5), (0.50, 8.0, H + 0.4), "ard_concrete_moss", bucket="macro_conc")
        b.add_panel_seam_grooves((sx * 11.98, 3.2, 0.0), 7.6, 0.09, [1.4, 2.8, 4.2, 5.6], axis="X")
        # Wave 5A Zero-Glass Recessed Armored Viewport Bay on forward +/-X flanks (replaces ard_glass_clear!)
        _ard_armored_viewport_bay(
            b, (sx * 12.02, -4.0, H * 0.5), 5.8, H - 0.5,
            rot=(0.0, 0.0, -math.pi * 0.5 if sx > 0 else math.pi * 0.5),
            n_bays=3, add_louvers=True, add_bolts=True,
        )
        b.box((sx * 12.02, -4.0, H * 0.5), (0.22, 0.16, H), "ard_titanium_forged", bucket="mech")
        b.chamfer_box((sx * 11.92, 3.2, 4.4), (0.18, 3.6, 0.72), cut=0.04, mat="ard_titanium_forged", bucket="mech")
        b.atlas_quad((sx * 11.81, 3.2, 4.4), 3.2, 0.54, atlas="signage", region="hydro_dome_a" if sx > 0 else "sector_07_transit", facing="-X" if sx > 0 else "+X")

    # 3. SOARING SWEPT CURVED BRUSHED-TITANIUM & WARM-CEDAR STRUCTURAL ROOF RIBS
    roof_pts_y = [7.4, 4.5, 1.0, -2.5, -5.8, -8.2]
    roof_pts_z = [5.95, 6.45, 6.85, 7.05, 7.12, 6.95]
    r_rings = []
    for xi in (-12.6, 12.6):
        ring = [Vector((xi, y, z)) for y, z in zip(roof_pts_y, roof_pts_z)]
        ring += [Vector((xi, y, z + 0.48)) for y, z in reversed(list(zip(roof_pts_y, roof_pts_z)))]
        r_rings.append(ring)
    b.loft_rings(r_rings, mat="ard_titanium_roof", bucket="macro_ti", cap_start=True, cap_end=True)

    for rx in (-10.8, -7.2, -3.6, 0.0, 3.6, 7.2, 10.8):
        rib_curve = [
            Vector((rx, 6.95, 0.0)), Vector((rx, 6.95, 5.45)),
            Vector((rx, 4.5, 6.25)), Vector((rx, 1.0, 6.68)),
            Vector((rx, -2.5, 6.88)), Vector((rx, -5.8, 6.94)),
            Vector((rx, -7.8, 6.72)),
        ]
        b.sweep_rect_profile(rib_curve, width=0.38, height=0.46, mat="ard_titanium_roof", bucket="macro_ti", taper_ends=0.85)
        b.beam((rx, 4.4, 6.02), (rx, -5.4, 6.70), 0.07, 0.06, "ard_emissive_amber", bucket="raw")

    for ci in range(22):
        cy = 6.4 - ci * 0.62
        cz = 6.08 + 0.90 * math.sin(max(0.0, min(1.0, (6.5 - cy) / 13.5)) * math.pi * 0.68)
        b.box((0.0, cy, cz), (23.6, 0.22, 0.12), "ard_cedar_soffit", bucket="mech")

    # 4. FLOOR-TO-CEILING CANTED OPEN-MULLION OBSERVATORY FRAME (-Y = -7.1m — ZERO translucent glass!)
    #    Uses solid closed-manifold mullions, armored sill/head transom, upper louver sun-baffles & warm cove!
    for mx in (-10.8, -7.2, -3.6, 0.0, 3.6, 7.2, 10.8):
        b.beam((mx, -6.72, 0.0), (mx, -7.62, 6.88), 0.16, 0.28, "ard_titanium_forged", bucket="mech")
    b.chamfer_box((0.0, -7.45, 5.85), (23.4, 0.26, 0.18), cut=0.04, mat="ard_titanium_forged", bucket="mech")
    b.box((0.0, -7.36, 5.72), (22.6, 0.08, 0.06), "ard_emissive_amber", bucket="raw")
    b.chamfer_box((0.0, -6.55, 0.21), (23.6, 0.72, 0.42), cut=0.06, mat="ard_titanium_forged", bucket="macro_ti")
    b.box((0.0, -6.55, 0.43), (23.2, 0.36, 0.04), "mk_grate", bucket="raw")

    # 5. FIVE TOWERING OPEN-CAGE STASIS XENOBOTANICAL SPECIMEN VESSELS (ZERO glass — 100% Nanite opaque!)
    a = t3.Tier3Adapter(b, palette=ARD_TIER3_PALETTE)
    tank_sites = [
        (6.4, -1.2, 0.0),   # Left-foreground hero glowing cylinder framing panoramic view!
        (8.8,  1.6, 0.0),   # Left-midground cylinder
        (8.6,  4.4, 0.0),   # Rear-left alcove cylinder
        (-6.6, -4.4, 0.0),  # Right-midground hero glowing cylinder right beside the window & desk!
        (-9.4, 1.4, 0.0),   # Right flank cylinder
    ]
    for ti, (tx, ty, tz) in enumerate(tank_sites):
        b.cylinder((tx, ty, tz + 0.48), 0.88, 0.96, "ard_titanium_forged", segs=36, bucket="macro_ti")
        b.ring((tx, ty, tz + 0.98), 0.92, 0.72, 0.16, "ard_titanium_roof", segs=36, bucket="mech")
        b.cylinder((tx, ty, tz + 1.06), 0.72, 0.12, "ard_emissive_bio_teal", segs=36, bucket="raw")
        b.ring((tx, ty, tz + 3.72), 0.78, 0.64, 0.16, "ard_emissive_bio_teal", segs=36, bucket="raw")
        # Open-cage machined titanium stasis containment rings (replaces ard_glass_clear cylinder!)
        for rz_s in (1.58, 2.38, 3.18):
            b.ring((tx, ty, tz + rz_s), 0.82, 0.76, 0.075, "ard_titanium_roof", segs=32, bucket="mech")
            b.ring((tx, ty, tz + rz_s), 0.77, 0.73, 0.035, "ard_emissive_bio_teal", segs=32, bucket="raw")
        # Central glowing nutrient bubbles/core stem + lush xenobotanical fern tiers inside vessel!
        b.cylinder((tx, ty, tz + 2.38), 0.09, 2.58, "ard_emissive_bio_teal", segs=16, bucket="raw")
        b.sculpted_fern_tuft((tx, ty, tz + 1.12), radius=0.62, fronds=16, seed=301 + ti * 17)
        b.sculpted_fern_tuft((tx, ty, tz + 1.98), radius=0.50, fronds=14, seed=401 + ti * 19)
        b.sculpted_fern_tuft((tx, ty, tz + 2.78), radius=0.38, fronds=12, seed=501 + ti * 23)
        b.cylinder((tx, ty, tz + 4.02), 0.90, 0.56, "ard_titanium_forged", segs=36, bucket="macro_ti")
        b.cylinder((tx, ty, tz + 5.25), 0.24, 2.0, "ard_titanium_roof", segs=20, bucket="smooth")
        for ri in range(4):
            ra = 2.0 * math.pi * ri / 4.0 + 0.35
            b.tube((tx + math.cos(ra) * 0.84, ty + math.sin(ra) * 0.84, tz + 0.96),
                   (tx + math.cos(ra) * 0.84, ty + math.sin(ra) * 0.84, tz + 3.82),
                   0.042, "ard_titanium_roof", segs=14)
        # Wave 5A Tier-3 nutrient valve, base anchor flange & braided feeder loom on each specimen pod
        t3.add_machined_anchor_flange(a, center=(tx, ty, tz + 0.01), outer_r=0.96, inner_r=0.84, height=0.08, bolt_count=12)
        t3.add_rotary_handwheel_valve(a, center=(tx, ty - 0.92, tz + 0.56), radius=0.14, rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_braided_hose_loom(
            a, p0=(tx + 0.85, ty, tz + 0.72), p1=(tx + 1.05, ty - 0.15, tz + 0.45),
            p2=(tx + 1.05, ty - 0.25, tz + 0.15), p3=(tx + 0.86, ty - 0.30, tz + 0.04),
            radius=0.025, strands=2, n_clamps=2,
        )

    # 6. EXECUTIVE XENOBOTANY RESEARCH DESK ON COMMAND DAIS (`BIO-05` / `MET-10` / `NAV-01` screens!)
    dx, dy, dz = -3.0, -1.2, 0.34
    b.chamfer_box((dx, dy, dz + 0.42), (4.6, 1.55, 0.78), cut=0.16, mat="ard_ceramic_warm", bucket="macro_ti")
    b.chamfer_box((dx, dy, dz + 0.82), (4.85, 1.72, 0.11), cut=0.14, mat="ard_cedar_soffit", bucket="plate")
    b.box((dx, dy + 0.78, dz + 0.20), (4.1, 0.08, 0.08), "ard_emissive_amber", bucket="raw")
    for si, (ox, yaw_d, tile) in enumerate(((-1.35, -14.0, "hydroponic"), (0.0, 0.0, "weather_atmo"), (+1.35, 14.0, "nav_starchart"))):
        b.push_xform(Matrix.Translation(Vector((dx + ox, dy - 0.15, dz + 1.24))) @ Matrix.Rotation(math.radians(yaw_d), 4, "Z"))
        b.chamfer_box((0.0, 0.0, 0.0), (1.18, 0.06, 0.72), cut=0.03, mat="ard_titanium_forged", bucket="mech")
        # Dual-sided crisp UI screens (visible both from rear camera +Y and from front -Y!)
        b.atlas_quad((0.0, +0.038, 0.0), 1.08, 0.62, atlas="ui", region=tile, facing="+Y")
        b.atlas_quad((0.0, -0.038, 0.0), 1.08, 0.62, atlas="ui", region=tile, facing="-Y")
        b.cylinder((0.0, 0.0, -0.38), 0.055, 0.24, "ard_titanium_roof", segs=12, bucket="smooth")
        b.pop_xform()
    # Wave 5A Tier-3 Executive Desk Drawers, Cantilever Legs & Telemetry Breaker Console
    for ox in (-1.55, +1.55):
        t3.add_recessed_drawer_pull_front(a, center=(dx + ox, dy - 0.78, dz + 0.56), width=0.68, height=0.22, thick=0.03)
        t3.add_cantilever_desk_leg_frame(a, center=(dx + ox * 1.38, dy, dz), depth=1.25, height=0.76, width=0.08, foot_len=1.15)
    t3.add_industrial_toggle_breaker_panel(a, center=(dx, dy - 0.79, dz + 0.56), width=0.52, height=0.26, depth=0.05)

    # 7. GNARLED SCULPTED INDOOR BONSAI CENTERPIECE IN RECESSED BASALT-AND-CEDAR ATRIUM PLANTER!
    bx, by = 4.2, -3.4
    b.ring((bx, by, 0.34), 2.15, 1.68, 0.68, "ard_concrete_moss", segs=32, bucket="macro_conc")
    b.ring((bx, by, 0.70), 2.18, 1.72, 0.08, "ard_cedar_soffit", segs=32, bucket="plate")
    b.cylinder((bx, by, 0.48), 1.68, 0.22, "mkf_soil_mulch", segs=32, bucket="smooth")
    b.ring((bx, by, 0.60), 1.72, 1.62, 0.06, "ard_emissive_amber", segs=32, bucket="raw")
    b.sculpted_boulder((bx - 0.65, by - 0.45, 0.68), (0.62, 0.48, 0.34), seed=88, subdiv=3)
    b.sculpted_boulder((bx + 0.55, by + 0.42, 0.64), (0.50, 0.42, 0.28), seed=94, subdiv=3)
    b.sculpted_fern_tuft((bx + 0.68, by - 0.55, 0.58), radius=0.65, fronds=10, seed=61)
    b.sculpted_fern_tuft((bx - 0.75, by + 0.52, 0.58), radius=0.58, fronds=9, seed=67)
    b.sculpted_gnarled_bonsai((bx, by, 0.56), height=3.85, seed=99)

    # 8. Warm Matte `canvas_tarp` Curved Lounge Seating Corner (Right-Foreground, X = -7.8, Y = -3.4)
    lx, ly = -7.8, -3.4
    b.chamfer_box((lx, ly, 0.28), (3.4, 1.10, 0.46), cut=0.08, mat="ard_cedar_soffit", bucket="plate", rot=(0, 0, math.radians(-26)))
    b.chamfer_box((lx, ly, 0.56), (3.25, 0.98, 0.22), cut=0.06, mat="mk_upholstery", bucket="smooth", rot=(0, 0, math.radians(-26)))
    b.chamfer_box((lx - 0.16, ly + 0.36, 0.88), (3.25, 0.28, 0.58), cut=0.06, mat="mk_upholstery", bucket="smooth", rot=(0, 0, math.radians(-26)))
    b.chamfer_box((lx + 0.75, ly - 1.35, 0.42), (1.75, 0.95, 0.10), cut=0.08, mat="ard_slate_floor", bucket="plate", rot=(0, 0, math.radians(-26)))
    b.chamfer_box((lx + 0.75, ly - 1.35, 0.20), (1.15, 0.55, 0.36), cut=0.06, mat="ard_titanium_forged", bucket="mech", rot=(0, 0, math.radians(-26)))
    # Wave 5A Tier-3 Tufted Bolster Cushions, Rear Command Wall Hardware & Panoramic Sun-Baffle Louvers
    for cx_l in (-0.95, 0.0, +0.95):
        ang_l = math.radians(-26.0)
        t3.add_tufted_bolster_cushion(
            a, center=(lx + math.cos(ang_l) * cx_l, ly + math.sin(ang_l) * cx_l, 0.68),
            width=0.88, depth=0.62, thick=0.10, rot=(0.0, 0.0, ang_l),
        )
    for lx_bay in (-9.0, -5.4, -1.8, +1.8, +5.4, +9.0):
        t3.add_angled_louver_vent_grille(
            a, center=(lx_bay, -7.42, 6.28), width=3.1, height=0.68, depth=0.18, blade_count=5, angle_deg=26.0,
        )
    for gx in (-7.2, 0.0, +7.2):
        t3.add_grated_trench_frame(a, center=(gx, 1.2, 0.015), length=4.2, width=0.52, depth=0.04, bar_pitch=0.08, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_keypad_access_terminal(a, center=(-3.8, 6.72, 1.48), width=0.22, height=0.34, depth=0.07)
    t3.add_cable_gland_junction_box(a, center=(+3.8, 6.72, 1.42), width=0.34, height=0.26, depth=0.12)
    t3.add_recessed_mfd_bezel_screen(a, center=(-8.4, 6.72, 1.72), width=1.15, height=0.72, tile="hydroponic")
    t3.add_recessed_mfd_bezel_screen(a, center=(+8.4, 6.72, 1.72), width=1.15, height=0.72, tile="weather_atmo")


# ===========================================================================
# 5. Auxiliary Forest Scatter Meshes (Individual Varied Pines, Boulders & Ferns)
# ===========================================================================
def build_scatter_forest_cache(mats: dict[str, bpy.types.Material]) -> dict[str, bpy.types.Mesh]:
    scatter: dict[str, bpy.types.Mesh] = {}
    tree_specs = [
        ("ard_pine_tall_a", 18.0, 3.8, 0.38, 16, 101),
        ("ard_pine_tall_b", 15.6, 3.4, 0.34, 14, 211),
        ("ard_pine_mid_a",  12.6, 2.9, 0.28, 13, 307),
        ("ard_pine_young",   9.2, 2.3, 0.22, 10, 409),
    ]
    for tid, h, cr, tr, wh, sd in tree_specs:
        b = ArdenBuilder(tid)
        b.sculpted_conifer_tree((0.0, 0.0, -0.35), height=h, crown_radius=cr, trunk_r=tr, whorls=wh, seed=sd, dense=False)
        scatter[tid] = b.finish(mats)

    for bi, (bid, rads, sd) in enumerate((
        ("ard_boulder_large", (2.8, 2.1, 1.55), 55),
        ("ard_boulder_med",   (1.6, 1.3, 1.05), 83),
    )):
        b = ArdenBuilder(bid)
        b.sculpted_boulder((0.0, 0.0, 0.2), rads, seed=sd, subdiv=3)
        if bi == 0:
            b.sculpted_fern_tuft((1.8, -1.1, -0.3), radius=1.0, fronds=10, seed=sd + 3)
        scatter[bid] = b.finish(mats)

    bf = ArdenBuilder("ard_fern_patch")
    bf.sculpted_fern_tuft((0.0, 0.0, 0.0), radius=1.05, fronds=12, seed=71)
    bf.sculpted_fern_tuft((0.75, 0.45, 0.0), radius=0.82, fronds=10, seed=79)
    scatter["ard_fern_patch"] = bf.finish(mats)
    return scatter


# ===========================================================================
# 6. Canonical 10-Module Arden Outpost Catalog, Cache Builder & GLB Exporter
# ===========================================================================
ARDEN_CATALOG: list[dict[str, Any]] = [
    {"id": "ard_cantilever_research_pavilion_32m", "builder": build_ard_cantilever_research_pavilion_32m, "desc": "32m sweeping cantilevered concrete & brushed-titanium river-gorge research pavilion"},
    {"id": "ard_botanical_conservatory_dome_18m",  "builder": build_ard_botanical_conservatory_dome_18m,  "desc": "18m asymmetric ribbed glass-and-titanium terraced xenobotany conservatory dome"},
    {"id": "ard_cliff_starport_apron_28m",         "builder": build_ard_cliff_starport_apron_28m,         "desc": "28m mossy concrete & haunch-truss cliff landing pad (PAD 01 octagonal reticle, ZERO H)"},
    {"id": "ard_atmo_sensor_spire_34m",            "builder": build_ard_atmo_sensor_spire_34m,            "desc": "34m tapered brushed-titanium & ceramic atmospheric/ecological monitoring spire"},
    {"id": "ard_river_suspension_walkway_24m",     "builder": build_ard_river_suspension_walkway_24m,     "desc": "24m sweeping parabolic titanium-arch & warm-cedar-deck river gorge suspension bridge"},
    {"id": "ard_crew_habitat_terrace_18m",         "builder": build_ard_crew_habitat_terrace_18m,         "desc": "18m 2-storey hillside eco-crew habitat shell w/ sweeping aerodynamic wing-roof"},
    {"id": "ard_hydro_generator_weir_20m",         "builder": build_ard_hydro_generator_weir_20m,         "desc": "20m brutalist concrete & titanium micro-hydro river turbine dam w/ cyan conduits"},
    {"id": "ard_forest_conifer_hero_cluster",      "builder": build_ard_forest_conifer_hero_cluster,      "desc": "Layered multi-tier sculpted boreal conifer pines (3 heights) + mossy boulders + sword ferns"},
    {"id": "ard_field_supply_depot_16m",           "builder": build_ard_field_supply_depot_16m,           "desc": "16m unified armored field logistics & equipment bay w/ corrugated shutter & rain canopy"},
    {"id": "ard_cantilever_biolab_interior_24m",   "builder": build_ard_cantilever_biolab_interior_24m,   "desc": "24m x 14m x 7m navigable cantilevered xenobotany & observatory interior w/ specimen tanks"},
]


def build_arden_kit_cache(
    mats: dict[str, bpy.types.Material],
    *,
    part_ids: list[str] | None = None,
    export_dir: str | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, Any]]:
    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    wanted = set(part_ids) if part_ids is not None else None
    specs = [s for s in ARDEN_CATALOG if wanted is None or s["id"] in wanted]
    cache: dict[str, bpy.types.Mesh] = {}
    manifest_mods: list[dict[str, Any]] = []
    total_tris = 0
    t_all = time.time()

    for idx, spec in enumerate(specs, 1):
        mid = spec["id"]
        t0 = time.time()
        b = ArdenBuilder(mid)
        spec["builder"](b)
        mesh = b.finish(mats)
        cache[mid] = mesh

        tris = mk._mesh_tri_count(mesh)
        verts = len(mesh.vertices)
        bmin, bmax = mk._mesh_bounds(mesh)
        size = [round(bmax[i] - bmin[i], 3) for i in range(3)]
        slot_keys = json.loads(mesh.get("mk_slot_keys", "[]"))
        total_tris += tris

        if export_dir:
            tmp = bpy.data.objects.new(mid, mesh)
            bpy.context.scene.collection.objects.link(tmp)
            export_glb(tmp, os.path.join(export_dir, f"{mid}.glb"))
            bpy.data.objects.remove(tmp, do_unlink=True)

        dt = round(time.time() - t0, 2)
        manifest_mods.append({
            "index": idx,
            "id": mid,
            "desc": spec["desc"],
            "tris": tris,
            "verts": verts,
            "bounds_min": [round(v, 3) for v in bmin],
            "bounds_max": [round(v, 3) for v in bmax],
            "size_m": size,
            "materials": slot_keys,
            "glb": f"{mid}.glb" if export_dir else None,
            "build_s": dt,
        })
        if verbose:
            print(
                f"[arden_outpost_v1_kit] ({idx:02d}/10) {mid:38s} | "
                f"{tris:7,d} tris | {size[0]:5.1f}x{size[1]:5.1f}x{size[2]:5.1f}m | {dt:4.2f}s",
                flush=True,
            )

    manifest: dict[str, Any] = {
        "kit": "arden_outpost_v1",
        "biome": "temperate_forest_river_gorge",
        "design_laws": "Docs/MODULAR_GRAMMAR.md (5 Permanent Manmade Design Laws)",
        "module_count": len(manifest_mods),
        "total_unique_tris": total_tris,
        "build_elapsed_s": round(time.time() - t_all, 2),
        "modules": manifest_mods,
    }
    if export_dir:
        mpath = os.path.join(OUT_DIR := export_dir, "arden_outpost_v1_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[arden_outpost_v1_kit] Manifest written: {mpath} "
                f"({len(manifest_mods)} modules, {total_tris:,d} unique tris in {manifest['build_elapsed_s']}s)",
                flush=True,
            )
    return cache, manifest


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = build_arden_palette("morning")
    build_arden_kit_cache(mats, export_dir=ARD_OUT_DIR, verbose=True)


if __name__ == "__main__":
    main()

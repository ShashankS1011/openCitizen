#!/usr/bin/env python3
"""SpaceGame Walkable Multi-Room Outpost Interior Kit — Military Base (`outpost_interior_military_kit.py`).

Builds and exports 18 cohesive, Nanite-tier, dual-scale scanned-PBR modular military base
interior rooms, armored corridors, 2-story stairwells/lifts, tactical command center,
hangar control gallery, 2-story fusion reactor core, barracks, armory, medbay, mess hall,
watchtower observatory, comms vault, security brig, hangar mech bay & bulkhead cap into:
    `SourceAssets/generated/loc_kit/outpost_interior_military_kit/` (`oim_*`)

Also provides the shared `OutpostInteriorBuilder` CAD engine & world-aligned scanned PBR
shader utilities reused cleanly by `outpost_interior_industrial_kit.py` (`oii_*`, 14 parts)
and `outpost_interior_frontier_kit.py` (`oif_*`, 12 parts).

All 7 Permanent Manmade Design Laws (`Docs/MODULAR_GRAMMAR.md`) enforced 100%:
  - 100% world-aligned dual-scale CC0 scanned PBR (`SourceAssets/pbr_library/`) + panel seams
  - Strict assertion `assert base_id != "dark_metal"` (zero diamond-plate tread bleed!)
  - Embedded GLB multi-materials via `geom.export_glb()` (zero texture bloat / zero UE5 slot collapse)
  - Real open doorways (`>= 2.6 m` wide × `2.8 m` tall; standard `2.8 × 2.9 m`), `WALL_T = 0.32 m`
  - Walkable multi-floor L-stairwells (`2.0 m` wide, `32°` pitch, `>= 2.6 m` headroom)
  - Native `cutaway_roof=True` mode on every single module for crisp architectural floorplan cutaways
  - Direct BMVert-safe cross-kitbashing across ALL 5 Tier-1 micro_kit libraries (`mk`, `mkh`, `mkl`, `mkf`, `mkv2`)!

Usage (ALWAYS run on live AWS NVIDIA L4 GPU — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/outpost_interior_military_kit.py \\
      --sync-out SourceAssets/generated/loc_kit/outpost_interior_military_kit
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
from mathutils import Matrix, Vector  # noqa: E402

from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import micro_kit_hangar_armory as mkh  # noqa: E402
from loc_kit import micro_kit_living_civic as mkl  # noqa: E402
from loc_kit import micro_kit_variants as mkv  # noqa: E402
from loc_kit import micro_kit_variants_wave2 as mkv2  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

OIM_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "outpost_interior_military_kit")
OIM_UE_FOLDER = "/Game/Art/Modular/OutpostInteriorMilitaryKit"

FLOOR_H = 4.0       # Exact universal outpost floor-to-floor height (m)
WALL_T = 0.32       # >= 0.28 m Lumen light-leak-proof bulkhead wall thickness (m)
DOOR_W = 2.80       # Standard military/industrial interior doorway clear width (m)
DOOR_H = 2.90       # Standard military/industrial interior doorway clear height (m)

# ---------------------------------------------------------------------------
# Shared Bevel & SubD Buckets + Superset Distinct Material Slots
# ---------------------------------------------------------------------------
OI_BUCKETS: dict[str, tuple[float, int, float, int]] = {
    **mkl.LIVING_CIVIC_BUCKETS,
    **mkf.FRONTIER_BUCKETS,
    "mega":     (0.11,  2, 26.0, 0),  # Thick foundation decks, monolithic rock ribs, heavy plinths
    "monolith": (0.055, 2, 26.0, 0),  # Interior bulkhead walls, slabs, armored headers
    "struct":   (0.028, 2, 26.0, 0),  # Structural ribs, girders, stringers, stair framing, door frames
}

OIM_EXTRA_SLOTS: list[str] = [
    # Military Armored Interior Palette
    "oi_mil_wall_slate",       # Satin armored slate-grey composite bulkhead wall (`concrete_brutalist`)
    "oi_mil_wall_upper",       # Lighter cool tactical grey-white upper bulkhead panels (`interior_plaster`)
    "oi_mil_armor_rib",        # Forged dark gunmetal structural ribs & blast frames (`brushed_titanium`)
    "oi_mil_olive_trim",       # Matte tactical military olive-drab dado & door trim (`painted_steel`)
    "oi_mil_deck_floor",       # Heavy poured dark basalt-steel interior deck floor (`concrete_brutalist`)
    "oi_mil_deck_walk",        # Recessed lighter slate center walkway tile (`sandstone_block`)
    "oi_mil_grate_floor",      # Perforated steel floor grate & catwalk (`rusty_grate` ONLY on grates!)
    "oi_mil_brass_coil",       # Copper/brass fusion reactor toroidal coils & busbars (`brushed_titanium`)
    "oi_mil_med_ceramic",      # Bright hygienic military medbay white-grey wall panels (`interior_plaster`)
    "oi_mil_med_teal",         # Clean triage teal accent dado (`painted_steel`)
    "oi_mil_dark_recess",      # Deep matte shadowed recess backing behind seams/ducts
    "oi_mil_hazard_stripe",    # High-contrast military caution yellow trim (`painted_steel`)
    "oi_mil_bunk_fabric",      # Tactical slate-olive bunk mattress/upholstery (`canvas_tarp`)
    # Glass & Holographic / Force-Field Surfaces
    "oi_glass_armored",        # Crystal-clear shadow-transparent armored observation glass
    "oi_holo_cyan",            # Translucent holographic orbital war-table & force-field projection
    "oi_holo_amber",           # Translucent tactical amber target/threat holographic overlay
    # Dedicated Practical Interior Emissives
    "oi_emi_cyan",             # Crisp tactical ops / holo / reactor plasma cyan glow
    "oi_emi_amber",            # Warm military corridor / alert / deck beacon amber glow
    "oi_emi_warm",             # Comfortable 3200K barracks / mess hall / sconce white-warm glow
    "oi_emi_cool",             # Clean clinical 5200K ceiling light strip / medbay glow
    "oi_emi_red",              # Tactical alert / brig lock / hazard beacon red glow
    "oi_emi_green",            # Server vault / diagnostics nominal emerald LED glow
]

_BASE_MICRO_SLOTS: list[str] = list(
    dict.fromkeys(
        list(mk.MICRO_SLOTS)
        + list(mkh.EXTRA_HANGAR_SLOTS)
        + list(mkl.EXTRA_LIVING_CIVIC_SLOTS)
        + list(mkf.EXTRA_FRONTIER_SLOTS)
        + list(mkv.EXTRA_VARIANT_SLOTS)
    )
)

OIM_SLOTS: list[str] = list(dict.fromkeys(_BASE_MICRO_SLOTS + OIM_EXTRA_SLOTS))
OIM_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(OIM_SLOTS)}

# Wave 6D Rugged Military Garrison Tier-3 Semantic Palette (100% Opaque, 100% Valid UE 5.8 MI Mapped — ZERO glass!)
OIM_TIER3_PALETTE: dict[str, str] = {
    "hull": "oi_mil_wall_slate",
    "gunmetal": "oi_mil_armor_rib",
    "frame": "oi_mil_armor_rib",
    "dark": "oi_mil_dark_recess",
    "chrome": "mk_chrome",
    "brass": "oi_mil_brass_coil",
    "copper": "oi_mil_brass_coil",
    "rubber": "oi_mil_dark_recess",
    "fabric": "oi_mil_bunk_fabric",
    "wood": "oi_mil_olive_trim",
    "concrete": "oi_mil_deck_floor",
    "grate": "oi_mil_grate_floor",
    "ceramic": "oi_mil_wall_upper",
    "accent": "oi_mil_olive_trim",
    "accent_red": "mk_accent_red",
    "accent_blue": "oi_mil_med_teal",
    "hazard": "oi_mil_hazard_stripe",
    "emi_cyan": "oi_emi_cyan",
    "emi_amber": "oi_emi_amber",
    "emi_warm": "oi_emi_warm",
    "emi_red": "oi_emi_red",
    "emi_green": "oi_emi_green",
    "ui_screen": "mk_ui_screen",
    "signage": "mk_signage_plate",
}

# Automatic donor-part translucent glass/visor/bottle -> opaque Nanite-safe military slot remap
OIM_DONOR_GLASS_REMAP: dict[str, str] = {
    "mk_glass": "oi_mil_dark_recess",
    "mkv_luxury_glass": "oi_mil_dark_recess",
    "mkl_bio_glass": "oi_mil_dark_recess",
    "mkl_dark_glass": "oi_mil_dark_recess",
    "mkh_eva_visor_gold": "oi_mil_brass_coil",
    "oi_glass_armored": "oi_mil_dark_recess",
    "oii_glass_armored": "oi_mil_dark_recess",
    "mkf_bottle_amber": "oi_emi_amber",
    "mkf_bottle_green": "oi_emi_green",
    "oi_holo_cyan": "oi_emi_cyan",
    "oi_holo_amber": "oi_emi_amber",
}


# ---------------------------------------------------------------------------
# Shared World-Aligned Dual-Scale Scanned PBR Shader Builders (ZERO dark_metal!)
# ---------------------------------------------------------------------------
def make_world_pbr(
    name: str,
    base_id: str,
    *,
    tint: tuple[float, float, float],
    metallic: float = 0.0,
    rough_lo: float = 0.34,
    rough_hi: float = 0.76,
    scan_scale: float = 0.52,
    bump_strength: float = 0.68,
    panel_scale: float = 0.24,
    panel_seam_strength: float = 0.44,
    panel_var: float = 0.050,
    grime_amount: float = 0.22,
    coat_weight: float = 0.0,
    coat_rough: float = 0.28,
) -> bpy.types.Material:
    """World-space dual-scale scanned PBR shader with triplanar panel seams.
    Strictly forbids `dark_metal` (diamond-plate tread) bleed."""
    assert base_id != "dark_metal", "Permanent Law Violation: dark_metal diamond plate is banned!"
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
    out.location = (1760, 120)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1460, 120)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.48)
    if coat_weight > 1e-3:
        pbr._set_input_if_exists(bsdf, "Coat Weight", coat_weight)
        pbr._set_input_if_exists(bsdf, "Coat Roughness", coat_rough)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1600, -220)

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

    n_col = _scan_tex("col", "sRGB", (-1020, 500))
    n_ao = _scan_tex("ao", "Non-Color", (-1020, 220))
    n_rough = _scan_tex("rough", "Non-Color", (-1020, -60))
    n_nor = _scan_tex("nor_gl", "Non-Color", (-1020, -340))
    n_disp = _scan_tex("disp", "Non-Color", (-1020, -620))

    if n_col is not None:
        col_sock = n_col.outputs["Color"]
        if base_id == "brushed_titanium":
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.location = (-760, 520)
            hsv.inputs["Saturation"].default_value = 0.16
            hsv.inputs["Value"].default_value = 2.35
            nt.links.new(col_sock, hsv.inputs["Color"])
            col_sock = pbr._mix_rgba(nt, "MIX", 0.34, hsv.outputs["Color"], (0.76, 0.78, 0.80), loc=(-600, 520))
        elif base_id == "painted_steel":
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.location = (-760, 520)
            hsv.inputs["Saturation"].default_value = 0.22
            hsv.inputs["Value"].default_value = 1.60
            nt.links.new(col_sock, hsv.inputs["Color"])
            col_sock = pbr._mix_rgba(nt, "MIX", 0.65, col_sock, hsv.outputs["Color"], loc=(-600, 520))
        elif base_id == "corrugated_rust":
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.location = (-760, 520)
            hsv.inputs["Saturation"].default_value = 0.52
            hsv.inputs["Value"].default_value = 1.45
            nt.links.new(col_sock, hsv.inputs["Color"])
            col_sock = hsv.outputs["Color"]
        col_sock = pbr._mix_rgba(nt, "MULTIPLY", 1.0, col_sock, tint, loc=(-440, 500))
    else:
        col_sock = tint

    if n_ao is not None:
        col_sock = pbr._mix_rgba(nt, "MULTIPLY", 0.48, col_sock, n_ao.outputs["Color"], loc=(-280, 500))

    # Dual-scale macro breakup
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.location = (-800, 800)
    n_macro.inputs["Scale"].default_value = 0.08
    n_macro.inputs["Detail"].default_value = 6.0
    n_macro.inputs["Roughness"].default_value = 0.62
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    n_mid = nt.nodes.new("ShaderNodeTexNoise")
    n_mid.location = (-800, 980)
    n_mid.inputs["Scale"].default_value = 0.36
    n_mid.inputs["Detail"].default_value = 6.0
    n_mid.inputs["Roughness"].default_value = 0.66
    nt.links.new(geom.outputs["Position"], n_mid.inputs["Vector"])

    macro_f = pbr._mix_float(nt, 0.45, n_macro.outputs["Fac"], n_mid.outputs["Fac"], loc=(-580, 860))
    macro_tint = pbr._mix_rgba(
        nt, "MIX", macro_f,
        (0.86, 0.87, 0.86),
        (1.08, 1.07, 1.06),
        loc=(-380, 840), clamp_result=False,
    )
    col_sock = pbr._mix_rgba(nt, "MULTIPLY", 0.72, col_sock, macro_tint, loc=(-120, 520))

    # Triplanar panel expansion seam grid
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-1320, -1000)
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-1320, -1200)
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    panel_seam = None
    if panel_seam_strength > 1e-3 and panel_scale > 1e-4:
        comb_xz = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(sep_p.outputs["X"], comb_xz.inputs["X"])
        nt.links.new(sep_p.outputs["Z"], comb_xz.inputs["Y"])
        comb_yz = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(sep_p.outputs["Y"], comb_yz.inputs["X"])
        nt.links.new(sep_p.outputs["Z"], comb_yz.inputs["Y"])
        comb_xy = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(sep_p.outputs["X"], comb_xy.inputs["X"])
        nt.links.new(sep_p.outputs["Y"], comb_xy.inputs["Y"])

        def _brick(vec_sock):
            br = nt.nodes.new("ShaderNodeTexBrick")
            br.offset = 0.5
            br.offset_frequency = 2
            br.squash = 1.0
            br.inputs["Scale"].default_value = panel_scale
            br.inputs["Brick Width"].default_value = 1.45
            br.inputs["Row Height"].default_value = 0.85
            br.inputs["Mortar Size"].default_value = 0.012
            br.inputs["Mortar Smooth"].default_value = 0.14
            br.inputs["Color1"].default_value = (1.0 - panel_var, 1.0 - panel_var * 0.9, 1.0 - panel_var * 0.8, 1.0)
            br.inputs["Color2"].default_value = (1.0 + panel_var * 0.65, 1.0 + panel_var * 0.62, 1.0 + panel_var * 0.55, 1.0)
            br.inputs["Mortar"].default_value = (0.28, 0.30, 0.32, 1.0)
            nt.links.new(vec_sock, br.inputs["Vector"])
            return br

        br_xz = _brick(comb_xz.outputs["Vector"])
        br_yz = _brick(comb_yz.outputs["Vector"])
        br_xy = _brick(comb_xy.outputs["Vector"])

        abs_nx = pbr._math(nt, "ABSOLUTE", sep_n.outputs["X"])
        abs_ny = pbr._math(nt, "ABSOLUTE", sep_n.outputs["Y"])
        abs_nz = pbr._math(nt, "ABSOLUTE", sep_n.outputs["Z"])

        w_xy = pbr._map_range(nt, pbr._math(nt, "SUBTRACT", abs_nx, abs_ny), -0.18, 0.18, 0.0, 1.0, interp="SMOOTHSTEP")
        w_top = pbr._map_range(nt, abs_nz, 0.52, 0.78, 0.0, 1.0, interp="SMOOTHSTEP")

        w_col = pbr._mix_rgba(nt, "MIX", w_xy, br_xz.outputs["Color"], br_yz.outputs["Color"], clamp_result=False)
        p_col = pbr._mix_rgba(nt, "MIX", w_top, w_col, br_xy.outputs["Color"], clamp_result=False)
        w_seam = pbr._mix_float(nt, w_xy, br_xz.outputs["Fac"], br_yz.outputs["Fac"])
        panel_seam = pbr._mix_float(nt, w_top, w_seam, br_xy.outputs["Fac"])
        col_sock = pbr._mix_rgba(nt, "MULTIPLY", min(1.0, panel_seam_strength * 1.08), col_sock, p_col)

    r_base = n_rough.outputs["Color"] if n_rough is not None else 0.5 * (rough_lo + rough_hi)
    r_var = pbr._math(nt, "MULTIPLY", pbr._math(nt, "SUBTRACT", macro_f, 0.5), 0.20)
    r_comb = pbr._math(nt, "ADD", r_base, r_var)
    if panel_seam is not None:
        r_comb = pbr._mix_float(nt, pbr._math(nt, "MULTIPLY", panel_seam, panel_seam_strength, use_clamp=True), r_comb, 0.88)
    rough_sock = pbr._map_range(nt, r_comb, 0.10, 0.95, rough_lo, rough_hi, clamp=True)
    metal_sock = pbr._math(nt, "ADD", float(metallic), 0.0, use_clamp=True)

    normal_sock = None
    if n_nor is not None and bump_strength > 1e-4:
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = bump_strength * 0.78
        nt.links.new(n_nor.outputs["Color"], nmap.inputs["Color"])
        normal_sock = nmap.outputs["Normal"]
    if n_disp is not None and bump_strength > 1e-4:
        b1 = nt.nodes.new("ShaderNodeBump")
        b1.inputs["Strength"].default_value = bump_strength * 0.52
        b1.inputs["Distance"].default_value = 0.024
        nt.links.new(n_disp.outputs["Color"], b1.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, b1.inputs["Normal"])
        normal_sock = b1.outputs["Normal"]
    if panel_seam is not None:
        b2 = nt.nodes.new("ShaderNodeBump")
        b2.invert = True
        b2.inputs["Strength"].default_value = min(0.82, panel_seam_strength * 0.82)
        b2.inputs["Distance"].default_value = 0.026
        nt.links.new(panel_seam, b2.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, b2.inputs["Normal"])
        normal_sock = b2.outputs["Normal"]

    # Local AO crevice grime
    ao_node = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_node.samples = 8
    ao_node.only_local = True
    ao_node.inputs["Distance"].default_value = 1.8
    ao_cav = pbr._map_range(nt, pbr._math(nt, "SUBTRACT", 1.0, ao_node.outputs["AO"]), 0.08, 0.70, 0.0, 1.0)
    if grime_amount > 1e-3:
        g_fac = pbr._math(nt, "MULTIPLY", ao_cav, grime_amount, use_clamp=True)
        col_sock = pbr._mix_rgba(nt, "MIX", g_fac, col_sock, (0.08, 0.085, 0.09))
        rough_sock = pbr._mix_float(nt, g_fac, rough_sock, 0.88)

    nt.links.new(col_sock, bsdf.inputs["Base Color"])
    nt.links.new(rough_sock, bsdf.inputs["Roughness"])
    nt.links.new(metal_sock, bsdf.inputs["Metallic"])
    if normal_sock is not None:
        nt.links.new(normal_sock, bsdf.inputs["Normal"])

    mat.use_fake_user = True
    return mat


def make_clear_armored_glass(
    name: str,
    tint: tuple[float, float, float] = (0.94, 0.98, 1.00),
    fresnel_lo: float = 0.02,
    fresnel_hi: float = 0.16,
) -> bpy.types.Material:
    """Shadow-transparent armored interior observation glass (zero milky haze!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = (*tint, 0.28)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_fres = nt.nodes.new("ShaderNodeMixShader")
    lp = nt.nodes.new("ShaderNodeLightPath")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (*tint, 1.0)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.08
    fres_fac = pbr._map_range(nt, lw.outputs["Fresnel"], 0.0, 1.0, fresnel_lo, fresnel_hi, clamp=True)
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (0.84, 0.94, 1.00, 1.0)
    glossy.inputs["Roughness"].default_value = 0.03
    nt.links.new(fres_fac, mix_fres.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_fres.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_fres.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_fres.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    mat.use_fake_user = True
    return mat


def make_hologram_material(
    name: str,
    rgb: tuple[float, float, float],
    strength: float = 5.5,
    alpha: float = 0.42,
) -> bpy.types.Material:
    """Shadow-transparent glowing volumetric hologram / energy barrier shader."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = (*rgb, alpha)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    emi = nt.nodes.new("ShaderNodeEmission")
    emi.inputs["Color"].default_value = (*rgb, 1.0)
    emi.inputs["Strength"].default_value = strength
    add_sh = nt.nodes.new("ShaderNodeMixShader")
    add_sh.inputs["Fac"].default_value = alpha
    nt.links.new(transp.outputs["BSDF"], add_sh.inputs[1])
    nt.links.new(emi.outputs["Emission"], add_sh.inputs[2])
    shad_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], shad_mix.inputs["Fac"])
    nt.links.new(add_sh.outputs["Shader"], shad_mix.inputs[1])
    nt.links.new(transp.outputs["BSDF"], shad_mix.inputs[2])
    nt.links.new(shad_mix.outputs["Shader"], out.inputs["Surface"])
    mat.use_fake_user = True
    return mat


def clone_distinct_mat(src: bpy.types.Material, unique_name: str) -> bpy.types.Material:
    existing = bpy.data.materials.get(unique_name)
    if existing is not None:
        return existing
    dup = src.copy()
    dup.name = unique_name
    dup.use_fake_user = True
    return dup


def build_base_micro_materials(pfx: str, *, theme: str = "military_hangar", emi_scale: float = 1.0) -> dict[str, bpy.types.Material]:
    """Builds strictly distinct clones of ALL 5 micro_kit material slot tables for zero index clash."""
    mats: dict[str, bpy.types.Material] = {}
    src_mkh = mkh.build_theme_materials(theme if theme in mkh.HANGAR_THEMES else "military_hangar")
    src_mkl = mkl.build_theme_materials("studio")
    src_mkf = mkf.build_theme_materials("studio")
    src_mkv = mkv.build_variant_materials("military_heavy")

    for k in mk.MICRO_SLOTS:
        mats[k] = clone_distinct_mat(src_mkh[k], f"{pfx}_mk_{k}")
    for k in mkh.EXTRA_HANGAR_SLOTS:
        if k not in mats:
            mats[k] = clone_distinct_mat(src_mkh[k], f"{pfx}_mkh_{k}")
    for k in mkl.EXTRA_LIVING_CIVIC_SLOTS:
        if k not in mats:
            mats[k] = clone_distinct_mat(src_mkl[k], f"{pfx}_mkl_{k}")
    for k in mkf.EXTRA_FRONTIER_SLOTS:
        if k not in mats:
            mats[k] = clone_distinct_mat(src_mkf[k], f"{pfx}_mkf_{k}")
    for k in mkv.EXTRA_VARIANT_SLOTS:
        if k not in mats:
            mats[k] = clone_distinct_mat(src_mkv[k], f"{pfx}_mkv_{k}")

    # Guarantee crisp clear glass & vivid 2K UI/signage atlases
    mats["mk_glass"] = make_clear_armored_glass(f"{pfx}_mk_glass")
    mats["mk_ui_screen"] = mk._make_atlas_material(
        f"{pfx}_UIScreen", mk.UI_ATLAS_PATH,
        emission_strength=3.8 * emi_scale, roughness=0.14, base_mult=0.22,
    )
    mats["mk_signage_plate"] = mk._make_atlas_material(
        f"{pfx}_SignagePlate", mk.SIGNAGE_ATLAS_PATH,
        emission_strength=2.2 * emi_scale, roughness=0.26, base_mult=0.52,
    )
    mats["mk_emissive_warm"] = pbr.get_emissive_material(f"{pfx}_mk_emi_warm", (1.00, 0.86, 0.58), strength=7.0 * emi_scale)
    mats["mk_emissive_amber"] = pbr.get_emissive_material(f"{pfx}_mk_emi_amber", (1.00, 0.54, 0.12), strength=8.0 * emi_scale)
    mats["mk_emissive_cyan"] = pbr.get_emissive_material(f"{pfx}_mk_emi_cyan", (0.14, 0.90, 0.98), strength=7.5 * emi_scale)
    mats["mk_emissive_red"] = pbr.get_emissive_material(f"{pfx}_mk_emi_red", (1.00, 0.16, 0.08), strength=9.0 * emi_scale)
    return mats


def build_oim_materials(*, theme: str = "military_fortress") -> dict[str, bpy.types.Material]:
    """Builds all distinct scanned-PBR materials for `outpost_interior_military_kit` (`oim_*`)."""
    pfx = f"OIM_{theme}"
    arid = theme in ("kharis_garrison", "desert_fortress")
    mats = build_base_micro_materials(pfx, theme="frontier_garrison" if arid else "military_hangar")

    wall_tint = (0.50, 0.47, 0.42) if arid else (0.38, 0.42, 0.47)
    upper_tint = (0.68, 0.65, 0.59) if arid else (0.60, 0.64, 0.69)
    olive_tint = (0.38, 0.36, 0.26) if arid else (0.25, 0.31, 0.24)

    extra: dict[str, bpy.types.Material] = {
        "oi_mil_wall_slate": make_world_pbr(
            f"{pfx}_WallSlate", "concrete_brutalist",
            tint=wall_tint, metallic=0.14, rough_lo=0.40, rough_hi=0.68,
            scan_scale=0.52, bump_strength=0.58, panel_scale=0.28, panel_seam_strength=0.50,
            panel_var=0.055, grime_amount=0.20,
        ),
        "oi_mil_wall_upper": make_world_pbr(
            f"{pfx}_WallUpper", "interior_plaster",
            tint=upper_tint, metallic=0.18, rough_lo=0.34, rough_hi=0.56,
            scan_scale=0.58, bump_strength=0.40, panel_scale=0.32, panel_seam_strength=0.46,
            panel_var=0.042, grime_amount=0.12,
        ),
        "oi_mil_armor_rib": make_world_pbr(
            f"{pfx}_ArmorRib", "brushed_titanium",
            tint=(0.19, 0.22, 0.26), metallic=0.82, rough_lo=0.26, rough_hi=0.46,
            scan_scale=0.64, bump_strength=0.48, panel_scale=0.26, panel_seam_strength=0.36,
            panel_var=0.040, grime_amount=0.22, coat_weight=0.12, coat_rough=0.24,
        ),
        "oi_mil_olive_trim": make_world_pbr(
            f"{pfx}_OliveTrim", "painted_steel",
            tint=olive_tint, metallic=0.38, rough_lo=0.40, rough_hi=0.64,
            scan_scale=0.66, bump_strength=0.52, panel_scale=0.36, panel_seam_strength=0.34,
            panel_var=0.045, grime_amount=0.22,
        ),
        "oi_mil_deck_floor": make_world_pbr(
            f"{pfx}_DeckFloor", "concrete_brutalist",
            tint=(0.20, 0.23, 0.27), metallic=0.22, rough_lo=0.34, rough_hi=0.58,
            scan_scale=0.58, bump_strength=0.44, panel_scale=0.45, panel_seam_strength=0.48,
            panel_var=0.045, grime_amount=0.22, coat_weight=0.14, coat_rough=0.28,
        ),
        "oi_mil_deck_walk": make_world_pbr(
            f"{pfx}_DeckWalk", "concrete_brutalist",
            tint=(0.27, 0.30, 0.35), metallic=0.32, rough_lo=0.30, rough_hi=0.54,
            scan_scale=0.68, bump_strength=0.28, panel_scale=0.55, panel_seam_strength=0.58,
            panel_var=0.042, grime_amount=0.18, coat_weight=0.16, coat_rough=0.26,
        ),
        "oi_mil_grate_floor": make_world_pbr(
            f"{pfx}_GrateFloor", "rusty_grate",
            tint=(0.28, 0.30, 0.33), metallic=0.82, rough_lo=0.36, rough_hi=0.68,
            scan_scale=1.45, bump_strength=0.94, panel_scale=0.0, panel_seam_strength=0.0,
            grime_amount=0.36,
        ),
        "oi_mil_brass_coil": make_world_pbr(
            f"{pfx}_BrassCoil", "brushed_titanium",
            tint=(0.82, 0.48, 0.20), metallic=0.90, rough_lo=0.20, rough_hi=0.38,
            scan_scale=0.72, bump_strength=0.44, panel_scale=0.30, panel_seam_strength=0.22,
            panel_var=0.030, grime_amount=0.16,
        ),
        "oi_mil_med_ceramic": make_world_pbr(
            f"{pfx}_MedCeramic", "interior_plaster",
            tint=(0.88, 0.92, 0.95), metallic=0.04, rough_lo=0.24, rough_hi=0.42,
            scan_scale=0.62, bump_strength=0.26, panel_scale=0.36, panel_seam_strength=0.36,
            panel_var=0.024, grime_amount=0.06, coat_weight=0.16, coat_rough=0.22,
        ),
        "oi_mil_med_teal": make_world_pbr(
            f"{pfx}_MedTeal", "painted_steel",
            tint=(0.14, 0.54, 0.62), metallic=0.18, rough_lo=0.28, rough_hi=0.48,
            scan_scale=0.68, bump_strength=0.30, panel_scale=0.34, panel_seam_strength=0.28,
            panel_var=0.025, grime_amount=0.08,
        ),
        "oi_mil_dark_recess": make_world_pbr(
            f"{pfx}_DarkRecess", "concrete_brutalist",
            tint=(0.055, 0.062, 0.072), metallic=0.10, rough_lo=0.72, rough_hi=0.92,
            scan_scale=0.70, bump_strength=0.50, panel_scale=0.0, panel_seam_strength=0.0,
            grime_amount=0.30,
        ),
        "oi_mil_hazard_stripe": make_world_pbr(
            f"{pfx}_HazardStripe", "painted_steel",
            tint=(0.88, 0.62, 0.10), metallic=0.24, rough_lo=0.42, rough_hi=0.66,
            scan_scale=0.75, bump_strength=0.42, panel_scale=0.60, panel_seam_strength=0.24,
            panel_var=0.040, grime_amount=0.28,
        ),
        "oi_mil_bunk_fabric": make_world_pbr(
            f"{pfx}_BunkFabric", "canvas_tarp",
            tint=(0.24, 0.28, 0.26), metallic=0.0, rough_lo=0.74, rough_hi=0.92,
            scan_scale=1.60, bump_strength=0.62, panel_scale=0.0, panel_seam_strength=0.0,
            grime_amount=0.16,
        ),
        # Wave 6D: 100% Opaque Nanite-native shaders (ZERO translucent alphaMode=BLEND!)
        # `oi_glass_armored` kept only as legacy opaque dict fallback — never emitted by Wave 6D builders!
        "oi_glass_armored": make_world_pbr(
            f"{pfx}_ArmoredRecessFallback", "brushed_titanium",
            tint=(0.08, 0.11, 0.14), metallic=0.65, rough_lo=0.20, rough_hi=0.38,
            scan_scale=0.80, bump_strength=0.22, panel_scale=0.0, panel_seam_strength=0.0,
            grime_amount=0.12,
        ),
        "oi_holo_cyan": pbr.get_emissive_material(f"{pfx}_HoloCyan", (0.12, 0.88, 1.00), strength=6.8),
        "oi_holo_amber": pbr.get_emissive_material(f"{pfx}_HoloAmber", (1.00, 0.56, 0.12), strength=7.2),
        "oi_emi_cyan": pbr.get_emissive_material(f"{pfx}_EmiCyan", (0.14, 0.90, 1.00), strength=8.5),
        "oi_emi_amber": pbr.get_emissive_material(f"{pfx}_EmiAmber", (1.00, 0.58, 0.14), strength=8.8),
        "oi_emi_warm": pbr.get_emissive_material(f"{pfx}_EmiWarm", (1.00, 0.86, 0.62), strength=7.2),
        "oi_emi_cool": pbr.get_emissive_material(f"{pfx}_EmiCool", (0.86, 0.94, 1.00), strength=7.8),
        "oi_emi_red": pbr.get_emissive_material(f"{pfx}_EmiRed", (1.00, 0.16, 0.08), strength=9.5),
        "oi_emi_green": pbr.get_emissive_material(f"{pfx}_EmiGreen", (0.14, 0.96, 0.44), strength=7.8),
    }
    mats.update(extra)
    return mats


# ---------------------------------------------------------------------------
# Shared `OutpostInteriorBuilder` — Unified CAD Engine Across All 5 Micro-Kits
# ---------------------------------------------------------------------------
class OutpostInteriorBuilder(mk.MicroBuilder):
    """Unified high-craft outpost interior CAD engine with MRO-safe cross-kitbashing
    across ALL 5 Tier-1 micro_kit libraries (`mk`, `mkh`, `mkl`, `mkf`, `mkv`/`mkv2`)."""

    SLOTS: list[str] = OIM_SLOTS
    SLOT_IDX: dict[str, int] = OIM_SLOT_IDX
    BUCKETS: dict[str, tuple[float, int, float, int]] = OI_BUCKETS
    TIER3_PALETTE: dict[str, str] = OIM_TIER3_PALETTE
    DONOR_GLASS_REMAP: dict[str, str] = OIM_DONOR_GLASS_REMAP

    def _tag(self, faces, mat: str) -> None:
        idx = self.SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def loft_rings(
        self,
        rings: list[list[tuple[float, float, float]]],
        mat: str,
        bucket: str = "plate",
        cap_start: bool = False,
        cap_end: bool = False,
    ) -> None:
        """Lofts between multiple 3D rings of equal vertex count."""
        bm = self._bm(bucket)
        n = len(rings[0])
        m = self.xform
        bm_rings = [[bm.verts.new(m @ Vector(p)) for p in ring] for ring in rings]
        faces = []
        for k in range(len(bm_rings) - 1):
            ra, rb = bm_rings[k], bm_rings[k + 1]
            for i in range(n):
                j = (i + 1) % n
                try:
                    faces.append(bm.faces.new([ra[i], ra[j], rb[j], rb[i]]))
                except ValueError:
                    pass
        if cap_start:
            try:
                faces.append(bm.faces.new(list(reversed(bm_rings[0]))))
            except ValueError:
                pass
        if cap_end:
            try:
                faces.append(bm.faces.new(bm_rings[-1]))
            except ValueError:
                pass
        self._tag(faces, mat)

    def include_part(
        self,
        builder_fn: Callable[[Any], None],
        *,
        loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float | tuple[float, float, float] = (1.0, 1.0, 1.0),
        mat_remap: dict[str, str] | None = None,
        downgrade_buckets: bool | None = None,
    ) -> None:
        """MRO-safe, BMVert-keyed cross-kitbashing from ALL 5 Tier-1 micro_kit libraries."""
        mod_name = getattr(builder_fn, "__module__", "")
        if "micro_kit_hangar_armory" in mod_name:
            tmp: Any = mkh.HangarArmoryBuilder(f"{self.name}_inc")
            src_slots = mkh.HANGAR_SLOTS
        elif "micro_kit_living_civic" in mod_name:
            tmp = mkl.LivingCivicMicroBuilder(f"{self.name}_inc")
            src_slots = mkl.LIVING_CIVIC_SLOTS
        elif "micro_kit_frontier" in mod_name:
            tmp = mkf.FrontierMicroBuilder(f"{self.name}_inc")
            src_slots = mkf.FRONTIER_SLOTS
        elif "micro_kit_variants_wave2" in mod_name:
            tmp = mkv2.VariantBuilderW2(f"{self.name}_inc")
            src_slots = mkv.VARIANT_SLOTS
        elif "micro_kit_variants" in mod_name:
            tmp = mkv.VariantBuilder(f"{self.name}_inc")
            src_slots = mkv.VARIANT_SLOTS
        else:
            tmp = mk.MicroBuilder(f"{self.name}_inc")
            src_slots = mk.MICRO_SLOTS

        builder_fn(tmp)

        m_local = mkv._trs_matrix(loc, rot_deg, scale)
        m_full = self.xform @ m_local
        min_scale = min(scale) if isinstance(scale, tuple) else float(scale)
        do_downgrade = (min_scale < 0.72) if downgrade_buckets is None else downgrade_buckets

        eff_remap = dict(self.DONOR_GLASS_REMAP)
        if mat_remap:
            eff_remap.update(mat_remap)

        for bname, bm_src in tmp.buckets.items():
            if len(bm_src.verts) == 0:
                bm_src.free()
                continue
            dst_bucket = mkv._BUCKET_DOWNGRADE.get(bname, bname) if do_downgrade else bname
            if dst_bucket not in self.BUCKETS:
                dst_bucket = "mech"
            bm_dst = self._bm(dst_bucket)
            vmap: dict[bmesh.types.BMVert, bmesh.types.BMVert] = {}
            for v in bm_src.verts:
                vmap[v] = bm_dst.verts.new(m_full @ v.co)
            for f in bm_src.faces:
                try:
                    nf = bm_dst.faces.new([vmap[v] for v in f.verts])
                    src_name = src_slots[f.material_index] if f.material_index < len(src_slots) else "mk_armor_hull"
                    dst_name = eff_remap.get(src_name, src_name)
                    nf.material_index = self.SLOT_IDX.get(dst_name, self.SLOT_IDX.get("mk_armor_hull", 0))
                except ValueError:
                    pass
            bm_src.free()
        tmp.buckets.clear()

        for pts, mat, uv_rect in tmp.atlas_quads:
            new_pts = [tuple(m_full @ Vector(p)) for p in pts]
            new_mat = eff_remap.get(mat, mat)
            if new_mat not in self.SLOT_IDX:
                new_mat = "mk_ui_screen"
            self.atlas_quads.append((new_pts, new_mat, uv_rect))
        tmp.atlas_quads.clear()

    # -----------------------------------------------------------------------
    # Reusable Architectural Interior Primitives
    # -----------------------------------------------------------------------
    _SIGNAGE_CYCLE: tuple[str, ...] = (
        "hangar_bay_01",
        "airlock_pressurized",
        "danger_high_voltage",
        "mag_lock_deck",
        "restricted_access",
        "sector_07_transit",
        "restricted_access",
        "deep_core_bore",
    )

    def add_atlas_screen(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        *,
        facing: str = "-Y",
        tile: tuple[int, int] = (0, 0),
        atlas_mat: str = "mk_ui_screen",
        bezel_mat: str = "oi_mil_armor_rib",
        tilt_deg: float = 0.0,
        sign_key: str | None = None,
    ) -> None:
        """Adds a crisp chamfered bezel display screen with exact pixel-accurate 2K atlas tile UVs."""
        cx, cy, cz = center
        rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
        self.push_xform(
            Matrix.Translation(Vector((cx, cy, cz)))
            @ Matrix.Rotation(rot_z, 4, "Z")
            @ Matrix.Rotation(math.radians(tilt_deg), 4, "X")
        )
        self.chamfer_box((0.0, 0.055, 0.0), (width + 0.14, 0.10, height + 0.14), cut=0.02, mat=bezel_mat, bucket="mech")
        col, row = tile
        if atlas_mat == "mk_ui_screen":
            tx, ty = int(col) % 4, int(row) % 4
            pad = 0.004
            uv = (tx * 0.25 + pad, 1.0 - (ty + 1) * 0.25 + pad, (tx + 1) * 0.25 - pad, 1.0 - ty * 0.25 - pad)
        else:
            key = sign_key if sign_key else self._SIGNAGE_CYCLE[(int(col) + int(row) * 3) % len(self._SIGNAGE_CYCLE)]
            uv = mk.get_signage_uv(key)
        hw, hh = width * 0.5, height * 0.5
        local_pts = [Vector((-hw, -0.004, -hh)), Vector((+hw, -0.004, -hh)), Vector((+hw, -0.004, +hh)), Vector((-hw, -0.004, +hh))]
        world_pts = [tuple(self.xform @ p) for p in local_pts]
        self.atlas_quads.append((world_pts, atlas_mat, uv))
        self.pop_xform()

    def add_floor_slab(
        self,
        w: float,
        d: float,
        *,
        z_top: float = 0.0,
        thick: float = 0.28,
        mat: str = "oi_mil_deck_floor",
        walk_mat: str | None = "oi_mil_deck_walk",
        center: tuple[float, float] = (0.0, 0.0),
    ) -> None:
        """Solid interior floor slab with finished walking surface at exact `z_top`."""
        cx, cy = center
        self.box((cx, cy, z_top - thick * 0.5), (w, d, thick), mat, bucket="monolith")
        if walk_mat and w >= 4.0 and d >= 4.0:
            self.box((cx, cy, z_top - 0.008), (w - 1.2, d - 1.2, 0.020), walk_mat, bucket="raw")

    def add_ceiling_deck(
        self,
        w: float,
        d: float,
        *,
        z_top: float = FLOOR_H,
        cutaway_roof: bool = False,
        roof_mat: str = "oi_mil_wall_slate",
        rib_mat: str = "oi_mil_armor_rib",
        emi_mat: str = "oi_emi_cool",
        duct_mat: str = "oi_mil_wall_upper",
        center: tuple[float, float] = (0.0, 0.0),
    ) -> None:
        """Detailed ceiling truss/duct bay; cleanly opens top cap when `cutaway_roof=True`."""
        cx, cy = center
        # Perimeter soffit cornice beam (kept in both modes for clean cutaway rim definition!)
        beam_h = 0.24
        beam_w = 0.42
        z_beam = z_top - beam_h * 0.5 - 0.04
        self.box((cx, cy - d * 0.5 + beam_w * 0.5, z_beam), (w, beam_w, beam_h), rib_mat, bucket="struct")
        self.box((cx, cy + d * 0.5 - beam_w * 0.5, z_beam), (w, beam_w, beam_h), rib_mat, bucket="struct")
        self.box((cx - w * 0.5 + beam_w * 0.5, cy, z_beam), (beam_w, d, beam_h), rib_mat, bucket="struct")
        self.box((cx + w * 0.5 - beam_w * 0.5, cy, z_beam), (beam_w, d, beam_h), rib_mat, bucket="struct")

        if cutaway_roof:
            # Subtle perimeter cornice cove strip so cutaway rooms still glow warmly from above
            if emi_mat:
                self.box((cx, cy + d * 0.5 - 0.44, z_top - 0.30), (w - 1.4, 0.05, 0.05), emi_mat, bucket="raw")
            return

        # Full opaque Lumen-proof roof slab (thick = 0.28 m)
        self.box((cx, cy, z_top - 0.14), (w, d, 0.28), roof_mat, bucket="monolith")
        # Structural cross-girders + overhead HVAC ducting + recessed light cassettes
        n_ribs = max(2, int(round(d / 3.8)))
        for i in range(n_ribs):
            ry = cy - d * 0.5 + d * (i + 0.5) / n_ribs
            self.chamfer_box((cx, ry, z_top - 0.36), (w - 0.64, 0.24, 0.26), cut=0.03, mat=rib_mat, bucket="struct")
        # Central overhead cable tray & twin recessed light bars
        self.box((cx, cy, z_top - 0.33), (0.68, d - 0.80, 0.12), duct_mat, bucket="mech")
        for sx in (-1.0, 1.0):
            lx = cx + sx * min(w * 0.26, 2.6)
            self.box((lx, cy, z_top - 0.30), (0.28, d - 1.4, 0.06), rib_mat, bucket="mech")
            if emi_mat:
                self.box((lx, cy, z_top - 0.34), (0.16, d - 1.7, 0.035), emi_mat, bucket="raw")

    def add_wall_with_openings(
        self,
        origin: tuple[float, float, float],
        length: float,
        height: float,
        *,
        thick: float = WALL_T,
        facing: str = "-Y",
        openings: list[dict[str, Any]],
        wall_mat: str = "oi_mil_wall_slate",
        upper_mat: str | None = "oi_mil_wall_upper",
        frame_mat: str = "oi_mil_armor_rib",
        trim_mat: str = "oi_mil_olive_trim",
        glass_mat: str | None = None,
        emi_mat: str | None = "oi_emi_amber",
        bucket: str = "monolith",
    ) -> None:
        """Builds an opaque Lumen-proof architectural wall (`thick >= 0.28 m`) pierced by real
        walkable open doorways (`kind='door'`), open archways (`kind='arch'`), or framed windows."""
        cx, cy, cz_base = origin
        rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
        self.push_xform(Matrix.Translation(Vector((cx, cy, cz_base))) @ Matrix.Rotation(rot_z, 4, "Z"))

        half_l = length * 0.5
        ops = sorted(openings, key=lambda o: o["pos"] - o["w"] * 0.5)
        cursor = -half_l

        def _solid_pier(x_a: float, x_b: float) -> None:
            pw = x_b - x_a
            if pw <= 0.06:
                return
            pm = 0.5 * (x_a + x_b)
            self.box((pm, 0.0, height * 0.5), (pw, thick, height), wall_mat, bucket=bucket)
            if upper_mat and height >= 3.0 and pw >= 0.8:
                # Recessed horizontal dado trim + upper interior liner panel (never dips below z=1.225!)
                liner_z0, liner_z1 = 1.225, height - 0.725
                self.box((pm, +thick * 0.48, 0.96), (pw - 0.08, 0.07, 0.14), trim_mat, bucket="mech")
                self.box((pm, +thick * 0.44, 0.5 * (liner_z0 + liner_z1)), (pw - 0.16, 0.06, liner_z1 - liner_z0), upper_mat, bucket="plate")
                self.box((pm, +thick * 0.48, 0.12), (pw - 0.04, 0.08, 0.24), frame_mat, bucket="mech")

        for op in ops:
            x0 = max(-half_l, op["pos"] - op["w"] * 0.5)
            x1 = min(half_l, op["pos"] + op["w"] * 0.5)
            z0 = max(0.0, op.get("z0", 0.0))
            z1 = min(height, op.get("z1", DOOR_H))
            kind = op.get("kind", "door")

            _solid_pier(cursor, x0)
            ow = x1 - x0
            omid = 0.5 * (x0 + x1)

            if z0 > 0.04:
                self.box((omid, 0.0, z0 * 0.5), (ow + 0.04, thick, z0), wall_mat, bucket=bucket)
                self.chamfer_box((omid, 0.0, z0 + 0.04), (ow + 0.16, thick + 0.12, 0.10), cut=0.02, mat=frame_mat, bucket="struct")
            if height - z1 > 0.04:
                hh = height - z1
                self.box((omid, 0.0, z1 + hh * 0.5), (ow + 0.04, thick, hh), wall_mat, bucket=bucket)

            # Heavy chamfered sci-fi bulkhead jambs & canted corner gussets (NEVER shrinks clear opening!)
            jw = 0.14
            self.chamfer_box((x0 - jw * 0.35, 0.0, 0.5 * (z0 + z1)), (jw, thick + 0.14, z1 - z0), cut=0.025, mat=frame_mat, bucket="struct")
            self.chamfer_box((x1 + jw * 0.35, 0.0, 0.5 * (z0 + z1)), (jw, thick + 0.14, z1 - z0), cut=0.025, mat=frame_mat, bucket="struct")
            self.chamfer_box((omid, 0.0, z1 + 0.06), (ow + 0.32, thick + 0.16, 0.16), cut=0.025, mat=frame_mat, bucket="struct")

            if kind in ("door", "arch"):
                # Flush walkable metal threshold plate (zero trip height!) + overhead portal strip light
                self.box((omid, 0.0, 0.008), (ow + 0.04, thick + 0.06, 0.016), frame_mat, bucket="fine")
                # Wave 6D Tier-3 overhead bulkhead sliding door track & pressure seal strictly ABOVE clear opening (z1+0.075)
                if height - z1 >= 0.20 and ow >= 1.6:
                    t3.add_sliding_door_track_and_seal(
                        self,
                        center=(omid, 0.0, z1 + 0.075),
                        length=min(length - 0.5, ow + 0.24),
                        track_w=min(0.18, thick * 0.55),
                        track_h=0.075,
                        is_overhead=True,
                        palette=self.TIER3_PALETTE,
                    )
                # Chamfered upper corner bulkhead gussets for unmistakable sci-fi doorway silhouette
                for sx in (-1.0, 1.0):
                    gx = omid + sx * (ow * 0.5 - 0.18)
                    self.chamfer_box(
                        (gx, 0.0, z1 - 0.18), (0.42, thick + 0.10, 0.14),
                        cut=0.02, mat=trim_mat, bucket="mech",
                        rot=(0.0, sx * math.radians(45.0), 0.0),
                    )
                # Flush interior wall keypad access panel beside doorway when pier allows (never encroaches on doorway!)
                if x1 + 0.52 < half_l - 0.28 and z0 <= 0.05 and z1 >= 2.2:
                    t3.add_keypad_access_terminal(
                        self,
                        center=(x1 + 0.34, +thick * 0.5 + 0.012, 1.38),
                        width=0.18,
                        height=0.28,
                        depth=0.048,
                        rot=(0.0, 0.0, math.pi),
                        palette=self.TIER3_PALETTE,
                    )
                if emi_mat:
                    self.box((omid, +thick * 0.52, z1 + 0.06), (ow - 0.24, 0.045, 0.05), emi_mat, bucket="raw")
                    self.box((omid, -thick * 0.52, z1 + 0.06), (ow - 0.24, 0.045, 0.05), emi_mat, bucket="raw")
            elif kind == "window":
                # Wave 6D Zero-Glass Nanite Rule: open armored mullioned viewport frame + sun-baffle visor (ZERO glass_mat!)
                self.chamfer_box((omid, 0.0, z1 - 0.055), (ow - 0.04, thick * 0.86, 0.09), cut=0.015, mat=frame_mat, bucket="mech")
                self.chamfer_box((omid, 0.0, z0 + 0.055), (ow - 0.04, thick * 0.86, 0.08), cut=0.015, mat=trim_mat, bucket="mech")
                n_mul = int(op.get("mullions", 2))
                for mi in range(1, n_mul + 1):
                    mx = x0 + ow * mi / (n_mul + 1)
                    self.box((mx, 0.0, 0.5 * (z0 + z1)), (0.09, thick * 0.72, z1 - z0), frame_mat, bucket="struct")

            cursor = x1

        _solid_pier(cursor, half_l)
        self.pop_xform()

    def add_bulkhead_rib_ring(
        self,
        w: float,
        y_pos: float,
        h: float = FLOOR_H,
        *,
        rib_mat: str = "oi_mil_armor_rib",
        trim_mat: str = "oi_mil_olive_trim",
        emi_mat: str | None = "oi_emi_amber",
        cutaway_roof: bool = False,
        z_base: float = 0.0,
    ) -> None:
        """Sculpted chamfered armored bulkhead arch rib framing interior corridors & rooms."""
        hw = w * 0.5 - WALL_T
        # Left & right tapered structural pilasters + knee haunches
        for sx in (-1.0, 1.0):
            px = sx * (hw - 0.16)
            self.chamfer_box((px, y_pos, z_base + h * 0.5), (0.34, 0.38, h - 0.16), cut=0.04, mat=rib_mat, bucket="struct")
            self.chamfer_box((px - sx * 0.10, y_pos, z_base + 0.42), (0.20, 0.44, 0.84), cut=0.03, mat=trim_mat, bucket="mech")
            self.chamfer_box(
                (px - sx * 0.24, y_pos, z_base + h - 0.52), (0.62, 0.34, 0.24),
                cut=0.03, mat=rib_mat, bucket="struct",
                rot=(0.0, sx * math.radians(-38.0), 0.0),
            )
            if emi_mat:
                self.box((px - sx * 0.19, y_pos, z_base + 2.35), (0.035, 0.10, 0.95), emi_mat, bucket="raw")
        if not cutaway_roof:
            self.chamfer_box((0.0, y_pos, z_base + h - 0.34), (w - 0.64, 0.36, 0.28), cut=0.04, mat=rib_mat, bucket="struct")

    def add_grate_trench_strip(
        self,
        center: tuple[float, float, float],
        width: float,
        length: float,
        *,
        axis: str = "Y",
        grate_mat: str = "oi_mil_grate_floor",
        curb_mat: str = "oi_mil_armor_rib",
        emi_mat: str | None = "oi_emi_amber",
    ) -> None:
        """Recessed floor cable/coolant trench covered with perforated steel grates & glowing edge strips."""
        cx, cy, cz = center
        rot_z = 0.0 if axis == "Y" else math.pi * 0.5
        self.push_xform(Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Rotation(rot_z, 4, "Z"))
        self.box((0.0, 0.0, -0.004), (width, length, 0.026), grate_mat, bucket="raw")
        for sx in (-1.0, 1.0):
            self.box((sx * (width * 0.5 + 0.06), 0.0, 0.008), (0.12, length, 0.024), curb_mat, bucket="fine")
            if emi_mat:
                self.box((sx * (width * 0.5 + 0.13), 0.0, 0.010), (0.035, length - 0.4, 0.012), emi_mat, bucket="raw")
        # Cross stiffener bars every 1.0 m
        n_bars = max(2, int(round(length)))
        for i in range(n_bars + 1):
            by = -length * 0.5 + length * i / n_bars
            self.box((0.0, by, 0.009), (width, 0.05, 0.022), curb_mat, bucket="fine")
        self.pop_xform()

    def add_walkable_stair_flight(
        self,
        start_xy: tuple[float, float],
        z0: float,
        z1: float,
        run_len: float,
        width: float,
        *,
        rot_z_deg: float = 0.0,
        tread_mat: str = "oi_mil_grate_floor",
        stringer_mat: str = "oi_mil_armor_rib",
        rail_mat: str = "oi_mil_hazard_stripe",
        emi_mat: str | None = "oi_emi_amber",
        rail_left: bool = True,
        rail_right: bool = True,
        n_steps: int | None = None,
    ) -> None:
        """Compliant walkable interior steel staircase climbing along local `+Y` from `z0` to `z1`."""
        rise = z1 - z0
        if n_steps is None:
            n_steps = max(6, int(round(abs(rise) / 0.20)))
        step_h = rise / n_steps
        step_d = run_len / n_steps

        self.push_xform(
            Matrix.Translation(Vector((start_xy[0], start_xy[1], z0)))
            @ Matrix.Rotation(math.radians(rot_z_deg), 4, "Z")
        )
        for sgn in (-1.0, 1.0):
            sx = sgn * (width * 0.5 + 0.06)
            self.beam((sx, 0.0, -0.06), (sx, run_len, rise - 0.06), 0.12, 0.30, stringer_mat, bucket="struct")

        for i in range(n_steps):
            ty = (i + 0.5) * step_d
            tz_top = (i + 1) * step_h
            self.chamfer_box((0.0, ty, tz_top - 0.04), (width, step_d + 0.03, 0.08), cut=0.01, mat=tread_mat, bucket="plate")
            self.box((0.0, i * step_d + 0.02, tz_top - step_h * 0.5 - 0.02), (width - 0.02, 0.035, step_h), stringer_mat, bucket="mech")
            if emi_mat and i % 2 == 0:
                self.box((0.0, i * step_d - 0.006, tz_top - 0.022), (width - 0.22, 0.02, 0.018), emi_mat, bucket="raw")

        rail_h = 1.02
        for sgn, enabled in ((-1.0, rail_left), (+1.0, rail_right)):
            if not enabled:
                continue
            rx = sgn * (width * 0.5 + 0.06)
            self.tube((rx, 0.04, rail_h), (rx, run_len - 0.04, rise + rail_h), 0.030, rail_mat, segs=10, bucket="smooth")
            self.tube((rx, 0.04, rail_h * 0.55), (rx, run_len - 0.04, rise + rail_h * 0.55), 0.018, stringer_mat, segs=8, bucket="smooth")
            n_posts = max(3, int(round(run_len / 1.15)) + 1)
            for pi in range(n_posts):
                t = pi / max(1, n_posts - 1)
                self.box((rx, t * run_len, t * rise + rail_h * 0.5), (0.046, 0.046, rail_h), stringer_mat, bucket="mech")
        self.pop_xform()

    def add_railing_run(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        *,
        height: float = 1.04,
        rail_mat: str = "oi_mil_hazard_stripe",
        post_mat: str = "oi_mil_armor_rib",
        glass_mat: str | None = None,
    ) -> None:
        """Safety railing along catwalks, stairwells, reactor balconies & command galleries."""
        v0, v1 = Vector(p0), Vector(p1)
        length = (v1 - v0).length
        if length < 0.15:
            return
        self.tube((v0.x, v0.y, v0.z + height), (v1.x, v1.y, v1.z + height), 0.030, rail_mat, segs=10, bucket="smooth")
        self.tube((v0.x, v0.y, v0.z + height * 0.54), (v1.x, v1.y, v1.z + height * 0.54), 0.018, post_mat, segs=8, bucket="smooth")
        self.beam((v0.x, v0.y, v0.z + 0.07), (v1.x, v1.y, v1.z + 0.07), 0.06, 0.14, post_mat, bucket="mech")
        n_posts = max(2, int(round(length / 1.45)) + 1)
        for i in range(n_posts):
            t = i / max(1, n_posts - 1)
            p = v0.lerp(v1, t)
            self.box((p.x, p.y, p.z + height * 0.5), (0.05, 0.05, height), post_mat, bucket="mech")
        if glass_mat:
            # Wave 6D Zero-Glass Nanite Rule: sleek horizontal mid-guardrails replace translucent glass balustrade panels!
            self.tube((v0.x, v0.y, v0.z + height * 0.30), (v1.x, v1.y, v1.z + height * 0.30), 0.015, post_mat, segs=8, bucket="smooth")
            self.tube((v0.x, v0.y, v0.z + height * 0.78), (v1.x, v1.y, v1.z + height * 0.78), 0.015, post_mat, segs=8, bucket="smooth")

    def add_l_stairwell_core(
        self,
        *,
        cutaway_roof: bool = False,
        wall_mat: str = "oi_mil_wall_slate",
        upper_mat: str = "oi_mil_wall_upper",
        frame_mat: str = "oi_mil_armor_rib",
        trim_mat: str = "oi_mil_olive_trim",
        deck_mat: str = "oi_mil_deck_floor",
        tread_mat: str = "oi_mil_grate_floor",
        rail_mat: str = "oi_mil_hazard_stripe",
        emi_mat: str = "oi_emi_amber",
    ) -> None:
        """Headroom-verified 8×8×8 m 2-story L-shaped stairwell connecting Z=0.0 <-> Z=+4.0 m
        with open centerline portals on `-Y` and `+X` at BOTH Z=0.0 and Z=+4.0 m."""
        # Ground floor full slab (Z = 0.0)
        self.add_floor_slab(8.0, 8.0, z_top=0.0, mat=deck_mat, walk_mat=None)

        # Perimeter 2-story walls (Z = 0..8 m)
        # South (-Y) wall: open 2.8x2.9 m portal at Z=0 AND Z=+4.0!
        self.add_wall_with_openings(
            (0.0, -4.0 + WALL_T * 0.5, 0.0), 8.0, FLOOR_H, facing="-Y",
            openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}],
            wall_mat=wall_mat, upper_mat=upper_mat, frame_mat=frame_mat, trim_mat=trim_mat, emi_mat=emi_mat,
        )
        self.add_wall_with_openings(
            (0.0, -4.0 + WALL_T * 0.5, FLOOR_H), 8.0, FLOOR_H, facing="-Y",
            openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}],
            wall_mat=wall_mat, upper_mat=upper_mat, frame_mat=frame_mat, trim_mat=trim_mat, emi_mat=emi_mat,
        )
        # East (+X) wall: open 2.8x2.9 m portal at Z=0 AND Z=+4.0!
        self.add_wall_with_openings(
            (+4.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="+X",
            openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}],
            wall_mat=wall_mat, upper_mat=upper_mat, frame_mat=frame_mat, trim_mat=trim_mat, emi_mat=emi_mat,
        )
        self.add_wall_with_openings(
            (+4.0 - WALL_T * 0.5, 0.0, FLOOR_H), 8.0, FLOOR_H, facing="+X",
            openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}],
            wall_mat=wall_mat, upper_mat=upper_mat, frame_mat=frame_mat, trim_mat=trim_mat, emi_mat=emi_mat,
        )
        # North (+Y) & West (-X) solid armored walls (8.0 m tall) with vertical service conduits
        self.add_wall_with_openings((0.0, +4.0 - WALL_T * 0.5, 0.0), 8.0, 8.0, facing="+Y", openings=[],
                                    wall_mat=wall_mat, upper_mat=upper_mat, frame_mat=frame_mat, trim_mat=trim_mat)
        self.add_wall_with_openings((-4.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, 8.0, facing="-X", openings=[],
                                    wall_mat=wall_mat, upper_mat=upper_mat, frame_mat=frame_mat, trim_mat=trim_mat)

        # Flight 1 along West wall (X in [-3.62, -1.62], width 2.0 m): Y=-1.6 (Z=0.0) -> Y=+1.6 (Z=+2.0)
        self.add_walkable_stair_flight(
            (-2.62, -1.60), 0.0, 2.0, 3.20, 2.00, rot_z_deg=0.0,
            tread_mat=tread_mat, stringer_mat=frame_mat, rail_mat=rail_mat, emi_mat=emi_mat,
            rail_left=False, rail_right=True, n_steps=10,
        )
        # NW Corner Mid-Landing at Z=+2.0 m (X in [-3.68, -1.62], Y in [+1.60, +3.68])
        self.box((-2.65, +2.64, 2.0 - 0.12), (2.06, 2.08, 0.24), tread_mat, bucket="struct")
        self.box((-2.65, +2.64, 1.84), (2.12, 2.12, 0.14), frame_mat, bucket="struct")
        # Structural column supporting mid-landing inner corner (clear of walk lanes!)
        self.chamfer_box((-1.62, +1.62, 1.0), (0.24, 0.24, 2.0), cut=0.03, mat=frame_mat, bucket="struct")

        # Flight 2 along North wall (Y in [+1.62, +3.62], width 2.0 m): X=-1.62 (Z=+2.0) -> X=+1.62 (Z=+4.0)
        # Local +Y rotated by -90 deg around Z points along +X!
        self.add_walkable_stair_flight(
            (-1.62, +2.62), 2.0, 4.0, 3.24, 2.00, rot_z_deg=-90.0,
            tread_mat=tread_mat, stringer_mat=frame_mat, rail_mat=rail_mat, emi_mat=emi_mat,
            rail_left=False, rail_right=True, n_steps=10,
        )

        # Upper 2F L-shaped Balcony Deck at exact Z=+4.0 m (leaving void over Flight 1 & 2!)
        # East wing of upper deck: X in [+1.62, +3.68], Y in [-3.68, +3.68] (2.06 m clear width!)
        self.box((+2.65, 0.0, 4.0 - 0.13), (2.06, 7.36, 0.26), deck_mat, bucket="monolith")
        # South wing of upper deck: X in [-3.68, +1.62], Y in [-3.68, -1.42] (2.26 m clear width!)
        self.box((-1.03, -2.55, 4.0 - 0.13), (5.30, 2.26, 0.26), deck_mat, bucket="monolith")
        # Edge fascia beams + safety guardrails framing the open stairwell shaft
        self.box((+1.62, +0.20, 4.0 - 0.13), (0.14, 3.24, 0.28), frame_mat, bucket="struct")
        self.box((-1.03, -1.42, 4.0 - 0.13), (5.34, 0.14, 0.28), frame_mat, bucket="struct")
        self.add_railing_run((+1.66, -1.42, 4.0), (+1.66, +1.58, 4.0), rail_mat=rail_mat, post_mat=frame_mat)
        self.add_railing_run((-3.58, -1.44, 4.0), (+1.66, -1.44, 4.0), rail_mat=rail_mat, post_mat=frame_mat)

        # Central illuminated floor-level sign & vertical conduit riser on ground corner
        self.add_atlas_screen((+0.2, +3.60, 2.1), 1.6, 0.85, facing="-Y", tile=(2, 1), atlas_mat="mk_signage_plate", bezel_mat=frame_mat)
        self.add_atlas_screen((-0.4, +3.60, 6.1), 1.6, 0.85, facing="-Y", tile=(1, 2), atlas_mat="mk_signage_plate", bezel_mat=frame_mat)
        self.cylinder((-3.45, +3.45, 4.0), 0.12, 7.6, frame_mat, segs=12, bucket="smooth")
        self.cylinder((-3.18, +3.45, 4.0), 0.08, 7.6, trim_mat, segs=10, bucket="smooth")

        self.add_ceiling_deck(8.0, 8.0, z_top=8.0, cutaway_roof=cutaway_roof, roof_mat=wall_mat, rib_mat=frame_mat, emi_mat=emi_mat)

    # -----------------------------------------------------------------------
    # Finalization Pipeline (Bevel + Weighted Normals + Box UV + Blender 5.2 Slot Compaction)
    # -----------------------------------------------------------------------
    def _build_bucket_obj(self, bucket: str, bm: bmesh.types.BMesh, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for slot_name in self.SLOTS:
            mesh.materials.append(theme_mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg, subd_lvl = self.BUCKETS[bucket]
        if subd_lvl > 0:
            sub = obj.modifiers.new("Subsurf", "SUBSURF")
            sub.levels = subd_lvl
            sub.render_levels = subd_lvl
            sub.uv_smooth = "PRESERVE_CORNERS"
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

        # Clean world-scale box UV projection (1 m = 0.25 UV) for UE5 + glTF parity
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

        if bucket not in ("raw", "smooth", "subd1", "subd2"):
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
                f.material_index = self.SLOT_IDX[mat]
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_atlas")
        bm.to_mesh(mesh)
        bm.free()
        for slot_name in self.SLOTS:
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
            raise RuntimeError(f"OutpostInteriorBuilder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()

        joined = bpy.context.view_layer.objects.active
        mesh = joined.data

        # Blender 5.2-safe material slot compaction (read indices BEFORE materials.clear()!)
        orig_mat_indices = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", orig_mat_indices)
        used_indices = sorted(set(orig_mat_indices))
        remap = {old_i: new_i for new_i, old_i in enumerate(used_indices)}
        slot_keys = [self.SLOTS[i] for i in used_indices]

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
# 18 MILITARY BASE WALKABLE INTERIOR MODULES (`oim_*`)
# ===========================================================================

# ---------------------------------------------------------------------------
# 1. `oim_corridor_straight_8m` (8 × 8 × 4.0 m)
# ---------------------------------------------------------------------------
def build_oim_corridor_straight_8m(b: OutpostInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(8.0, 8.0)
    b.add_grate_trench_strip((0.0, 0.0, 0.0), 1.35, 7.6, axis="Y", emi_mat="oi_emi_amber")

    # -Y & +Y open doorway bulkhead walls
    for sy, fac in ((-1.0, "-Y"), (+1.0, "+Y")):
        b.add_wall_with_openings(
            (0.0, sy * (4.0 - WALL_T * 0.5), 0.0), 8.0, FLOOR_H, facing=fac,
            openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}],
            emi_mat="oi_emi_cyan",
        )
    # Side solid bulkhead walls (-X, +X)
    b.add_wall_with_openings((-4.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="-X", openings=[])
    b.add_wall_with_openings((+4.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="+X", openings=[])

    # Three armored bulkhead arch ribs along Y
    for ry in (-2.4, 0.0, +2.4):
        b.add_bulkhead_rib_ring(8.0, ry, FLOOR_H, cutaway_roof=cutaway_roof, emi_mat="oi_emi_amber")

    # Side wall storytelling: recessed fire suppression station + med/wall cabinet + horizontal pipes
    b.include_part(mkl.build_mkl_fire_suppression_cabinet, loc=(-3.42, -1.2, 0.0), rot_deg=(0.0, 0.0, 90.0))
    b.include_part(mk.build_mk_int_wall_cabinet, loc=(+3.36, +1.2, 0.0), rot_deg=(0.0, 0.0, -90.0))
    b.include_part(mk.build_mk_pipe_bundle_4m, loc=(-3.38, +1.5, 2.75), rot_deg=(0.0, 0.0, 90.0), scale=0.85)
    b.add_atlas_screen((-3.62, +1.2, 1.85), 1.15, 0.62, facing="+X", tile=(0, 1), atlas_mat="mk_signage_plate")
    b.add_atlas_screen((+3.62, -1.2, 1.85), 1.15, 0.62, facing="-X", tile=(2, 0), atlas_mat="mk_ui_screen")

    # Wave 6D Tier-3 Military Garrison Corridor Hard-Surface Detailing (100% clear of 2.8m walk lane!)
    t3.add_grated_trench_frame(b, center=(0.0, 0.0, -0.022), length=5.6, width=1.18, depth=0.056, bar_pitch=0.14, rot=(0.0, 0.0, math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(+3.64, -2.15, 1.48), width=0.42, height=0.30, rot=(0.0, 0.0, -math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(-3.63, -2.15, 1.55), width=0.34, height=0.26, depth=0.10, rot=(0.0, 0.0, math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    for sx, rz in ((-1.0, math.pi * 0.5), (+1.0, -math.pi * 0.5)):
        t3.add_angled_louver_vent_grille(b, center=(sx * 3.64, 0.0, 3.22), width=0.92, height=0.36, depth=0.07, rot=(0.0, 0.0, rz), palette=OIM_TIER3_PALETTE)
        t3.add_rivet_seam_strip(b, p0=(sx * 3.65, -3.2, 1.08), p1=(sx * 3.65, +3.2, 1.08), width=0.06, pitch=0.16, up=(-sx, 0.0, 0.0), palette=OIM_TIER3_PALETTE)
        t3.add_gusset_bracket_rib(b, center=(sx * 3.44, 0.0, 3.28), length=0.36, height=0.34, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0), palette=OIM_TIER3_PALETTE)
    t3.add_recessed_hex_bolt_plate(b, center=(+3.64, +2.65, 1.40), width=0.38, height=0.28, rot=(math.pi * 0.5, 0.0, -math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(b, center=(-2.15, -3.56, 3.25), radius=0.09, height=0.22, rot=(math.pi, 0.0, 0.0), emitter_mat="emi_amber", palette=OIM_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(b, center=(+2.15, +3.56, 3.25), radius=0.09, height=0.22, rot=(math.pi, 0.0, 0.0), emitter_mat="emi_red", palette=OIM_TIER3_PALETTE)

    b.add_ceiling_deck(8.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, emi_mat="oi_emi_cool")


# ---------------------------------------------------------------------------
# 2. `oim_corridor_t_junction_8m` (8 × 8 × 4.0 m — `-Y`, `+Y`, `+X` open!)
# ---------------------------------------------------------------------------
def build_oim_corridor_t_junction_8m(b: OutpostInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(8.0, 8.0)
    b.add_grate_trench_strip((0.0, 0.0, 0.0), 1.35, 7.6, axis="Y", emi_mat="oi_emi_cyan")
    # Clean non-overlapping +X branch starting outside N-S curb (zero Z-fighting or clipped LEDs!)
    b.add_grate_trench_strip((+2.32, 0.0, 0.0), 1.35, 2.96, axis="X", emi_mat="oi_emi_amber")

    b.add_wall_with_openings((0.0, -4.0 + WALL_T * 0.5, 0.0), 8.0, FLOOR_H, facing="-Y",
                             openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}], emi_mat="oi_emi_cyan")
    b.add_wall_with_openings((0.0, +4.0 - WALL_T * 0.5, 0.0), 8.0, FLOOR_H, facing="+Y",
                             openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}], emi_mat="oi_emi_cyan")
    b.add_wall_with_openings((+4.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="+X",
                             openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}], emi_mat="oi_emi_amber")
    # Solid -X wall facing junction: Hero military sector directory & tactical alert console!
    b.add_wall_with_openings((-4.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="-X", openings=[])

    # Chamfered structural corner pilasters around intersection
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.chamfer_box((sx * 3.35, sy * 3.35, FLOOR_H * 0.5), (0.62, 0.62, FLOOR_H - 0.12), cut=0.08, mat="oi_mil_armor_rib", bucket="struct")
            b.box((sx * 3.04, sy * 3.04, 2.4), (0.06, 0.06, 1.2), "oi_emi_amber", bucket="raw")

    # Hero sector wayfinding screen wall on -X face
    b.add_atlas_screen((-3.58, 0.0, 1.95), 2.5, 1.25, facing="+X", tile=(1, 1), atlas_mat="mk_ui_screen")
    b.add_atlas_screen((-3.58, 0.0, 3.00), 2.6, 0.52, facing="+X", atlas_mat="mk_signage_plate", sign_key="sector_07_transit")
    b.include_part(mkl.build_mkl_fire_suppression_cabinet, loc=(-3.42, -2.35, 0.0), rot_deg=(0.0, 0.0, 90.0))
    b.include_part(mk.build_mk_switchgear_box, loc=(-3.35, +2.35, 0.30), rot_deg=(0.0, 0.0, 90.0), scale=0.82)

    # Wave 6D Tier-3 Tactical T-Junction Hard-Surface Detailing
    t3.add_grated_trench_frame(b, center=(0.0, 0.0, -0.022), length=5.2, width=1.18, depth=0.056, bar_pitch=0.14, rot=(0.0, 0.0, math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-3.63, -1.55, 1.48), width=0.40, height=0.28, rot=(0.0, 0.0, math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(-3.63, +1.55, 1.52), width=0.34, height=0.26, depth=0.10, rot=(0.0, 0.0, math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(b, center=(-3.64, 0.0, 0.62), width=1.80, height=0.42, depth=0.07, rot=(0.0, 0.0, math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    t3.add_braided_hose_loom(b, p0=(-3.60, +2.35, 2.25), p1=(-3.45, +2.35, 2.85), p2=(-3.45, +2.85, 3.25), p3=(-3.60, +3.10, 3.55), radius=0.022, strands=2, palette=OIM_TIER3_PALETTE)
    t3.add_recessed_hex_bolt_plate(b, center=(-3.04, -3.35, 1.30), width=0.32, height=0.44, rot=(math.pi * 0.5, 0.0, math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(b, center=(-2.95, +2.95, 3.55), radius=0.09, height=0.22, rot=(math.pi, 0.0, 0.0), emitter_mat="emi_amber", palette=OIM_TIER3_PALETTE)

    b.add_ceiling_deck(8.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, emi_mat="oi_emi_cool")


# ---------------------------------------------------------------------------
# 3. `oim_corridor_corner_8m` (8 × 8 × 4.0 m — `-Y` & `+X` open!)
# ---------------------------------------------------------------------------
def build_oim_corridor_corner_8m(b: OutpostInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(8.0, 8.0)
    # Clean corner grate hub + non-overlapping -Y and +X arms (zero Z-fighting!)
    b.box((0.0, 0.0, 0.004), (1.58, 1.58, 0.022), "oi_mil_armor_rib", bucket="fine")
    b.box((0.0, 0.0, 0.008), (1.28, 1.28, 0.022), "oi_mil_grate_floor", bucket="raw")
    b.add_grate_trench_strip((0.0, -2.30, 0.0), 1.30, 3.00, axis="Y", emi_mat="oi_emi_amber")
    b.add_grate_trench_strip((+2.30, 0.0, 0.0), 1.30, 3.00, axis="X", emi_mat="oi_emi_amber")

    b.add_wall_with_openings((0.0, -4.0 + WALL_T * 0.5, 0.0), 8.0, FLOOR_H, facing="-Y",
                             openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}], emi_mat="oi_emi_amber")
    b.add_wall_with_openings((+4.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="+X",
                             openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}], emi_mat="oi_emi_amber")
    b.add_wall_with_openings((0.0, +4.0 - WALL_T * 0.5, 0.0), 8.0, FLOOR_H, facing="+Y", openings=[])
    b.add_wall_with_openings((-4.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="-X", openings=[])

    # Chamfered armored diagonal corner console bulkhead at NW corner (-X, +Y)
    b.chamfer_box((-2.55, +2.55, FLOOR_H * 0.5), (2.2, 2.2, FLOOR_H - 0.12), cut=0.75, mat="oi_mil_armor_rib", bucket="struct")
    b.include_part(mk.build_mk_int_tactical_console, loc=(-1.35, +1.35, 0.0), rot_deg=(0.0, 0.0, -45.0), scale=0.88)
    b.include_part(mkl.build_mkl_fire_suppression_cabinet, loc=(-3.42, -1.9, 0.0), rot_deg=(0.0, 0.0, 90.0))
    b.add_atlas_screen((+1.5, +3.60, 2.1), 1.8, 0.88, facing="-Y", tile=(3, 1), atlas_mat="mk_signage_plate")

    # Wave 6D Tier-3 Corner Security Checkpoint Hard-Surface Detailing
    t3.add_recessed_mfd_bezel_screen(b, center=(-1.55, +1.55, 2.18), width=0.68, height=0.44, tile="military_radar", rot=(0.0, 0.0, math.radians(-45.0)), palette=OIM_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(+0.25, +3.63, 1.48), width=0.44, height=0.30, rot=(0.0, 0.0, 0.0), palette=OIM_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+2.65, +3.63, 1.52), width=0.34, height=0.26, depth=0.10, rot=(0.0, 0.0, 0.0), palette=OIM_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(b, center=(+1.50, +3.64, 3.22), width=1.15, height=0.38, depth=0.07, rot=(0.0, 0.0, 0.0), palette=OIM_TIER3_PALETTE)
    t3.add_rivet_seam_strip(b, p0=(-3.64, -3.2, 1.08), p1=(-3.64, +0.9, 1.08), width=0.06, pitch=0.16, up=(1.0, 0.0, 0.0), palette=OIM_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(b, center=(-1.58, +1.58, 3.55), radius=0.09, height=0.22, rot=(math.pi, 0.0, 0.0), emitter_mat="emi_amber", palette=OIM_TIER3_PALETTE)

    b.add_ceiling_deck(8.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, emi_mat="oi_emi_cool")


# ---------------------------------------------------------------------------
# 4. `oim_airlock_blast_vestibule_8m` (8 × 8 × 4.0 m — 100% Flush-Wall Blast Vestibule!)
# ---------------------------------------------------------------------------
def build_oim_airlock_blast_vestibule_8m(b: OutpostInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(8.0, 8.0)
    # Heavy recessed hazard-bordered blast deck & flush floor grate trench running outer door -> flush back doorway!
    b.box((0.0, -3.55, 0.010), (5.0, 0.62, 0.020), "oi_mil_hazard_stripe", bucket="fine")
    b.box((0.0, +3.55, 0.010), (3.3, 0.42, 0.020), "oi_mil_hazard_stripe", bucket="fine")
    b.add_grate_trench_strip((0.0, 0.0, 0.0), 2.1, 6.4, axis="Y", emi_mat="oi_emi_amber")

    # Wide 4.4×3.4 m exterior blast-door portal (-Y) + 100% FLUSH 2.8×2.9 m interior doorway in real back wall (+Y)!
    b.add_wall_with_openings(
        (0.0, -4.0 + WALL_T * 0.5, 0.0), 8.0, FLOOR_H, facing="-Y",
        openings=[{"pos": 0.0, "w": 4.4, "z0": 0.0, "z1": 3.4, "kind": "door"}],
        emi_mat="oi_emi_amber",
    )
    b.add_wall_with_openings(
        (0.0, +4.0 - WALL_T * 0.5, 0.0), 8.0, FLOOR_H, facing="+Y",
        openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}],
        emi_mat="oi_emi_cyan",
    )
    b.add_wall_with_openings((-4.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="-X", openings=[])
    b.add_wall_with_openings((+4.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="+X", openings=[])

    # Thick retracted armored blast-door leaves parked flush inside front (-Y) wall pockets (ZERO mid-room obstruction!)
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 2.95, -3.48, 1.72), (1.05, 0.28, 3.35), cut=0.05, mat="oi_mil_armor_rib", bucket="struct")
        b.box((sx * 2.46, -3.48, 1.72), (0.10, 0.32, 3.10), "oi_mil_hazard_stripe", bucket="mech")
        # Hydraulic blast-door piston rams tucked high along front header
        b.cylinder((sx * 3.3, -3.46, 3.56), 0.09, 1.2, "mk_chrome", segs=12, rot=(0.0, math.pi * 0.5, 0.0), bucket="smooth")
        # Exterior beacon pillars flanking outer hangar/apron entrance
        b.box((sx * 2.55, -4.08, 2.75), (0.20, 0.16, 0.36), "oi_emi_amber", bucket="raw")

    # 100% FLUSH back-wall (+Y) inner blast doorway architectural header, recessed pressure seals & keypad panels!
    # Seated directly ON the back perimeter wall (Y = +3.65..+3.84) — ZERO pop-out hallway box inside room!
    b.chamfer_box((0.0, +3.68, 3.36), (3.40, 0.14, 0.56), cut=0.03, mat="oi_mil_armor_rib", bucket="struct")
    b.add_atlas_screen((0.0, +3.60, 3.36), 2.35, 0.42, facing="-Y", atlas_mat="mk_signage_plate", sign_key="airlock_pressurized")
    for sx in (-1.0, 1.0):
        # Flush back-wall vertical armored pilasters + glowing pressure-interlock strip flanking the back doorway
        b.chamfer_box((sx * 1.68, +3.68, 1.65), (0.28, 0.16, 3.30), cut=0.03, mat="oi_mil_armor_rib", bucket="struct")
        b.box((sx * 1.53, +3.60, 1.65), (0.04, 0.04, 2.55), "oi_emi_cyan", bucket="raw")
        # Flush biometric security & pressure-cycle touchpads mounted directly on the back wall
        b.add_atlas_screen((sx * 2.42, +3.60, 1.50), 0.58, 0.78, facing="-Y", tile=(2, 2) if sx > 0 else (1, 2), atlas_mat="mk_ui_screen")

    # Recessed side-wall decon mist manifolds, overhead decon nozzle bars, switchgear & EVA lockers (room center 100% open!)
    for ry in (-1.65, +1.65):
        b.add_bulkhead_rib_ring(8.0, ry, FLOOR_H, cutaway_roof=cutaway_roof, emi_mat="oi_emi_amber")
    for sx in (-1.0, 1.0):
        # Vertical flush side-wall decon scanner louver strips
        b.chamfer_box((sx * 3.58, 0.0, 1.85), (0.14, 1.45, 2.40), cut=0.02, mat="oi_mil_olive_trim", bucket="mech")
        b.box((sx * 3.50, 0.0, 1.85), (0.04, 0.08, 2.10), "oi_emi_cyan", bucket="raw")
    b.include_part(mk.build_mk_switchgear_box, loc=(-3.32, -0.95, 0.30), rot_deg=(0.0, 0.0, 90.0), scale=0.86)
    b.include_part(mkl.build_mkl_fire_suppression_cabinet, loc=(-3.42, +1.85, 0.0), rot_deg=(0.0, 0.0, 90.0))
    b.include_part(mkh.build_mkh_eva_suit_locker_bay, loc=(+3.20, +0.25, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=0.90)

    # Wave 6D Tier-3 Armored Blast Airlock Mechanical & Pressure-Seal Detailing
    for sx in (-1.0, 1.0):
        t3.add_telescoping_hydraulic_piston(b, p0=(sx * 3.55, -3.45, 3.52), p1=(sx * 2.35, -3.45, 3.52), barrel_r=0.068, extend_frac=0.42, palette=OIM_TIER3_PALETTE)
        t3.add_ballistic_reactive_armor_tile(b, center=(sx * 2.95, -3.30, 1.35), width=0.72, height=0.46, thick=0.055, rot=(0.0, 0.0, math.pi), palette=OIM_TIER3_PALETTE)
        t3.add_keypad_access_terminal(b, center=(sx * 2.42, +3.62, 1.32), width=0.22, height=0.32, depth=0.055, rot=(0.0, 0.0, 0.0), palette=OIM_TIER3_PALETTE)
        t3.add_tie_down_d_ring_recess(b, center=(sx * 2.35, -1.65, 0.0), size=0.24, depth=0.04, palette=OIM_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 2.35, +3.52, 3.28), radius=0.095, height=0.24, rot=(math.pi, 0.0, 0.0), emitter_mat="emi_red" if sx < 0 else "emi_amber", palette=OIM_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(-3.55, +0.65, 2.35), pipe_r=0.065, bend_r=0.20, rot=(0.0, 0.0, 0.0), palette=OIM_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(-3.55, +0.65, 1.62), radius=0.16, stem_h=0.16, rot=(0.0, math.pi * 0.5, 0.0), palette=OIM_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(b, center=(+3.63, -2.15, 2.55), width=0.78, height=0.44, depth=0.07, rot=(0.0, 0.0, -math.pi * 0.5), palette=OIM_TIER3_PALETTE)

    b.add_ceiling_deck(8.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, emi_mat="oi_emi_amber")


# ---------------------------------------------------------------------------
# 5. `oim_stairwell_2story_8m` (8 × 8 × 8.0 m — 2-Story L-Stairwell Z=0 <-> +4 m)
# ---------------------------------------------------------------------------
def build_oim_stairwell_2story_8m(b: OutpostInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_l_stairwell_core(cutaway_roof=cutaway_roof)
    # Wave 6D Tier-3 Military Stairwell Hard-Surface Detailing (strictly clear of stair flights & portals!)
    t3.add_industrial_toggle_breaker_panel(b, center=(-3.63, -2.60, 1.48), width=0.42, height=0.30, rot=(0.0, 0.0, math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-3.63, -2.60, 5.48), width=0.42, height=0.30, rot=(0.0, 0.0, math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(-3.20, +3.63, 3.25), width=0.34, height=0.26, depth=0.10, rot=(0.0, 0.0, 0.0), palette=OIM_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(-3.20, +3.63, 7.25), width=0.34, height=0.26, depth=0.10, rot=(0.0, 0.0, 0.0), palette=OIM_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(b, center=(+1.75, +3.64, 3.32), width=0.95, height=0.38, depth=0.07, rot=(0.0, 0.0, 0.0), palette=OIM_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(b, center=(+1.75, +3.64, 7.32), width=0.95, height=0.38, depth=0.07, rot=(0.0, 0.0, 0.0), palette=OIM_TIER3_PALETTE)
    t3.add_gusset_bracket_rib(b, center=(-1.62, +1.62, 1.42), length=0.36, height=0.36, rot=(0.0, 0.0, math.pi), palette=OIM_TIER3_PALETTE)
    t3.add_recessed_hex_bolt_plate(b, center=(-1.62, +1.48, 0.42), width=0.22, height=0.30, rot=(math.pi * 0.5, 0.0, 0.0), palette=OIM_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(b, center=(-3.38, +3.38, 3.65), radius=0.09, height=0.22, rot=(math.pi, 0.0, 0.0), emitter_mat="emi_amber", palette=OIM_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(b, center=(-3.38, +3.38, 7.65), radius=0.09, height=0.22, rot=(math.pi, 0.0, 0.0), emitter_mat="emi_amber", palette=OIM_TIER3_PALETTE)


# ---------------------------------------------------------------------------
# 6. `oim_lift_shaft_2story_6m` (6 × 6 × 8.0 m — Glazed Base Elevator Shaft Z=0 <-> +4 m)
# ---------------------------------------------------------------------------
def build_oim_lift_shaft_2story_6m(b: OutpostInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(6.0, 6.0, z_top=0.0)
    # 2F landing threshold lip at Z=+4.0 m (-Y lobby apron)
    b.box((0.0, -2.35, 4.0 - 0.13), (5.36, 1.30, 0.26), "oi_mil_deck_floor", bucket="monolith")
    b.box((0.0, -1.72, 4.006), (2.8, 0.14, 0.018), "oi_mil_hazard_stripe", bucket="fine")

    # -Y wall: open lift landing portals at BOTH Z=0.0 AND Z=+4.0 m!
    for zl in (0.0, FLOOR_H):
        b.add_wall_with_openings(
            (0.0, -3.0 + WALL_T * 0.5, zl), 6.0, FLOOR_H, facing="-Y",
            openings=[{"pos": 0.0, "w": 2.6, "z0": 0.0, "z1": 2.8, "kind": "door"}],
            emi_mat="oi_emi_cyan",
        )
    # Armored open-mullioned panoramic rear (+Y) wall + solid reinforced side walls (-X, +X)
    b.add_wall_with_openings(
        (0.0, +3.0 - WALL_T * 0.5, 0.0), 6.0, 8.0, facing="+Y",
        openings=[{"pos": 0.0, "w": 3.8, "z0": 0.9, "z1": 7.2, "kind": "window", "mullions": 2}],
    )
    b.add_wall_with_openings((-3.0 + WALL_T * 0.5, 0.0, 0.0), 6.0, 8.0, facing="-X", openings=[])
    b.add_wall_with_openings((+3.0 - WALL_T * 0.5, 0.0, 0.0), 6.0, 8.0, facing="+X", openings=[])

    # Vertical heavy hydraulic guide rails, steel hoist cables & backlit floor-number strip
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 1.82, +0.45, 4.0), (0.24, 0.30, 7.7), cut=0.03, mat="oi_mil_armor_rib", bucket="struct")
        b.cylinder((sx * 2.12, +0.45, 4.0), 0.065, 7.6, "mk_chrome", segs=12, bucket="smooth")
        b.box((sx * 1.62, -1.42, 4.0), (0.05, 0.05, 7.4), "oi_emi_cyan", bucket="raw")

    # Walk-in armored elevator cab parked flush at Z=0.0 ready to board!
    b.include_part(mkl.build_mkl_glass_elevator_car_4m, loc=(0.0, +0.45, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 0.96))
    # Deck call panels beside both landing doors
    for zl in (0.0, FLOOR_H):
        b.add_atlas_screen((+1.85, -2.58, zl + 1.45), 0.42, 0.65, facing="-Y", tile=(2, 2), atlas_mat="mk_ui_screen")
        b.add_atlas_screen((0.0, -2.58, zl + 3.22), 1.40, 0.42, facing="-Y", tile=(1, 3), atlas_mat="mk_signage_plate")

    # Wave 6D Tier-3 Heavy Lift Shaft Mechanical & Control Detailing (zero glass, clear cab & landing zones!)
    for zl in (0.0, FLOOR_H):
        t3.add_sliding_door_track_and_seal(b, center=(0.0, -2.62, zl + 2.88), length=2.85, track_w=0.16, track_h=0.08, is_overhead=True, palette=OIM_TIER3_PALETTE)
        t3.add_keypad_access_terminal(b, center=(-1.85, -2.62, zl + 1.42), width=0.20, height=0.30, depth=0.05, rot=(0.0, 0.0, math.pi), palette=OIM_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(+1.85, -2.60, zl + 3.36), radius=0.09, height=0.22, rot=(math.pi, 0.0, 0.0), emitter_mat="emi_amber", palette=OIM_TIER3_PALETTE)
    for sx in (-1.0, 1.0):
        t3.add_telescoping_hydraulic_piston(b, p0=(sx * 2.38, +0.45, 0.05), p1=(sx * 2.38, +0.45, 1.85), barrel_r=0.075, extend_frac=0.45, palette=OIM_TIER3_PALETTE)
        t3.add_cable_gland_junction_box(b, center=(sx * 2.63, -0.75, 2.25), width=0.34, height=0.26, depth=0.10, rot=(0.0, 0.0, -sx * math.pi * 0.5), palette=OIM_TIER3_PALETTE)
        t3.add_cable_gland_junction_box(b, center=(sx * 2.63, -0.75, 6.25), width=0.34, height=0.26, depth=0.10, rot=(0.0, 0.0, -sx * math.pi * 0.5), palette=OIM_TIER3_PALETTE)
        t3.add_gusset_bracket_rib(b, center=(sx * 2.58, +0.45, 3.65), length=0.42, height=0.36, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0), palette=OIM_TIER3_PALETTE)
        t3.add_recessed_hex_bolt_plate(b, center=(sx * 2.63, +1.55, 4.10), width=0.36, height=0.30, rot=(math.pi * 0.5, 0.0, -sx * math.pi * 0.5), palette=OIM_TIER3_PALETTE)

    b.add_ceiling_deck(6.0, 6.0, z_top=8.0, cutaway_roof=cutaway_roof, emi_mat="oi_emi_cyan")


# ---------------------------------------------------------------------------
# 7. `oim_tactical_ops_command_16m` (16 × 16 × 8.0 m — 2-Story Hero Command Center!)
# ---------------------------------------------------------------------------
def build_oim_tactical_ops_command_16m(b: OutpostInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(16.0, 16.0, z_top=0.0)
    # Raised outer console ring platform (+0.18 m) around central sunken orbital war-table arena
    b.box((0.0, 0.0, 0.015), (9.4, 9.4, 0.03), "oi_mil_deck_walk", bucket="raw")
    b.ring((0.0, 0.0, 0.02), 4.65, 4.42, 0.04, "oi_emi_cyan", segs=36, bucket="raw")
    b.ring((0.0, 0.0, 0.025), 4.88, 4.68, 0.05, "oi_mil_armor_rib", segs=36, bucket="mech")

    # Perimeter 2-story walls:
    # -Y wall: ground portal (0,-8,0) AND 2F command catwalk portal (0,-8,+4.0)
    b.add_wall_with_openings((0.0, -8.0 + WALL_T * 0.5, 0.0), 16.0, FLOOR_H, facing="-Y",
                             openings=[{"pos": 0.0, "w": 3.4, "z0": 0.0, "z1": 3.1, "kind": "door"}], emi_mat="oi_emi_cyan")
    b.add_wall_with_openings((0.0, -8.0 + WALL_T * 0.5, FLOOR_H), 16.0, FLOOR_H, facing="-Y",
                             openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}], emi_mat="oi_emi_cyan")
    # -X & +X walls: solid on 1F (console alcoves), open 2F wing portals at Z=+4.0!
    for sx, fac in ((-1.0, "-X"), (+1.0, "+X")):
        b.add_wall_with_openings((sx * (8.0 - WALL_T * 0.5), 0.0, 0.0), 16.0, FLOOR_H, facing=fac, openings=[])
        b.add_wall_with_openings((sx * (8.0 - WALL_T * 0.5), 0.0, FLOOR_H), 16.0, FLOOR_H, facing=fac,
                                 openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}], emi_mat="oi_emi_cyan")
    # North (+Y) Monumental Panoramic Tactical War-Wall (8.0 m tall!)
    b.add_wall_with_openings((0.0, +8.0 - WALL_T * 0.5, 0.0), 16.0, 8.0, facing="+Y", openings=[])

    # Hero Multi-Tier 3D Holographic Orbital War-Table in Exact Center (0, 0, 0)
    b.cylinder((0.0, 0.0, 0.14), 2.55, 0.28, "oi_mil_armor_rib", segs=24, bucket="struct")
    b.cylinder((0.0, 0.0, 0.52), 2.15, 0.52, "oi_mil_wall_slate", segs=24, bucket="struct")
    b.cylinder((0.0, 0.0, 0.86), 2.48, 0.20, "oi_mil_armor_rib", segs=24, bucket="plate")
    b.ring((0.0, 0.0, 0.96), 2.38, 2.08, 0.06, "oi_mil_olive_trim", segs=24, bucket="mech")
    b.cylinder((0.0, 0.0, 0.94), 2.02, 0.05, "oi_mil_dark_recess", segs=24, bucket="raw")
    b.ring((0.0, 0.0, 0.98), 2.02, 1.90, 0.03, "oi_emi_cyan", segs=32, bucket="raw")
    # Radial control keyboard pods around table perimeter
    for k in range(8):
        ang = k * math.pi * 0.25
        kx, ky = math.cos(ang) * 2.28, math.sin(ang) * 2.28
        b.chamfer_box((kx, ky, 1.00), (0.72, 0.36, 0.08), cut=0.015, mat="oi_mil_armor_rib", bucket="fine", rot=(0.0, 0.0, ang + math.pi * 0.5))
        b.box((kx, ky, 1.045), (0.48, 0.16, 0.015), "oi_emi_amber" if k % 2 == 0 else "oi_emi_cyan", bucket="raw", rot=(0.0, 0.0, ang + math.pi * 0.5))
    # Glowing 3D Planetary + Orbital Fleet Hologram floating cleanly above the war-table!
    # Sleek armored projector lens dish & subtle thin holographic emitter rings (no chunky solid cylinder!)
    b.cylinder((0.0, 0.0, 1.02), 0.42, 0.12, "oi_mil_armor_rib", segs=20, bucket="mech")
    t3.add_holo_projector_emitter_lens(b, center=(0.0, 0.0, 1.04), radius=0.28, height=0.14, emitter_mat="emi_cyan", palette=OIM_TIER3_PALETTE)
    b.ring((0.0, 0.0, 1.09), 0.36, 0.24, 0.03, "oi_emi_cyan", segs=20, bucket="raw")
    b.ring((0.0, 0.0, 1.28), 0.56, 0.52, 0.02, "oi_holo_cyan", segs=28, bucket="raw")
    b.ring((0.0, 0.0, 1.52), 0.40, 0.36, 0.02, "oi_holo_cyan", segs=28, bucket="raw")
    b.sphere((0.0, 0.0, 1.96), 0.54, "oi_holo_cyan", u_segs=22, v_segs=16, bucket="raw")
    b.ring((0.0, 0.0, 1.96), 0.60, 0.57, 0.022, "oi_emi_cyan", segs=32, rot=(math.radians(10.0), 0.0, 0.0), bucket="raw")
    b.ring((0.0, 0.0, 1.96), 0.98, 0.91, 0.03, "oi_emi_cyan", segs=32, rot=(math.radians(18.0), math.radians(12.0), 0.0), bucket="raw")
    b.ring((0.0, 0.0, 1.96), 1.40, 1.33, 0.025, "oi_holo_amber", segs=36, rot=(math.radians(-22.0), math.radians(15.0), 0.0), bucket="raw")
    b.ring((0.0, 0.0, 1.96), 1.74, 1.68, 0.02, "oi_emi_cyan", segs=36, rot=(math.radians(8.0), math.radians(-10.0), 0.0), bucket="raw")
    # Floating tactical fleet markers around orbit
    for m_ang, m_r, m_z, m_mat in ((0.4, 1.15, 2.12, "oi_emi_amber"), (2.1, 1.48, 1.78, "oi_emi_cyan"), (4.2, 1.28, 2.24, "oi_emi_red"), (5.3, 1.55, 1.92, "oi_emi_amber")):
        b.chamfer_box((math.cos(m_ang) * m_r, math.sin(m_ang) * m_r, m_z), (0.18, 0.09, 0.06), cut=0.015, mat=m_mat, bucket="raw", rot=(0.0, 0.0, m_ang))

    # Curved outer ring of 6 tactical operator consoles + ergonomic chairs facing the holo-table!
    for deg in (-135.0, -90.0, -45.0, +45.0, +90.0, +135.0):
        rad = math.radians(deg)
        cx, cy = math.sin(rad) * 5.25, math.cos(rad) * 5.25
        # Face inward toward center (0, 0)
        yaw = -deg
        b.include_part(mk.build_mk_int_tactical_console, loc=(cx, cy, 0.0), rot_deg=(0.0, 0.0, yaw))
        ex, ey = math.sin(rad) * 4.15, math.cos(rad) * 4.15
        b.include_part(mk.build_mk_int_ergo_chair, loc=(ex, ey, 0.0), rot_deg=(0.0, 0.0, yaw + 180.0))

    # Sloped Monumental Tactical Wall Display Array across North (+Y) wall!
    b.chamfer_box((0.0, +7.22, 3.85), (11.6, 0.42, 4.6), cut=0.08, mat="oi_mil_armor_rib", bucket="struct")
    b.add_atlas_screen((0.0, +6.98, 4.15), 5.2, 3.1, facing="-Y", tile=(0, 0), atlas_mat="mk_ui_screen", tilt_deg=6.0)
    b.add_atlas_screen((-4.15, +7.02, 4.15), 2.55, 2.9, facing="-Y", tile=(1, 0), atlas_mat="mk_ui_screen", tilt_deg=6.0)
    b.add_atlas_screen((+4.15, +7.02, 4.15), 2.55, 2.9, facing="-Y", tile=(2, 0), atlas_mat="mk_ui_screen", tilt_deg=6.0)
    b.add_atlas_screen((0.0, +7.05, 6.45), 4.6, 0.88, facing="-Y", atlas_mat="mk_signage_plate", sign_key="restricted_access")
    b.include_part(mkh.build_mkh_tactical_briefing_wall_4m, loc=(0.0, +6.95, 0.0), rot_deg=(0.0, 0.0, 0.0))

    # Elevated 2F Commander Catwalk Gallery wrapping West, South & East perimeter at exact Z=+4.0 m!
    cw = 2.60
    # South catwalk (Y in [-7.68, -5.08], X in [-7.68, +7.68])
    b.box((0.0, -6.38, 4.0 - 0.13), (15.36, cw, 0.26), "oi_mil_deck_floor", bucket="monolith")
    # West catwalk (X in [-7.68, -5.08], Y in [-5.08, +5.40])
    b.box((-6.38, +0.16, 4.0 - 0.13), (cw, 10.48, 0.26), "oi_mil_deck_floor", bucket="monolith")
    # East catwalk (X in [+5.08, +7.68], Y in [-5.08, +1.70]) — stops cleanly at stair top landing!
    b.box((+6.38, -1.69, 4.0 - 0.13), (cw, 6.78, 0.26), "oi_mil_deck_floor", bucket="monolith")
    # Cantilevered Commander Overlook Pulpit jutting out over the war-table at South-Center 2F!
    b.chamfer_box((0.0, -4.55, 4.0 - 0.13), (4.2, 1.35, 0.26), cut=0.25, mat="oi_mil_armor_rib", bucket="struct")
    b.include_part(mk.build_mk_int_tactical_console, loc=(0.0, -4.45, 4.0), rot_deg=(0.0, 0.0, 180.0), scale=0.88)

    # Zero-glass tactical steel safety railings framing entire 2F Commander Catwalk!
    b.add_railing_run((-5.12, -5.08, 4.0), (-2.10, -5.08, 4.0), glass_mat="rail_bars", rail_mat="oi_mil_armor_rib")
    b.add_railing_run((+2.10, -5.08, 4.0), (+5.12, -5.08, 4.0), glass_mat="rail_bars", rail_mat="oi_mil_armor_rib")
    b.add_railing_run((-2.10, -3.90, 4.0), (+2.10, -3.90, 4.0), glass_mat="rail_bars", rail_mat="oi_emi_cyan")
    b.add_railing_run((-5.12, -5.08, 4.0), (-5.12, +5.35, 4.0), glass_mat="rail_bars", rail_mat="oi_mil_armor_rib")
    b.add_railing_run((+5.12, -5.08, 4.0), (+5.12, +1.70, 4.0), glass_mat="rail_bars", rail_mat="oi_mil_armor_rib")

    # Wave 6D Tier-3 Tactical Ops Command Center Hard-Surface Detailing (zero glass, clear floor & 2F catwalks!)
    for sx in (-1.0, 1.0):
        t3.add_cooling_fin_heatsink_block(b, center=(sx * 6.45, +7.56, 2.25), width=0.68, depth=0.14, height=0.88, fin_count=14, palette=OIM_TIER3_PALETTE)
        t3.add_industrial_toggle_breaker_panel(b, center=(sx * 7.63, -3.55, 1.52), width=0.46, height=0.32, rot=(0.0, 0.0, -sx * math.pi * 0.5), palette=OIM_TIER3_PALETTE)
        t3.add_cable_gland_junction_box(b, center=(sx * 7.63, +3.55, 1.56), width=0.36, height=0.28, depth=0.10, rot=(0.0, 0.0, -sx * math.pi * 0.5), palette=OIM_TIER3_PALETTE)
        t3.add_angled_louver_vent_grille(b, center=(sx * 7.63, 0.0, 3.25), width=1.40, height=0.42, depth=0.07, rot=(0.0, 0.0, -sx * math.pi * 0.5), palette=OIM_TIER3_PALETTE)
        t3.add_gusset_bracket_rib(b, center=(sx * 5.20, -5.08, 3.45), length=0.48, height=0.42, rot=(0.0, 0.0, math.pi * 0.5), palette=OIM_TIER3_PALETTE)
        t3.add_recessed_mfd_bezel_screen(b, center=(sx * 2.45, -7.62, 5.55), width=0.64, height=0.42, tile="military_radar", rot=(0.0, 0.0, math.pi), palette=OIM_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 2.02, -3.96, 4.02), radius=0.085, height=0.22, emitter_mat="emi_amber", palette=OIM_TIER3_PALETTE)

    # Internal steel access stair along NE wall climbing SOUTH from (+6.35, +7.10, 0.0) -> (+6.35, +1.70, +4.0)
    b.add_walkable_stair_flight(
        (+6.35, +7.10), 0.0, 4.0, 5.40, 1.85, rot_z_deg=180.0,
        tread_mat="oi_mil_grate_floor", stringer_mat="oi_mil_armor_rib", rail_mat="oi_mil_hazard_stripe", emi_mat="oi_emi_cyan",
        rail_left=False, rail_right=True, n_steps=18,
    )

    # Overhead circular tactical ring truss & chandelier over war-table
    if not cutaway_roof:
        b.ring((0.0, 0.0, 7.20), 4.6, 4.2, 0.34, "oi_mil_armor_rib", segs=32, bucket="struct")
        b.ring((0.0, 0.0, 7.02), 4.45, 4.30, 0.08, "oi_emi_cyan", segs=32, bucket="raw")
    b.add_ceiling_deck(16.0, 16.0, z_top=8.0, cutaway_roof=cutaway_roof, emi_mat="oi_emi_cool")


# ---------------------------------------------------------------------------
# 8. `oim_hangar_control_gallery_12m` (12 × 8 × 4.0 m — 2F Overlook Looking Down on Hangar!)
# ---------------------------------------------------------------------------
def build_oim_hangar_control_gallery_12m(b: OutpostInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(12.0, 8.0)
    b.add_grate_trench_strip((0.0, +0.6, 0.0), 1.25, 10.6, axis="X", emi_mat="oi_emi_cyan")

    # Hero Canted Open-Mullion Armored Observation Frame along -Y facing DOWN onto Hangar Bay 01 (ZERO glass!)
    # Low armored knee wall (Z = 0..0.78 m) + canted armored mullions + overhead sun-baffle visor
    b.box((0.0, -3.84, 0.39), (12.0, 0.34, 0.78), "oi_mil_wall_slate", bucket="monolith")
    b.chamfer_box((0.0, -3.76, 0.80), (11.6, 0.44, 0.12), cut=0.03, mat="oi_mil_armor_rib", bucket="struct")
    # Overhead angled visor header (canted outward at -Y for true Star Wars / Star Citizen flight control look!)
    b.chamfer_box((0.0, -4.08, 3.68), (12.0, 0.64, 0.62), cut=0.06, mat="oi_mil_armor_rib", bucket="struct")
    b.box((0.0, -3.72, 3.42), (10.8, 0.08, 0.06), "oi_emi_amber", bucket="raw")
    # Slim horizontal mid-transom tie-bar & upper sun-baffle fin (replaces translucent oi_glass_armored!)
    b.chamfer_box((0.0, -4.16, 3.28), (10.8, 0.22, 0.10), cut=0.02, mat="oi_mil_olive_trim", bucket="mech", rot=(math.radians(-9.0), 0.0, 0.0))
    # Heavy canted structural window mullions
    for mx in (-5.55, -2.75, 0.0, +2.75, +5.55):
        b.chamfer_box((mx, -4.03, 2.14), (0.22, 0.32, 2.74), cut=0.03, mat="oi_mil_armor_rib", bucket="struct", rot=(math.radians(-9.0), 0.0, 0.0))

    # Rear (+Y) & Side (-X, +X) walls with open 2.8×2.9 m portals!
    b.add_wall_with_openings((0.0, +4.0 - WALL_T * 0.5, 0.0), 12.0, FLOOR_H, facing="+Y",
                             openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}], emi_mat="oi_emi_cyan")
    b.add_wall_with_openings((-6.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="-X",
                             openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}], emi_mat="oi_emi_cyan")
    b.add_wall_with_openings((+6.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="+X",
                             openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}], emi_mat="oi_emi_cyan")

    # Flight-Control Console Desk Row facing straight out the angled Hangar Observation Frame (-Y)!
    for cx, tile in ((-3.4, (0, 0)), (0.0, (1, 0)), (+3.4, (2, 1))):
        b.include_part(mk.build_mk_int_tactical_console, loc=(cx, -2.55, 0.0), rot_deg=(0.0, 0.0, 180.0))
        b.include_part(mk.build_mk_int_ergo_chair, loc=(cx, -1.45, 0.0), rot_deg=(0.0, 0.0, 0.0))
        # Overhead angled telemetry monitor suspended above flight-control window frame
        if not cutaway_roof:
            b.add_atlas_screen((cx, -3.45, 3.12), 1.65, 0.56, facing="+Y", tile=tile, atlas_mat="mk_ui_screen", tilt_deg=-18.0)

    # Rear wall flight status boards flanking +Y doorway
    b.add_atlas_screen((-3.6, +3.60, 2.05), 2.4, 1.25, facing="-Y", tile=(3, 0), atlas_mat="mk_ui_screen")
    b.add_atlas_screen((+3.6, +3.60, 2.05), 2.4, 1.25, facing="-Y", atlas_mat="mk_signage_plate", sign_key="hangar_bay_01")

    # Wave 6D Tier-3 Hangar Control Gallery Flight-Ops Detailing (zero glass!)
    t3.add_grated_trench_frame(b, center=(0.0, +0.6, -0.022), length=7.6, width=1.10, depth=0.056, bar_pitch=0.16, palette=OIM_TIER3_PALETTE)
    for sx in (-1.0, 1.0):
        t3.add_angled_louver_vent_grille(b, center=(sx * 2.15, -3.65, 0.44), width=1.55, height=0.34, depth=0.06, rot=(0.0, 0.0, math.pi), palette=OIM_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 5.20, -3.55, 3.26), radius=0.09, height=0.22, rot=(math.pi, 0.0, 0.0), emitter_mat="emi_amber", palette=OIM_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-2.05, +3.63, 1.48), width=0.44, height=0.30, palette=OIM_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+2.05, +3.63, 1.50), width=0.34, height=0.26, depth=0.10, palette=OIM_TIER3_PALETTE)
    t3.add_recessed_mfd_bezel_screen(b, center=(-5.15, +3.62, 1.65), width=0.58, height=0.38, tile="nav_starchart", palette=OIM_TIER3_PALETTE)
    t3.add_recessed_hex_bolt_plate(b, center=(+5.15, +3.63, 1.45), width=0.38, height=0.28, rot=(math.pi * 0.5, 0.0, 0.0), palette=OIM_TIER3_PALETTE)

    b.add_ceiling_deck(12.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, emi_mat="oi_emi_cool")


# ---------------------------------------------------------------------------
# 9. `oim_barracks_bunkroom_12m` (12 × 8 × 4.0 m)
# ---------------------------------------------------------------------------
def build_oim_barracks_bunkroom_12m(b: OutpostInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(12.0, 8.0)
    b.add_grate_trench_strip((0.0, -0.4, 0.0), 1.10, 9.6, axis="X", emi_mat="oi_emi_warm")

    b.add_wall_with_openings((0.0, -4.0 + WALL_T * 0.5, 0.0), 12.0, FLOOR_H, facing="-Y",
                             openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}], emi_mat="oi_emi_warm")
    b.add_wall_with_openings((0.0, +4.0 - WALL_T * 0.5, 0.0), 12.0, FLOOR_H, facing="+Y", openings=[])
    b.add_wall_with_openings((-6.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="-X", openings=[])
    b.add_wall_with_openings((+6.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="+X", openings=[])

    # 4 Double-Stacked Recessed Military Bunk Pods along North (+Y) wall & West (-X) / East (+X) flanks!
    for bx in (-3.2, +3.2):
        b.include_part(mkl.build_mkl_sleep_bunk_pod_4m, loc=(bx, +2.85, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.96)
        # Personal footlockers neatly aligned in front of each bunk pod
        for fx in (-0.95, +0.95):
            b.chamfer_box((bx + fx, +1.55, 0.24), (0.88, 0.48, 0.48), cut=0.03, mat="oi_mil_olive_trim", bucket="mech")
            b.box((bx + fx, +1.30, 0.34), (0.28, 0.04, 0.06), "oi_mil_armor_rib", bucket="fine")

    # Privacy bulkhead partition fins separating bunk alcoves
    for px in (-5.6, 0.0, +5.6):
        b.chamfer_box((px, +2.55, 1.85), (0.24, 2.2, 3.6), cut=0.03, mat="oi_mil_armor_rib", bucket="struct")

    # Personal Armor Locker Banks along West (-X) and East (+X) walls!
    b.include_part(mkl.build_mkl_crew_locker_bank_4m, loc=(-5.02, -0.4, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=0.94)
    b.include_part(mkl.build_mkl_crew_locker_bank_4m, loc=(+5.02, -0.4, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=0.94)

    # Central Squad Briefing Bench & Tactical Gear Table (clear 1.6 m walk lanes all around!)
    b.chamfer_box((0.0, -0.65, 0.44), (2.8, 0.72, 0.12), cut=0.025, mat="oi_mil_armor_rib", bucket="plate")
    for lx in (-1.10, +1.10):
        b.box((lx, -0.65, 0.22), (0.14, 0.58, 0.44), "oi_mil_olive_trim", bucket="mech")
    # South wall flanking bunkroom status & roster terminals
    b.add_atlas_screen((-3.6, -3.58, 1.85), 1.5, 0.85, facing="+Y", tile=(2, 2), atlas_mat="mk_ui_screen")
    b.add_atlas_screen((+3.6, -3.58, 1.85), 1.5, 0.85, facing="+Y", tile=(1, 1), atlas_mat="mk_signage_plate")

    # Wave 6D Tier-3 Garrison Barracks Hard-Surface & Living Detailing
    t3.add_bullnose_slat_bench_deck(b, center=(0.0, -0.65, 0.51), length=2.72, depth=0.68, thick=0.048, slat_count=5, slat_mat="wood", palette=OIM_TIER3_PALETTE)
    t3.add_tufted_bolster_cushion(b, center=(-0.72, -0.65, 0.58), width=0.92, depth=0.52, thick=0.08, tufts_x=3, tufts_y=1, palette=OIM_TIER3_PALETTE)
    t3.add_tufted_bolster_cushion(b, center=(+0.72, -0.65, 0.58), width=0.92, depth=0.52, thick=0.08, tufts_x=3, tufts_y=1, palette=OIM_TIER3_PALETTE)
    for bx in (-3.2, +3.2):
        for fx in (-0.95, +0.95):
            t3.add_compression_latch_handle(b, center=(bx + fx, +1.30, 0.28), width=0.16, height=0.20, depth=0.036, palette=OIM_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(b, center=(0.0, +3.63, 3.25), width=1.40, height=0.38, depth=0.07, palette=OIM_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-2.25, -3.63, 1.48), width=0.40, height=0.28, rot=(0.0, 0.0, math.pi), palette=OIM_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+2.25, -3.63, 1.52), width=0.32, height=0.24, depth=0.10, rot=(0.0, 0.0, math.pi), palette=OIM_TIER3_PALETTE)

    b.add_ceiling_deck(12.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, emi_mat="oi_emi_warm")


# ---------------------------------------------------------------------------
# 10. `oim_armory_and_briefing_12m` (12 × 8 × 4.0 m)
# ---------------------------------------------------------------------------
def build_oim_armory_and_briefing_12m(b: OutpostInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(12.0, 8.0)
    b.add_grate_trench_strip((0.0, -0.2, 0.0), 1.40, 9.6, axis="X", emi_mat="oi_emi_amber")

    b.add_wall_with_openings((0.0, -4.0 + WALL_T * 0.5, 0.0), 12.0, FLOOR_H, facing="-Y",
                             openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}], emi_mat="oi_emi_amber")
    b.add_wall_with_openings((0.0, +4.0 - WALL_T * 0.5, 0.0), 12.0, FLOOR_H, facing="+Y", openings=[])
    b.add_wall_with_openings((-6.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="-X", openings=[])
    b.add_wall_with_openings((+6.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="+X", openings=[])

    # Hero Illuminated Weapon Racks flanking the Tactical Mission Briefing Wall along North (+Y) wall!
    b.include_part(mkh.build_mkh_tactical_briefing_wall_4m, loc=(0.0, +3.20, 0.0), rot_deg=(0.0, 0.0, 0.0))
    b.include_part(mkh.build_mkh_rifle_weapon_rack_4m, loc=(-3.75, +3.18, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.84)
    b.include_part(mkh.build_mkh_rifle_weapon_rack_4m, loc=(+3.75, +3.18, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.84)

    # Tactical Armor Workbenches & Armored Ammo Cages on West (-X) and East (+X) walls!
    b.include_part(mkh.build_mkh_armor_workbench_station, loc=(-5.12, +0.4, 0.0), rot_deg=(0.0, 0.0, 90.0))
    b.include_part(mkh.build_mkh_ammo_magazine_crate_bank, loc=(-4.95, -2.1, 0.0), rot_deg=(0.0, 0.0, 90.0))
    b.include_part(mkh.build_mkh_eva_suit_locker_bay, loc=(+5.05, +0.5, 0.0), rot_deg=(0.0, 0.0, -90.0))
    b.include_part(mkh.build_mkh_ammo_magazine_crate_bank, loc=(+4.95, -2.0, 0.0), rot_deg=(0.0, 0.0, -90.0))

    # Central Weapon Inspection & Briefing Island (cleanly clear of South door!)
    b.chamfer_box((0.0, +0.35, 0.45), (3.4, 1.30, 0.90), cut=0.06, mat="oi_mil_armor_rib", bucket="struct")
    b.box((0.0, +0.35, 0.92), (3.1, 1.05, 0.04), "oi_mil_olive_trim", bucket="plate")
    b.box((0.0, +0.35, 0.95), (2.7, 0.72, 0.016), "oi_emi_amber", bucket="raw")
    # Security weapon cage stanchions
    for sx in (-1.55, +1.55):
        b.box((sx, +0.35, 0.45), (0.14, 1.36, 0.92), "oi_mil_hazard_stripe", bucket="fine")

    # Wave 6D Tier-3 Military Armory Weapons-Rack & Ballistic Detailing
    for sx in (-1.0, 1.0):
        t3.add_ballistic_reactive_armor_tile(b, center=(sx * 3.25, -3.62, 1.85), width=0.68, height=0.48, thick=0.06, rot=(0.0, 0.0, math.pi), palette=OIM_TIER3_PALETTE)
        t3.add_recessed_drawer_pull_front(b, center=(sx * 0.85, -0.32, 0.56), width=0.72, height=0.22, palette=OIM_TIER3_PALETTE)
        t3.add_recessed_drawer_pull_front(b, center=(sx * 0.85, -0.32, 0.28), width=0.72, height=0.22, palette=OIM_TIER3_PALETTE)
        t3.add_tie_down_d_ring_recess(b, center=(sx * 2.85, -1.75, 0.0), size=0.24, depth=0.04, palette=OIM_TIER3_PALETTE)
    t3.add_recessed_mfd_bezel_screen(b, center=(-2.15, -3.62, 1.72), width=0.56, height=0.38, tile="military_radar", rot=(0.0, 0.0, math.pi), palette=OIM_TIER3_PALETTE)
    t3.add_keypad_access_terminal(b, center=(+2.15, -3.62, 1.42), width=0.22, height=0.32, rot=(0.0, 0.0, math.pi), palette=OIM_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-5.63, -0.95, 2.35), width=0.44, height=0.30, rot=(0.0, 0.0, math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(b, center=(0.0, +3.52, 3.45), radius=0.09, height=0.22, rot=(math.pi, 0.0, 0.0), emitter_mat="emi_red", palette=OIM_TIER3_PALETTE)

    b.add_ceiling_deck(12.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, emi_mat="oi_emi_cool")


# ---------------------------------------------------------------------------
# 11. `oim_reactor_power_core_12m` (12 × 12 × 8.0 m — 2-Story Glowing Fusion Reactor Core!)
# ---------------------------------------------------------------------------
def build_oim_reactor_power_core_12m(b: OutpostInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(12.0, 12.0, z_top=0.0)
    # Recessed octagonal reactor plinth pit
    b.cylinder((0.0, 0.0, 0.16), 3.15, 0.32, "oi_mil_armor_rib", segs=16, bucket="struct")
    b.ring((0.0, 0.0, 0.33), 3.22, 2.96, 0.06, "oi_mil_hazard_stripe", segs=16, bucket="mech")

    # Perimeter 2-story walls: -Y portal at BOTH Z=0.0 AND Z=+4.0 m!
    for zl in (0.0, FLOOR_H):
        b.add_wall_with_openings((0.0, -6.0 + WALL_T * 0.5, zl), 12.0, FLOOR_H, facing="-Y",
                                 openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}], emi_mat="oi_emi_cyan")
    b.add_wall_with_openings((0.0, +6.0 - WALL_T * 0.5, 0.0), 12.0, 8.0, facing="+Y", openings=[])
    b.add_wall_with_openings((-6.0 + WALL_T * 0.5, 0.0, 0.0), 12.0, 8.0, facing="-X", openings=[])
    b.add_wall_with_openings((+6.0 - WALL_T * 0.5, 0.0, 0.0), 12.0, 8.0, facing="+X", openings=[])

    # HERO TWO-STORY FUSION POWER CORE COLUMN (Z = 0.0 -> 8.0 m)
    # Layered translucent plasma containment core + inner filament + 8 vertical containment baffles!
    b.cylinder((0.0, 0.0, 4.0), 0.56, 7.2, "oi_emi_cyan", segs=24, bucket="raw")
    b.cylinder((0.0, 0.0, 4.0), 0.94, 7.2, "oi_holo_cyan", segs=24, bucket="raw")
    for bk in range(8):
        ba = bk * math.pi * 0.25
        b.chamfer_box((math.cos(ba) * 1.12, math.sin(ba) * 1.12, 4.0), (0.14, 0.22, 7.2), cut=0.02, mat="oi_mil_armor_rib", bucket="mech", rot=(0.0, 0.0, ba))
    # Open armored magnetic-containment collector cage rings (ZERO translucent glass!)
    for gz in (1.85, 3.28, 4.72, 6.15):
        b.ring((0.0, 0.0, gz), 1.32, 1.20, 0.08, "oi_mil_armor_rib", segs=24, bucket="mech")
    # 5 Heavy Toroidal Copper/Brass Magnetic Containment Coils stacked vertically!
    for cz in (1.15, 2.55, 4.00, 5.45, 6.85):
        b.ring((0.0, 0.0, cz), 1.92, 1.30, 0.36, "oi_mil_brass_coil", segs=24, bucket="struct")
        b.ring((0.0, 0.0, cz), 2.02, 1.86, 0.14, "oi_mil_armor_rib", segs=24, bucket="mech")
        b.ring((0.0, 0.0, cz + 0.19), 1.56, 1.46, 0.03, "oi_emi_amber", segs=24, bucket="raw")
    # 4 Vertical Heavy Armored Structural Pylons & Coolant Risers clamping the core!
    for k in range(4):
        ang = math.radians(45.0 + k * 90.0)
        px, py = math.cos(ang) * 1.98, math.sin(ang) * 1.98
        b.chamfer_box((px, py, 4.0), (0.48, 0.48, 7.6), cut=0.06, mat="oi_mil_armor_rib", bucket="struct", rot=(0.0, 0.0, ang))
        # Radial coolant manifold pipes arching out to wall condensers!
        wx, wy = math.cos(ang) * 5.2, math.sin(ang) * 5.2
        b.tube((px, py, 1.65), (wx, wy, 1.65), 0.16, "oi_mil_olive_trim", segs=12, bucket="smooth")
        b.tube((px, py, 6.35), (wx, wy, 6.35), 0.14, "oi_mil_brass_coil", segs=12, bucket="smooth")
        t3.add_machined_anchor_flange(b, center=(px, py, 0.32), outer_r=0.38, inner_r=0.22, height=0.10, palette=OIM_TIER3_PALETTE)

    # Wave 6D Tier-3 Fusion Reactor Cooling, Valve & Containment Hardware (zero glass!)
    for sx in (-1.0, 1.0):
        t3.add_cooling_fin_heatsink_block(b, center=(sx * 5.56, 0.0, 2.25), width=0.92, depth=0.18, height=1.15, fin_count=16, rot=(0.0, 0.0, -sx * math.pi * 0.5), palette=OIM_TIER3_PALETTE)
        t3.add_flanged_pipe_elbow_manifold(b, center=(sx * 2.85, +2.85, 0.95), pipe_r=0.085, bend_r=0.26, rot=(0.0, 0.0, sx * math.pi * 0.25), palette=OIM_TIER3_PALETTE)
        t3.add_rotary_handwheel_valve(b, center=(sx * 2.55, -2.55, 1.38), radius=0.18, stem_h=0.18, rot=(math.pi * 0.5, 0.0, sx * math.pi * 0.25), palette=OIM_TIER3_PALETTE)
        t3.add_braided_hose_loom(b, p0=(sx * 2.25, -2.15, 0.45), p1=(sx * 2.65, -2.35, 0.95), p2=(sx * 2.45, -2.25, 1.55), p3=(sx * 2.05, -2.05, 1.85), radius=0.026, strands=2, palette=OIM_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 3.62, -3.62, 4.02), radius=0.095, height=0.24, emitter_mat="emi_amber", palette=OIM_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-2.45, +5.62, 5.45), width=0.52, height=0.34, palette=OIM_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+2.45, +5.62, 5.48), width=0.38, height=0.28, depth=0.12, palette=OIM_TIER3_PALETTE)

    # Ground-floor coolant manifolds & diagnostic control consoles
    b.include_part(mk.build_mk_int_tactical_console, loc=(-3.4, -2.8, 0.0), rot_deg=(0.0, 0.0, -35.0))
    b.include_part(mk.build_mk_int_tactical_console, loc=(+3.4, -2.8, 0.0), rot_deg=(0.0, 0.0, +35.0))
    b.include_part(mk.build_mk_cryo_sphere_cluster, loc=(-4.2, +4.1, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.82)
    b.include_part(mk.build_mk_cryo_sphere_cluster, loc=(+4.2, +4.1, 0.0), rot_deg=(0.0, 0.0, 180.0), scale=0.82)

    # Upper 2F Steel-Grate Catwalk Ring at exact Z=+4.0 m wrapping ALL 4 walls around the glowing core!
    cw = 1.95
    # South catwalk (Y in [-5.68, -3.73])
    b.box((0.0, -4.70, 4.0 - 0.12), (11.36, cw, 0.24), "oi_mil_grate_floor", bucket="plate")
    # North catwalk (Y in [+3.73, +5.68])
    b.box((0.0, +4.70, 4.0 - 0.12), (11.36, cw, 0.24), "oi_mil_grate_floor", bucket="plate")
    # West catwalk (X in [-5.68, -3.73], Y in [-3.73, +3.73])
    b.box((-4.70, 0.0, 4.0 - 0.12), (cw, 7.46, 0.24), "oi_mil_grate_floor", bucket="plate")
    # East catwalk (X in [+3.73, +5.68], Y in [-3.73, -1.10]) — leaves full headroom over internal stair!
    b.box((+4.70, -2.42, 4.0 - 0.12), (cw, 2.63, 0.24), "oi_mil_grate_floor", bucket="plate")

    # Safety guardrails around entire 2F core catwalk ring
    b.add_railing_run((-3.73, -3.73, 4.0), (+3.73, -3.73, 4.0), rail_mat="oi_mil_hazard_stripe")
    b.add_railing_run((-3.73, +3.73, 4.0), (+3.73, +3.73, 4.0), rail_mat="oi_mil_hazard_stripe")
    b.add_railing_run((-3.73, -3.73, 4.0), (-3.73, +3.73, 4.0), rail_mat="oi_mil_hazard_stripe")
    b.add_railing_run((+3.73, -3.73, 4.0), (+3.73, -1.10, 4.0), rail_mat="oi_mil_hazard_stripe")

    # Internal maintenance stair climbing NORTH along East wall from (+4.72, -1.10, 0.0) -> (+4.72, +3.73, +4.0)!
    b.add_walkable_stair_flight(
        (+4.72, -1.10), 0.0, 4.0, 4.83, 1.65, rot_z_deg=0.0,
        tread_mat="oi_mil_grate_floor", stringer_mat="oi_mil_armor_rib", rail_mat="oi_mil_hazard_stripe", emi_mat="oi_emi_cyan",
        rail_left=True, rail_right=False, n_steps=16,
    )

    b.add_atlas_screen((0.0, +5.60, 5.8), 3.6, 1.4, facing="-Y", tile=(0, 3), atlas_mat="mk_ui_screen")
    b.add_ceiling_deck(12.0, 12.0, z_top=8.0, cutaway_roof=cutaway_roof, emi_mat="oi_emi_cyan")


# ---------------------------------------------------------------------------
# 12. `oim_medbay_and_triage_12m` (12 × 8 × 4.0 m)
# ---------------------------------------------------------------------------
def build_oim_medbay_and_triage_12m(b: OutpostInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(12.0, 8.0, mat="oi_mil_med_ceramic", walk_mat="oi_mil_deck_walk")
    b.box((0.0, 0.0, 0.012), (9.8, 0.14, 0.018), "oi_emi_cyan", bucket="raw")

    b.add_wall_with_openings(
        (0.0, -4.0 + WALL_T * 0.5, 0.0), 12.0, FLOOR_H, facing="-Y",
        openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}],
        wall_mat="oi_mil_med_ceramic", upper_mat="oi_mil_med_ceramic", trim_mat="oi_mil_med_teal", emi_mat="oi_emi_cyan",
    )
    b.add_wall_with_openings((0.0, +4.0 - WALL_T * 0.5, 0.0), 12.0, FLOOR_H, facing="+Y", openings=[],
                             wall_mat="oi_mil_med_ceramic", upper_mat="oi_mil_med_ceramic", trim_mat="oi_mil_med_teal")
    b.add_wall_with_openings((-6.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="-X", openings=[],
                             wall_mat="oi_mil_med_ceramic", upper_mat="oi_mil_med_ceramic", trim_mat="oi_mil_med_teal")
    b.add_wall_with_openings((+6.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="+X", openings=[],
                             wall_mat="oi_mil_med_ceramic", upper_mat="oi_mil_med_ceramic", trim_mat="oi_mil_med_teal")

    # 2 Hero Scanner Med-Beds with Overhead Articulated Surgical Ring Lamps & Privacy Glass Dividers!
    for mx in (-3.2, +3.2):
        b.include_part(mkl.build_mkl_medbay_scanner_bed, loc=(mx, +1.45, 0.0), rot_deg=(0.0, 0.0, 0.0))
        b.include_part(mkl.build_mkl_surgical_instrument_trolley, loc=(mx + 1.45, +0.90, 0.0), rot_deg=(0.0, 0.0, -25.0))
        # Overhead articulated surgical ring lamp (kept below cutaway roof line at Z=2.95 m!)
        b.ring((mx, +1.45, 2.88), 0.72, 0.58, 0.10, "oi_mil_med_ceramic", segs=24, bucket="smooth")
        b.ring((mx, +1.45, 2.82), 0.68, 0.60, 0.03, "oi_emi_cool", segs=24, bucket="raw")
        b.cylinder((mx, +1.45, 3.28), 0.055, 0.72, "mk_chrome", segs=10, bucket="smooth")
        b.add_atlas_screen((mx, +3.60, 2.05), 1.85, 1.00, facing="-Y", tile=(1, 3), atlas_mat="mk_ui_screen")

    # Opaque modular hygienic triage privacy divider between the two bays (ZERO glass!)
    b.chamfer_box((0.0, +1.8, 0.72), (0.12, 3.2, 1.44), cut=0.02, mat="oi_mil_med_ceramic", bucket="plate")
    b.chamfer_box((0.0, +1.8, 2.38), (0.14, 3.2, 0.24), cut=0.02, mat="oi_mil_med_teal", bucket="mech")
    b.box((0.0, +0.20, 1.35), (0.14, 0.14, 2.6), "oi_mil_med_teal", bucket="mech")
    t3.add_angled_louver_vent_grille(b, center=(0.0, +1.8, 1.86), width=2.60, height=0.68, depth=0.10, blade_count=7, rot=(0.0, 0.0, math.pi * 0.5), palette=OIM_TIER3_PALETTE)

    # Cryo-med supply cabinets & cryo stasis pod along East/West walls
    b.include_part(mkl.build_mkl_med_cabinet_wall_4m, loc=(-5.22, -0.4, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=0.92)
    b.include_part(mkl.build_mkl_cryo_stasis_pod, loc=(+4.75, -1.65, 0.0), rot_deg=(0.0, 0.0, -90.0))
    # Triage nurse workstation on SW flank
    b.include_part(mkl.build_mkl_personal_workstation_desk, loc=(-3.4, -2.55, 0.0), rot_deg=(0.0, 0.0, 180.0))

    # Wave 6D Tier-3 Military Field Medbay Telemetry & Supply Hardware (zero glass!)
    for mx in (-3.2, +3.2):
        t3.add_recessed_mfd_bezel_screen(b, center=(mx, +3.62, 1.32), width=0.56, height=0.36, tile="hull_diag", palette=OIM_TIER3_PALETTE)
        t3.add_cable_gland_junction_box(b, center=(mx + 1.15, +3.62, 1.45), width=0.30, height=0.24, depth=0.09, palette=OIM_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(+2.35, -3.63, 1.48), width=0.40, height=0.28, rot=(0.0, 0.0, math.pi), palette=OIM_TIER3_PALETTE)
    t3.add_keypad_access_terminal(b, center=(+5.62, +1.85, 1.42), width=0.20, height=0.30, rot=(0.0, 0.0, -math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    t3.add_recessed_hex_bolt_plate(b, center=(-5.62, +2.35, 1.55), width=0.36, height=0.28, rot=(math.pi * 0.5, 0.0, math.pi * 0.5), palette=OIM_TIER3_PALETTE)

    b.add_ceiling_deck(12.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, roof_mat="oi_mil_med_ceramic", emi_mat="oi_emi_cool")


# ---------------------------------------------------------------------------
# 13. `oim_mess_hall_canteen_12m` (12 × 8 × 4.0 m)
# ---------------------------------------------------------------------------
def build_oim_mess_hall_canteen_12m(b: OutpostInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(12.0, 8.0)

    b.add_wall_with_openings((0.0, -4.0 + WALL_T * 0.5, 0.0), 12.0, FLOOR_H, facing="-Y",
                             openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}], emi_mat="oi_emi_warm")
    b.add_wall_with_openings((0.0, +4.0 - WALL_T * 0.5, 0.0), 12.0, FLOOR_H, facing="+Y", openings=[])
    b.add_wall_with_openings((-6.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="-X", openings=[])
    b.add_wall_with_openings((+6.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="+X", openings=[])

    # Rear Galley Serving Counter & Kitchenette along North (+Y) wall!
    b.include_part(mkl.build_mkl_hab_galley_kitchenette_4m, loc=(-2.0, +3.18, 0.0), rot_deg=(0.0, 0.0, 0.0))
    b.include_part(mkl.build_mkl_hab_galley_kitchenette_4m, loc=(+2.0, +3.18, 0.0), rot_deg=(0.0, 0.0, 0.0))
    # Front canteen serving counter pass bar with glowing sneeze-guard strip
    b.chamfer_box((0.0, +1.85, 0.50), (6.4, 0.72, 1.00), cut=0.04, mat="oi_mil_armor_rib", bucket="struct")
    b.box((0.0, +1.85, 1.02), (6.5, 0.80, 0.06), "oi_mil_wall_upper", bucket="plate")
    b.box((0.0, +1.48, 0.88), (6.0, 0.04, 0.05), "oi_emi_warm", bucket="raw")
    # Beverage & ration dispensers on West/East flanks
    b.include_part(mkl.build_mkl_vending_dispenser_unit, loc=(-5.05, +2.35, 0.0), rot_deg=(0.0, 0.0, 90.0))
    b.include_part(mkl.build_mkl_vending_dispenser_unit, loc=(+5.05, +2.35, 0.0), rot_deg=(0.0, 0.0, -90.0))

    # 4 Bolted Alloy Military Mess Tables with Integrated Fold-Out Benches (clear central aisle!)
    for tx in (-3.35, +3.35):
        for ty in (-1.95, +0.05):
            # Heavy central pedestal legs + chamfered brushed alloy tabletop
            b.chamfer_box((tx, ty, 0.76), (2.45, 0.92, 0.08), cut=0.025, mat="oi_mil_wall_upper", bucket="plate")
            for lx in (-0.85, +0.85):
                b.box((tx + lx, ty, 0.37), (0.14, 0.52, 0.74), "oi_mil_armor_rib", bucket="mech")
                # Cross-bar bench supports + bolted benches on both sides
                b.box((tx + lx, ty, 0.24), (0.10, 1.56, 0.08), "oi_mil_armor_rib", bucket="mech")
            for sy in (-0.72, +0.72):
                b.chamfer_box((tx, ty + sy, 0.45), (2.30, 0.32, 0.06), cut=0.015, mat="oi_mil_olive_trim", bucket="plate")
                t3.add_bullnose_slat_bench_deck(b, center=(tx, ty + sy, 0.485), length=2.24, depth=0.30, thick=0.036, slat_count=3, slat_mat="wood", palette=OIM_TIER3_PALETTE)
            # Warm overhead pendant lamp hanging cleanly above each mess table (visible even in cutaway!)
            if not cutaway_roof:
                b.include_part(mk.build_mk_pendant_cage_lamp, loc=(tx, ty, 3.62), rot_deg=(0.0, 0.0, 0.0))

    # Wave 6D Tier-3 Garrison Mess Hall Galley & Fixture Detailing
    for dx in (-2.1, -0.7, +0.7, +2.1):
        t3.add_recessed_drawer_pull_front(b, center=(dx, +1.48, 0.56), width=0.95, height=0.26, palette=OIM_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(b, center=(-2.65, +3.63, 3.22), width=1.45, height=0.40, depth=0.07, palette=OIM_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(b, center=(+2.65, +3.63, 3.22), width=1.45, height=0.40, depth=0.07, palette=OIM_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-5.63, -0.95, 1.50), width=0.42, height=0.30, rot=(0.0, 0.0, math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+5.63, -0.95, 1.52), width=0.34, height=0.26, depth=0.10, rot=(0.0, 0.0, -math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    t3.add_recessed_hex_bolt_plate(b, center=(+2.35, -3.63, 1.45), width=0.36, height=0.26, rot=(math.pi * 0.5, 0.0, math.pi), palette=OIM_TIER3_PALETTE)

    b.add_atlas_screen((0.0, +3.60, 2.75), 3.2, 0.80, facing="-Y", tile=(2, 3), atlas_mat="mk_signage_plate")
    b.add_ceiling_deck(12.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, emi_mat="oi_emi_warm")


# ---------------------------------------------------------------------------
# 14. `oim_guard_tower_interior_8m` (8 × 8 × 4.0 m — 3F 360° Panoramic Observatory!)
# ---------------------------------------------------------------------------
def build_oim_guard_tower_interior_8m(b: OutpostInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(8.0, 8.0)
    b.ring((0.0, 0.0, 0.02), 2.55, 2.38, 0.03, "oi_emi_amber", segs=24, bucket="raw")

    # -Y access wall with lift/stair portal (2.6×2.8 m) + panoramic open-mullioned glazing frames
    b.add_wall_with_openings(
        (0.0, -4.0 + WALL_T * 0.5, 0.0), 8.0, FLOOR_H, facing="-Y",
        openings=[
            {"pos": -2.75, "w": 1.6, "z0": 1.0, "z1": 3.2, "kind": "window", "mullions": 1},
            {"pos":  0.0,  "w": 2.6, "z0": 0.0, "z1": 2.8, "kind": "door"},
            {"pos": +2.75, "w": 1.6, "z0": 1.0, "z1": 3.2, "kind": "window", "mullions": 1},
        ],
        emi_mat="oi_emi_amber",
    )
    # 360-degree Open-Mullioned Armored Observation Belt around North (+Y), West (-X) & East (+X) (ZERO glass!)
    for origin, fac in (((0.0, +4.0 - WALL_T * 0.5, 0.0), "+Y"), ((-4.0 + WALL_T * 0.5, 0.0, 0.0), "-X"), ((+4.0 - WALL_T * 0.5, 0.0, 0.0), "+X")):
        b.add_wall_with_openings(
            origin, 8.0, FLOOR_H, facing=fac,
            openings=[{"pos": 0.0, "w": 6.6, "z0": 0.95, "z1": 3.35, "kind": "window", "mullions": 3}],
        )

    # Curved 270-degree Perimeter Radar / Air-Defense Console Ring facing out the panoramic windows!
    for deg in (-90.0, -45.0, 0.0, +45.0, +90.0):
        rad = math.radians(deg)
        cx, cy = math.sin(rad) * 2.65, math.cos(rad) * 2.65
        b.include_part(mk.build_mk_int_tactical_console, loc=(cx, cy, 0.0), rot_deg=(0.0, 0.0, 180.0 - deg), scale=0.82)
    b.include_part(mk.build_mk_int_ergo_chair, loc=(0.0, +1.55, 0.0), rot_deg=(0.0, 0.0, 180.0))
    b.include_part(mk.build_mk_int_ergo_chair, loc=(-1.45, +0.35, 0.0), rot_deg=(0.0, 0.0, 90.0))

    # Central Holographic Airspace Tracking Pedestal
    b.include_part(mk.build_mk_int_holo_pedestal, loc=(0.0, -0.35, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.72)
    t3.add_holo_projector_emitter_lens(b, center=(0.0, -0.35, 0.98), radius=0.18, height=0.10, emitter_mat="emi_amber", palette=OIM_TIER3_PALETTE)
    b.ring((0.0, -0.35, 1.38), 0.72, 0.66, 0.025, "oi_emi_amber", segs=24, bucket="raw")
    b.sphere((0.0, -0.35, 1.38), 0.22, "oi_holo_amber", u_segs=14, v_segs=10, bucket="raw")

    # Wave 6D Tier-3 Watchtower Observatory Tactical Detailing (zero glass!)
    t3.add_angled_louver_vent_grille(b, center=(0.0, +3.64, 0.50), width=1.80, height=0.38, depth=0.06, palette=OIM_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-2.75, -3.63, 0.55), width=0.44, height=0.28, rot=(0.0, 0.0, math.pi), palette=OIM_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+2.75, -3.63, 0.56), width=0.34, height=0.24, depth=0.10, rot=(0.0, 0.0, math.pi), palette=OIM_TIER3_PALETTE)
    for sx in (-1.0, 1.0):
        t3.add_fresnel_strobe_beacon(b, center=(sx * 3.35, +3.35, 3.56), radius=0.09, height=0.22, rot=(math.pi, 0.0, 0.0), emitter_mat="emi_red", palette=OIM_TIER3_PALETTE)
        t3.add_recessed_hex_bolt_plate(b, center=(sx * 3.55, -3.55, 2.15), width=0.32, height=0.32, rot=(math.pi * 0.5, 0.0, math.pi * 0.5 if sx < 0 else -math.pi * 0.5), palette=OIM_TIER3_PALETTE)

    b.add_ceiling_deck(8.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, emi_mat="oi_emi_amber")


# ---------------------------------------------------------------------------
# 15. `oim_comms_server_vault_8m` (8 × 8 × 4.0 m)
# ---------------------------------------------------------------------------
def build_oim_comms_server_vault_8m(b: OutpostInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    # Raised translucent / grated cryogenic cable subfloor with glowing fiber-optic channels underneath!
    b.add_floor_slab(8.0, 8.0, z_top=-0.16, mat="oi_mil_dark_recess", walk_mat=None)
    # Glowing cyan underfloor fiber-optic conduit lines visible through perforated deck grates!
    for fx in (-1.2, 0.0, +1.2):
        b.box((fx, 0.0, -0.10), (0.14, 7.2, 0.06), "oi_emi_cyan", bucket="raw")
    b.box((0.0, 0.0, -0.02), (7.6, 7.6, 0.04), "oi_mil_grate_floor", bucket="plate")

    b.add_wall_with_openings((0.0, -4.0 + WALL_T * 0.5, 0.0), 8.0, FLOOR_H, facing="-Y",
                             openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}], emi_mat="oi_emi_cyan")
    b.add_wall_with_openings((0.0, +4.0 - WALL_T * 0.5, 0.0), 8.0, FLOOR_H, facing="+Y", openings=[])
    b.add_wall_with_openings((-4.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="-X", openings=[])
    b.add_wall_with_openings((+4.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="+X", openings=[])

    # 6 Cryogenic Server Rack Towers flanking left & right aisles (clear 2.6 m central aisle!)
    for sx in (-1.0, 1.0):
        for ry in (-1.55, +0.15, +1.85):
            rx = sx * 2.75
            b.chamfer_box((rx, ry, 1.38), (1.15, 1.28, 2.76), cut=0.04, mat="oi_mil_armor_rib", bucket="struct")
            b.box((rx - sx * 0.56, ry, 1.40), (0.06, 1.06, 2.38), "oi_mil_dark_recess", bucket="raw")
            # Blinking server blade rows (alternating cyan & emerald status LEDs!)
            for bz in range(10):
                z_led = 0.42 + bz * 0.21
                b.box((rx - sx * 0.59, ry, z_led), (0.04, 0.94, 0.05), "oi_mil_wall_slate", bucket="fine")
                lmat = "oi_emi_cyan" if (bz + int(ry > 0)) % 3 != 0 else "oi_emi_green"
                b.box((rx - sx * 0.61, ry + 0.26, z_led), (0.025, 0.28, 0.022), lmat, bucket="raw")
                b.box((rx - sx * 0.61, ry - 0.30, z_led), (0.025, 0.14, 0.022), "oi_emi_amber" if bz == 4 else lmat, bucket="raw")
            # Overhead cryogenic coolant manifold tube entering rack crown
            b.cylinder((rx, ry, 3.15), 0.10, 0.85, "oi_mil_wall_upper", segs=10, bucket="smooth")

    # Central Cryptographic Mainframe Console on North (+Y) wall
    b.include_part(mk.build_mk_int_tactical_console, loc=(0.0, +2.95, 0.0), rot_deg=(0.0, 0.0, 0.0))
    b.add_atlas_screen((0.0, +3.60, 2.25), 2.2, 1.15, facing="-Y", tile=(3, 1), atlas_mat="mk_ui_screen")

    # Wave 6D Tier-3 Cryogenic Server Vault Thermal & Cable Loom Detailing
    t3.add_grated_trench_frame(b, center=(0.0, -0.45, -0.024), length=4.8, width=1.25, depth=0.056, bar_pitch=0.14, rot=(0.0, 0.0, math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    for sx in (-1.0, 1.0):
        t3.add_cooling_fin_heatsink_block(b, center=(sx * 2.75, +0.15, 2.92), width=0.88, depth=0.18, height=0.28, fin_count=16, rot=(0.0, 0.0, -sx * math.pi * 0.5), palette=OIM_TIER3_PALETTE)
        t3.add_braided_hose_loom(b, p0=(sx * 2.75, -1.55, 2.78), p1=(sx * 3.15, -1.55, 3.25), p2=(sx * 3.25, -0.80, 3.45), p3=(sx * 3.55, -0.80, 3.60), radius=0.024, strands=2, palette=OIM_TIER3_PALETTE)
        t3.add_cable_gland_junction_box(b, center=(sx * 3.63, -2.75, 1.52), width=0.34, height=0.26, depth=0.10, rot=(0.0, 0.0, -sx * math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-2.25, -3.63, 1.48), width=0.44, height=0.30, rot=(0.0, 0.0, math.pi), palette=OIM_TIER3_PALETTE)
    t3.add_keypad_access_terminal(b, center=(+2.25, -3.63, 1.42), width=0.20, height=0.30, rot=(0.0, 0.0, math.pi), palette=OIM_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(b, center=(0.0, +3.63, 3.35), width=1.60, height=0.36, depth=0.07, palette=OIM_TIER3_PALETTE)

    b.add_ceiling_deck(8.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, emi_mat="oi_emi_cyan")


# ---------------------------------------------------------------------------
# 16. `oim_security_brig_8m` (8 × 8 × 4.0 m)
# ---------------------------------------------------------------------------
def build_oim_security_brig_8m(b: OutpostInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(8.0, 8.0)
    b.box((0.0, +0.45, 0.012), (7.1, 0.22, 0.018), "oi_mil_hazard_stripe", bucket="fine")

    b.add_wall_with_openings((0.0, -4.0 + WALL_T * 0.5, 0.0), 8.0, FLOOR_H, facing="-Y",
                             openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}], emi_mat="oi_emi_red")
    b.add_wall_with_openings((0.0, +4.0 - WALL_T * 0.5, 0.0), 8.0, FLOOR_H, facing="+Y", openings=[])
    b.add_wall_with_openings((-4.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="-X", openings=[])
    b.add_wall_with_openings((+4.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="+X", openings=[])

    # 2 Recessed Armored Detention Cells along North (+Y) wall separated by thick reinforced divider!
    b.box((0.0, +2.30, FLOOR_H * 0.5), (0.34, 2.80, FLOOR_H - 0.12), "oi_mil_wall_slate", bucket="monolith")
    for sx in (-1.0, 1.0):
        cx = sx * 1.88
        # Heavy force-field emitter header & vertical jambs
        b.chamfer_box((cx, +0.92, 3.05), (3.40, 0.36, 0.28), cut=0.04, mat="oi_mil_armor_rib", bucket="struct")
        b.box((cx, +0.92, 2.88), (3.10, 0.08, 0.06), "oi_emi_red", bucket="raw")
        # Opaque glowing cyan energy force-field emitter bars (ZERO translucent alpha!)
        for bz in (0.45, 0.90, 1.35, 1.80, 2.25, 2.65):
            b.box((cx, +0.92, bz), (3.15, 0.055, 0.035), "oi_emi_cyan", bucket="raw")
        # Inmate bolted steel bunk bench & recessed sanitation alcove inside cell
        b.chamfer_box((cx, +3.18, 0.48), (2.25, 0.85, 0.14), cut=0.02, mat="oi_mil_armor_rib", bucket="plate")
        b.box((cx, +3.18, 0.58), (2.10, 0.76, 0.08), "oi_mil_bunk_fabric", bucket="smooth")
        b.box((cx, +3.55, 2.45), (1.4, 0.06, 0.08), "oi_emi_amber", bucket="raw")
        t3.add_fresnel_strobe_beacon(b, center=(cx, +0.86, 3.22), radius=0.085, height=0.20, emitter_mat="emi_red", palette=OIM_TIER3_PALETTE)
        t3.add_angled_louver_vent_grille(b, center=(cx, +3.63, 3.15), width=0.88, height=0.32, depth=0.06, palette=OIM_TIER3_PALETTE)

    # Guard Security Watch Desk & Weapon Locker on West-South flank (clear of South entry door!)
    b.include_part(mk.build_mk_int_tactical_console, loc=(-2.35, -1.65, 0.0), rot_deg=(0.0, 0.0, 145.0), scale=0.86)
    b.include_part(mk.build_mk_int_ergo_chair, loc=(-2.85, -2.55, 0.0), rot_deg=(0.0, 0.0, -35.0))
    b.include_part(mk.build_mk_int_wall_cabinet, loc=(+3.32, -1.65, 0.0), rot_deg=(0.0, 0.0, -90.0))
    b.add_atlas_screen((+3.58, -0.30, 2.15), 1.45, 0.78, facing="-X", tile=(1, 3), atlas_mat="mk_signage_plate")

    # Wave 6D Tier-3 Detention Security Brig Interlock & Control Hardware
    t3.add_keypad_access_terminal(b, center=(0.0, +0.88, 1.45), width=0.22, height=0.32, palette=OIM_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(0.0, +0.88, 2.12), width=0.30, height=0.28, palette=OIM_TIER3_PALETTE)
    t3.add_ballistic_reactive_armor_tile(b, center=(+3.62, -0.30, 1.15), width=0.62, height=0.42, thick=0.055, rot=(0.0, 0.0, -math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    t3.add_recessed_mfd_bezel_screen(b, center=(+3.62, -2.75, 1.65), width=0.52, height=0.36, tile="military_radar", rot=(0.0, 0.0, -math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(-3.63, -0.35, 1.55), width=0.32, height=0.26, depth=0.10, rot=(0.0, 0.0, math.pi * 0.5), palette=OIM_TIER3_PALETTE)

    b.add_ceiling_deck(8.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, emi_mat="oi_emi_cool")


# ---------------------------------------------------------------------------
# 17. `oim_hangar_mech_bay_12m` (12 × 8 × 4.0 m — Open Hangar Bay + Rear Spine Door!)
# ---------------------------------------------------------------------------
def build_oim_hangar_mech_bay_12m(b: OutpostInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(12.0, 8.0)
    # Recessed oil/coolant service pit & yellow hangar safety bay markings
    b.add_grate_trench_strip((0.0, -0.8, 0.0), 2.4, 4.6, axis="X", emi_mat="oi_emi_amber")
    b.box((0.0, -3.72, 0.012), (8.6, 0.36, 0.020), "oi_mil_hazard_stripe", bucket="fine")

    # Wide 8.4×3.55 m Open Hangar Bay Front (-Y) facing straight onto Flight Deck!
    b.add_wall_with_openings(
        (0.0, -4.0 + WALL_T * 0.5, 0.0), 12.0, FLOOR_H, facing="-Y",
        openings=[{"pos": 0.0, "w": 8.4, "z0": 0.0, "z1": 3.55, "kind": "door"}],
        emi_mat="oi_emi_amber",
    )
    # Rear (+Y) wall with 2.8×2.9 m personnel doorway straight into military corridor spine!
    b.add_wall_with_openings(
        (0.0, +4.0 - WALL_T * 0.5, 0.0), 12.0, FLOOR_H, facing="+Y",
        openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}],
        emi_mat="oi_emi_cyan",
    )
    b.add_wall_with_openings((-6.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="-X", openings=[])
    b.add_wall_with_openings((+6.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="+X", openings=[])

    # Hero Hangar Mechanical Dressing: Spare Thruster Service Cradle, Welding Bot Arm, Tool Benches & Gantry Hoist!
    b.include_part(mkh.build_mkh_thruster_service_cradle, loc=(-2.85, +0.25, 0.0), rot_deg=(0.0, 0.0, 18.0))
    b.include_part(mkh.build_mkh_welding_bot_arm_pedestal, loc=(+3.15, -0.55, 0.0), rot_deg=(0.0, 0.0, -35.0))
    b.include_part(mkf.build_mkf_tool_workbench_4m, loc=(-4.95, +1.2, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=0.92)
    b.include_part(mkh.build_mkh_ordnance_loader_pallet, loc=(+4.45, +2.05, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=0.88)
    b.include_part(mk.build_mk_int_tactical_console, loc=(-3.15, +3.05, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.85)
    # Overhead steel crane rail beam + suspended gantry trolley hoist
    b.chamfer_box((0.0, -0.65, 3.52), (11.2, 0.34, 0.30), cut=0.03, mat="oi_mil_hazard_stripe", bucket="struct")
    if not cutaway_roof:
        b.include_part(mk.build_mk_gantry_trolley_hoist, loc=(-1.2, -0.65, 3.45), rot_deg=(0.0, 0.0, 0.0), scale=0.72)

    # Wave 6D Tier-3 Hangar Mech Bay Hydraulic, Tie-Down & Service Rig Detailing
    t3.add_grated_trench_frame(b, center=(0.0, -0.8, -0.022), length=4.2, width=1.85, depth=0.056, bar_pitch=0.16, palette=OIM_TIER3_PALETTE)
    for sx in (-1.0, 1.0):
        t3.add_tie_down_d_ring_recess(b, center=(sx * 3.15, -2.55, 0.0), size=0.26, depth=0.042, palette=OIM_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 4.55, -3.58, 3.32), radius=0.10, height=0.24, rot=(math.pi, 0.0, 0.0), emitter_mat="emi_amber", palette=OIM_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(+5.55, -1.85, 2.35), pipe_r=0.072, bend_r=0.22, rot=(0.0, 0.0, math.pi), palette=OIM_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(+5.55, -1.85, 1.55), radius=0.16, stem_h=0.16, rot=(0.0, -math.pi * 0.5, 0.0), palette=OIM_TIER3_PALETTE)
    t3.add_braided_hose_loom(b, p0=(+5.58, -1.85, 2.25), p1=(+5.28, -2.15, 1.95), p2=(+5.32, -2.45, 1.45), p3=(+5.58, -2.65, 1.15), radius=0.024, strands=2, palette=OIM_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-5.63, -2.15, 1.52), width=0.46, height=0.32, rot=(0.0, 0.0, math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(b, center=(+3.35, +3.63, 3.22), width=1.45, height=0.38, depth=0.07, palette=OIM_TIER3_PALETTE)

    b.add_atlas_screen((+3.35, +3.60, 2.15), 2.1, 0.95, facing="-Y", tile=(0, 1), atlas_mat="mk_signage_plate")
    b.add_ceiling_deck(12.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, emi_mat="oi_emi_amber")


# ---------------------------------------------------------------------------
# 18. `oim_interior_wall_bulkhead_cap_8m` (8 × 1.2 × 4.0 m — Sealed Void-Proof End-Cap!)
# ---------------------------------------------------------------------------
def build_oim_interior_wall_bulkhead_cap_8m(b: OutpostInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.box((0.0, 0.0, -0.14), (8.0, 1.2, 0.28), "oi_mil_deck_floor", bucket="monolith")
    # Solid opaque armored pressure bulkhead backing wall (Z = 0..4.0 m)
    b.box((0.0, +0.34, FLOOR_H * 0.5), (8.0, 0.52, FLOOR_H), "oi_mil_wall_slate", bucket="monolith")
    # Recessed blast-hatch pressure door detail (closed emergency maintenance seal, richly detailed!)
    b.chamfer_box((0.0, -0.02, 1.55), (2.6, 0.26, 2.75), cut=0.05, mat="oi_mil_armor_rib", bucket="struct")
    b.chamfer_box((0.0, -0.12, 1.55), (2.1, 0.14, 2.35), cut=0.04, mat="oi_mil_olive_trim", bucket="plate")
    b.box((0.0, -0.19, 0.22), (2.2, 0.06, 0.22), "oi_mil_hazard_stripe", bucket="fine")
    b.box((0.0, -0.16, 2.98), (2.0, 0.08, 0.08), "oi_emi_amber", bucket="raw")
    # Flanking structural ribs, vertical hydraulic pipes & fire suppression cabinet
    for sx in (-2.45, +2.45):
        b.chamfer_box((sx, -0.08, FLOOR_H * 0.5), (0.42, 0.56, FLOOR_H - 0.10), cut=0.05, mat="oi_mil_armor_rib", bucket="struct")
    b.include_part(mkl.build_mkl_fire_suppression_cabinet, loc=(-3.25, -0.18, 0.0), rot_deg=(0.0, 0.0, 0.0))
    b.include_part(mk.build_mk_conduit_riser_4m, loc=(+3.25, -0.06, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.95)
    b.add_atlas_screen((0.0, -0.21, 1.85), 1.35, 0.65, facing="-Y", tile=(3, 3), atlas_mat="mk_signage_plate")

    # Wave 6D Tier-3 Sealed Pressure Bulkhead Latch, Valve & Fastener Detailing
    t3.add_rotary_handwheel_valve(b, center=(0.0, -0.21, 1.15), radius=0.18, stem_h=0.14, rot=(math.pi * 0.5, 0.0, 0.0), palette=OIM_TIER3_PALETTE)
    t3.add_compression_latch_handle(b, center=(+0.78, -0.20, 1.28), width=0.18, height=0.24, depth=0.042, palette=OIM_TIER3_PALETTE)
    for hz in (0.75, 2.35):
        t3.add_hinge_knuckle_pin(b, center=(-1.05, -0.18, hz), length=0.34, leaf_w=0.10, palette=OIM_TIER3_PALETTE)
    t3.add_keypad_access_terminal(b, center=(+1.75, +0.06, 1.42), width=0.20, height=0.30, palette=OIM_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(b, center=(-1.75, +0.06, 2.55), width=0.68, height=0.34, depth=0.06, palette=OIM_TIER3_PALETTE)
    t3.add_recessed_hex_bolt_plate(b, center=(+1.75, +0.06, 2.55), width=0.42, height=0.32, rot=(math.pi * 0.5, 0.0, 0.0), palette=OIM_TIER3_PALETTE)
    t3.add_rivet_seam_strip(b, p0=(-2.15, +0.06, 3.45), p1=(+2.15, +0.06, 3.45), width=0.06, pitch=0.15, up=(0.0, -1.0, 0.0), palette=OIM_TIER3_PALETTE)

    if not cutaway_roof:
        b.box((0.0, 0.0, FLOOR_H - 0.14), (8.0, 1.2, 0.28), "oi_mil_wall_slate", bucket="monolith")


# ---------------------------------------------------------------------------
# 19. `oim_elevator_shaft_modular_4m` (4 × 4 × 4.0 m — Universal Landing Shaft!)
#     Works in BOTH Multi-Story Buildings AND Multi-Deck Starships!
# ---------------------------------------------------------------------------
def build_oim_elevator_shaft_modular_4m(b: OutpostInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    # Flush -Y boarding threshold sill apron ONLY (leaving central 3.28×3.28 m vertical shaftway 100% OPEN for cab!)
    b.box((0.0, -1.78, -0.14), (4.0, 0.44, 0.28), "oi_mil_deck_floor", bucket="monolith")
    b.box((0.0, -1.58, 0.008), (2.40, 0.12, 0.018), "oi_mil_hazard_stripe", bucket="fine")
    # Perimeter steel structural ring beams at floor & ceiling (framing the open shaftway cleanly)
    for z_ring in (-0.14, FLOOR_H - 0.14):
        b.box((0.0, +1.84, z_ring), (4.0, 0.32, 0.28), "oi_mil_armor_rib", bucket="struct")
        for sx in (-1.0, 1.0):
            b.box((sx * 1.84, 0.0, z_ring), (0.32, 4.0, 0.28), "oi_mil_armor_rib", bucket="struct")

    # Front (-Y) landing wall: 100% FLUSH framed armored sliding elevator doorway (2.2 × 2.7 m)!
    b.add_wall_with_openings(
        (0.0, -2.0 + WALL_T * 0.5, 0.0), 4.0, FLOOR_H, facing="-Y",
        openings=[{"pos": 0.0, "w": 2.20, "z0": 0.0, "z1": 2.70, "kind": "door"}],
        emi_mat="oi_emi_cyan",
    )
    # Recessed retracted brushed-titanium sliding door pockets tucked inside the -Y wall!
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 1.18, -1.76, 1.35), (0.22, 0.12, 2.66), cut=0.02, mat="oi_mil_wall_upper", bucket="plate")
        b.box((sx * 1.06, -1.76, 1.35), (0.04, 0.14, 2.50), "oi_mil_hazard_stripe", bucket="fine")
    # Flush glowing overhead floor-indicator header (`L1 HANGAR / L2 OPS / L5 TOWER HQ`) + side call-button panel!
    b.chamfer_box((0.0, -1.96, 3.16), (2.56, 0.12, 0.52), cut=0.025, mat="oi_mil_armor_rib", bucket="struct")
    b.add_atlas_screen((0.0, -2.02, 3.16), 2.15, 0.38, facing="-Y", atlas_mat="mk_signage_plate", sign_key="sector_07_transit")
    # Exterior-facing call-button panel on right (+X) jamb (flush at Y=-2.02!)
    b.chamfer_box((+1.48, -1.96, 1.38), (0.34, 0.10, 0.62), cut=0.02, mat="oi_mil_armor_rib", bucket="mech")
    b.add_atlas_screen((+1.48, -2.02, 1.38), 0.24, 0.46, facing="-Y", tile=(2, 2), atlas_mat="mk_ui_screen")
    b.box((+1.48, -2.025, 1.66), (0.14, 0.02, 0.04), "oi_emi_cyan", bucket="raw")
    b.box((+1.48, -2.025, 1.10), (0.14, 0.02, 0.04), "oi_emi_amber", bucket="raw")

    # Rear (+Y) armored panoramic observation window wall + solid reinforced side walls (-X, +X)
    b.add_wall_with_openings(
        (0.0, +2.0 - WALL_T * 0.5, 0.0), 4.0, FLOOR_H, facing="+Y",
        openings=[{"pos": 0.0, "w": 2.40, "z0": 0.45, "z1": 3.55, "kind": "window", "mullions": 1}],
        emi_mat=None,
    )
    b.add_wall_with_openings((-2.0 + WALL_T * 0.5, 0.0, 0.0), 4.0, FLOOR_H, facing="-X", openings=[])
    b.add_wall_with_openings((+2.0 - WALL_T * 0.5, 0.0, 0.0), 4.0, FLOOR_H, facing="+X", openings=[])

    # Vertical heavy hydraulic guide rails, chrome guide pistons, hoist cables & glowing cyan shaft chase strips!
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 1.56, 0.0, FLOOR_H * 0.5), (0.18, 0.26, FLOOR_H - 0.04), cut=0.02, mat="oi_mil_armor_rib", bucket="struct")
        b.cylinder((sx * 1.56, +0.32, FLOOR_H * 0.5), 0.055, FLOOR_H - 0.04, "mk_chrome", segs=12, bucket="smooth")
        b.cylinder((sx * 1.56, -0.32, FLOOR_H * 0.5), 0.032, FLOOR_H - 0.04, "oi_mil_olive_trim", segs=10, bucket="smooth")
        b.box((sx * 1.46, -1.32, FLOOR_H * 0.5), (0.04, 0.04, FLOOR_H - 0.16), "oi_emi_cyan", bucket="raw")
        # Wave 6D Tier-3 Elevator Landing Shaft Mechanical & Safety Detailing (100% clear of central 3.1m cab bay!)
        t3.add_telescoping_hydraulic_piston(b, p0=(sx * 1.62, +0.85, 0.20), p1=(sx * 1.62, +0.85, 1.75), barrel_r=0.048, extend_frac=0.42, palette=OIM_TIER3_PALETTE)
        t3.add_cable_gland_junction_box(b, center=(sx * 1.64, -0.88, 2.35), width=0.28, height=0.22, depth=0.08, rot=(0.0, 0.0, -sx * math.pi * 0.5), palette=OIM_TIER3_PALETTE)
        t3.add_recessed_hex_bolt_plate(b, center=(sx * 1.64, +0.85, 3.25), width=0.34, height=0.28, rot=(math.pi * 0.5, 0.0, -sx * math.pi * 0.5), palette=OIM_TIER3_PALETTE)
        t3.add_rivet_seam_strip(b, p0=(sx * 1.65, -1.42, 0.35), p1=(sx * 1.65, -1.42, 3.65), width=0.05, pitch=0.14, up=(-sx, 0.0, 0.0), palette=OIM_TIER3_PALETTE)
        t3.add_gusset_bracket_rib(b, center=(sx * 1.62, 0.0, 3.55), length=0.26, height=0.28, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0), palette=OIM_TIER3_PALETTE)
    t3.add_sliding_door_track_and_seal(b, center=(0.0, -1.78, 2.78), length=2.60, track_w=0.14, track_h=0.075, is_overhead=True, palette=OIM_TIER3_PALETTE)
    t3.add_keypad_access_terminal(b, center=(-1.50, -1.98, 1.38), width=0.20, height=0.30, depth=0.05, palette=OIM_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-1.50, -1.98, 2.18), width=0.34, height=0.24, palette=OIM_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(b, center=(-1.52, -1.96, 3.22), radius=0.085, height=0.20, emitter_mat="emi_amber", palette=OIM_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(b, center=(+1.52, -1.96, 3.22), radius=0.085, height=0.20, emitter_mat="emi_cyan", palette=OIM_TIER3_PALETTE)


# ---------------------------------------------------------------------------
# 20. `oim_elevator_shaft_riser_4m` (4 × 4 × 4.0 m — Closed Express Vertical Riser!)
# ---------------------------------------------------------------------------
def build_oim_elevator_shaft_riser_4m(b: OutpostInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    # Structural open perimeter collars at bottom & top (100% open vertical core for moving cab!)
    for z_ring in (-0.14, FLOOR_H - 0.14):
        for sy in (-1.0, 1.0):
            b.box((0.0, sy * 1.84, z_ring), (4.0, 0.32, 0.28), "oi_mil_armor_rib", bucket="struct")
        for sx in (-1.0, 1.0):
            b.box((sx * 1.84, 0.0, z_ring), (0.32, 4.0, 0.28), "oi_mil_armor_rib", bucket="struct")

    # Front (-Y) & Rear (+Y) open-mullioned vertical viewing slit walls (zero glass, zero unplugged portals!)
    for sy, fac in ((-1.0, "-Y"), (+1.0, "+Y")):
        b.add_wall_with_openings(
            (0.0, sy * (2.0 - WALL_T * 0.5), 0.0), 4.0, FLOOR_H, facing=fac,
            openings=[{"pos": 0.0, "w": 2.10, "z0": 0.25, "z1": 3.75, "kind": "window", "mullions": 1}],
            emi_mat=None,
        )
    b.add_wall_with_openings((-2.0 + WALL_T * 0.5, 0.0, 0.0), 4.0, FLOOR_H, facing="-X", openings=[])
    b.add_wall_with_openings((+2.0 - WALL_T * 0.5, 0.0, 0.0), 4.0, FLOOR_H, facing="+X", openings=[])

    # Continuous vertical heavy guide rails, chrome hydraulic rods & cyan shaft guide strips
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 1.56, 0.0, FLOOR_H * 0.5), (0.18, 0.26, FLOOR_H), cut=0.02, mat="oi_mil_armor_rib", bucket="struct")
        b.cylinder((sx * 1.56, +0.32, FLOOR_H * 0.5), 0.055, FLOOR_H, "mk_chrome", segs=12, bucket="smooth")
        b.cylinder((sx * 1.56, -0.32, FLOOR_H * 0.5), 0.032, FLOOR_H, "oi_mil_olive_trim", segs=10, bucket="smooth")
        b.box((sx * 1.46, -1.32, FLOOR_H * 0.5), (0.04, 0.04, FLOOR_H - 0.10), "oi_emi_cyan", bucket="raw")
        b.box((sx * 1.46, +1.32, FLOOR_H * 0.5), (0.04, 0.04, FLOOR_H - 0.10), "oi_emi_amber", bucket="raw")
        # Wave 6D Tier-3 Express Elevator Riser Guide & Structural Detailing (100% clear of 3.0m cab core!)
        t3.add_telescoping_hydraulic_piston(b, p0=(sx * 1.62, -0.82, 0.25), p1=(sx * 1.62, -0.82, 1.85), barrel_r=0.048, extend_frac=0.45, palette=OIM_TIER3_PALETTE)
        t3.add_telescoping_hydraulic_piston(b, p0=(sx * 1.62, +0.82, 2.15), p1=(sx * 1.62, +0.82, 3.75), barrel_r=0.048, extend_frac=0.45, palette=OIM_TIER3_PALETTE)
        t3.add_cable_gland_junction_box(b, center=(sx * 1.64, +0.82, 1.10), width=0.30, height=0.24, depth=0.08, rot=(0.0, 0.0, -sx * math.pi * 0.5), palette=OIM_TIER3_PALETTE)
        t3.add_angled_louver_vent_grille(b, center=(sx * 1.64, -0.82, 2.85), width=0.68, height=0.34, depth=0.06, rot=(0.0, 0.0, -sx * math.pi * 0.5), palette=OIM_TIER3_PALETTE)
        t3.add_recessed_hex_bolt_plate(b, center=(sx * 1.64, 0.0, 0.85), width=0.36, height=0.28, rot=(math.pi * 0.5, 0.0, -sx * math.pi * 0.5), palette=OIM_TIER3_PALETTE)
        t3.add_recessed_hex_bolt_plate(b, center=(sx * 1.64, 0.0, 3.15), width=0.36, height=0.28, rot=(math.pi * 0.5, 0.0, -sx * math.pi * 0.5), palette=OIM_TIER3_PALETTE)
        t3.add_rivet_seam_strip(b, p0=(sx * 1.65, -1.36, 0.25), p1=(sx * 1.65, -1.36, 3.75), width=0.05, pitch=0.14, up=(-sx, 0.0, 0.0), palette=OIM_TIER3_PALETTE)
        t3.add_rivet_seam_strip(b, p0=(sx * 1.65, +1.36, 0.25), p1=(sx * 1.65, +1.36, 3.75), width=0.05, pitch=0.14, up=(-sx, 0.0, 0.0), palette=OIM_TIER3_PALETTE)
        t3.add_gusset_bracket_rib(b, center=(sx * 1.62, 0.0, 3.58), length=0.26, height=0.28, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0), palette=OIM_TIER3_PALETTE)
        t3.add_braided_hose_loom(b, p0=(sx * 1.62, +0.82, 1.24), p1=(sx * 1.56, +1.08, 1.55), p2=(sx * 1.56, +1.12, 2.05), p3=(sx * 1.62, +0.82, 2.15), radius=0.018, strands=2, palette=OIM_TIER3_PALETTE)


# ---------------------------------------------------------------------------
# 21. `oim_elevator_cab_interactive` (2.9 × 2.9 × 3.1 m — Movable Physicalized Lift Cab!)
# ---------------------------------------------------------------------------
def build_oim_elevator_cab_interactive(b: OutpostInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    # Heavy reinforced alloy floor chassis (top walking deck at exact Z = 0.0!)
    b.chamfer_box((0.0, 0.0, -0.10), (2.86, 2.86, 0.20), cut=0.03, mat="oi_mil_armor_rib", bucket="struct")
    b.box((0.0, 0.0, -0.004), (2.46, 2.46, 0.018), "oi_mil_grate_floor", bucket="plate")
    b.box((0.0, -1.34, 0.004), (2.18, 0.14, 0.016), "oi_mil_hazard_stripe", bucket="fine")
    # Glowing perimeter deck trim inside cab
    for sx in (-1.0, 1.0):
        b.box((sx * 1.24, 0.0, 0.012), (0.035, 2.40, 0.016), "oi_emi_cyan", bucket="raw")

    # 4 corner brushed-titanium vertical structural stanchions (Z = 0..2.92 m)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.chamfer_box((sx * 1.32, sy * 1.32, 1.46), (0.20, 0.20, 2.92), cut=0.03, mat="oi_mil_armor_rib", bucket="struct")

    # Side armored panels (-X, +X) with brushed handrails & illuminated floor-selector control panel!
    for sx in (-1.0, 1.0):
        b.box((sx * 1.36, 0.0, 0.56), (0.10, 2.52, 1.12), "oi_mil_wall_slate", bucket="plate")
        b.box((sx * 1.36, 0.0, 1.92), (0.08, 2.48, 1.56), "oi_mil_wall_upper", bucket="plate")
        # Brushed steel passenger handrail along both sides
        b.tube((sx * 1.22, -1.05, 0.96), (sx * 1.22, +1.05, 0.96), 0.028, "mk_chrome", segs=10, bucket="smooth")
        # External guide-shoe brackets riding shaft I-beams at X = ±1.48
        for gz in (0.22, 2.74):
            b.chamfer_box((sx * 1.44, 0.0, gz), (0.14, 0.36, 0.24), cut=0.02, mat="oi_mil_hazard_stripe", bucket="mech")

    # Interior illuminated Deck-Selector UI Panel on right (+X) cab wall near door!
    b.chamfer_box((+1.26, -0.78, 1.38), (0.08, 0.42, 0.72), cut=0.015, mat="oi_mil_armor_rib", bucket="mech")
    b.add_atlas_screen((+1.21, -0.78, 1.38), 0.32, 0.56, facing="-X", tile=(1, 2), atlas_mat="mk_ui_screen")
    # Front (-Y) open boarding portal frame + retracted slim inner sliding cab door edges
    b.chamfer_box((0.0, -1.34, 2.74), (2.82, 0.22, 0.34), cut=0.03, mat="oi_mil_armor_rib", bucket="struct")
    b.box((0.0, -1.24, 2.58), (2.12, 0.04, 0.04), "oi_emi_cyan", bucket="raw")
    for sx in (-1.0, 1.0):
        b.box((sx * 1.16, -1.32, 1.28), (0.14, 0.10, 2.52), "oi_mil_olive_trim", bucket="mech")

    # Open panoramic rear observation frame (+Y) with slim mullions & horizontal safety bars (ZERO translucent glass!)
    b.box((0.0, +1.36, 0.36), (2.52, 0.12, 0.72), "oi_mil_wall_slate", bucket="plate")
    for mx in (-0.72, +0.72):
        b.chamfer_box((mx, +1.36, 1.66), (0.10, 0.14, 1.92), cut=0.018, mat="oi_mil_armor_rib", bucket="mech")
    for rz in (1.32, 2.28):
        b.tube((-1.20, +1.36, rz), (+1.20, +1.36, rz), 0.020, "mk_chrome", segs=10, bucket="smooth")
    b.tube((-1.12, +1.22, 0.96), (+1.12, +1.22, 0.96), 0.028, "mk_chrome", segs=10, bucket="smooth")

    # Wave 6D Tier-3 Interactive Elevator Cab Tactile Interior & Roof Rigging Detailing (zero glass!)
    t3.add_sliding_door_track_and_seal(b, center=(0.0, -1.32, 2.66), length=2.45, track_w=0.14, track_h=0.07, is_overhead=True, palette=OIM_TIER3_PALETTE)
    t3.add_keypad_access_terminal(b, center=(+1.29, -0.22, 1.38), width=0.20, height=0.30, depth=0.045, rot=(0.0, 0.0, -math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    t3.add_recessed_mfd_bezel_screen(b, center=(-1.29, -0.35, 1.56), width=0.46, height=0.32, tile="nav_starchart", rot=(0.0, 0.0, math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-1.29, +0.55, 1.56), width=0.38, height=0.26, rot=(0.0, 0.0, math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(b, center=(0.0, +1.31, 0.40), width=1.60, height=0.34, depth=0.06, palette=OIM_TIER3_PALETTE)
    for sx in (-1.0, 1.0):
        t3.add_rivet_seam_strip(b, p0=(sx * 1.30, -1.10, 1.12), p1=(sx * 1.30, +1.10, 1.12), width=0.05, pitch=0.12, up=(-sx, 0.0, 0.0), palette=OIM_TIER3_PALETTE)
        t3.add_recessed_hex_bolt_plate(b, center=(sx * 1.30, +0.55, 0.55), width=0.36, height=0.28, rot=(math.pi * 0.5, 0.0, -sx * math.pi * 0.5), palette=OIM_TIER3_PALETTE)
        t3.add_tie_down_d_ring_recess(b, center=(sx * 0.96, +0.96, 0.0), size=0.20, depth=0.036, palette=OIM_TIER3_PALETTE)
        t3.add_cable_gland_junction_box(b, center=(sx * 1.29, +0.82, 2.38), width=0.26, height=0.20, depth=0.08, rot=(0.0, 0.0, -sx * math.pi * 0.5), palette=OIM_TIER3_PALETTE)

    # Overhead illuminated cab roof canopy + hydraulic suspension crosshead yoke!
    if not cutaway_roof:
        b.chamfer_box((0.0, 0.0, 2.94), (2.88, 2.88, 0.18), cut=0.03, mat="oi_mil_armor_rib", bucket="struct")
        b.box((0.0, 0.0, 2.84), (1.80, 1.80, 0.03), "oi_emi_cool", bucket="raw")
        b.chamfer_box((0.0, 0.0, 3.06), (2.76, 0.36, 0.12), cut=0.02, mat="oi_mil_olive_trim", bucket="mech")
        t3.add_machined_anchor_flange(b, center=(0.0, 0.0, 3.04), outer_r=0.26, inner_r=0.12, height=0.08, palette=OIM_TIER3_PALETTE)


# ---------------------------------------------------------------------------
# 22. `oim_hangar_access_airlock_12m` (12 × 8 × 4.0 m — Direct Ship-Hangar -> Base Airlock!)
# ---------------------------------------------------------------------------
def build_oim_hangar_access_airlock_12m(b: OutpostInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(12.0, 8.0)
    # Wide recessed hangar-to-base central grate deck & hazard thresholds at BOTH doors!
    b.box((0.0, -3.55, 0.010), (6.4, 0.60, 0.020), "oi_mil_hazard_stripe", bucket="fine")
    b.box((0.0, +3.55, 0.010), (3.4, 0.42, 0.020), "oi_mil_hazard_stripe", bucket="fine")
    b.add_grate_trench_strip((0.0, 0.0, 0.0), 2.50, 6.4, axis="Y", emi_mat="oi_emi_amber")

    # Front (-Y) Hangar-Facing Wall: Wide 5.8×3.45 m Blast Mouth + flanking armored windows overlooking Hangar Bay!
    b.add_wall_with_openings(
        (0.0, -4.0 + WALL_T * 0.5, 0.0), 12.0, FLOOR_H, facing="-Y",
        openings=[
            {"pos": -4.45, "w": 2.0, "z0": 1.05, "z1": 2.95, "kind": "window", "mullions": 1},
            {"pos":  0.00, "w": 5.8, "z0": 0.00, "z1": 3.45, "kind": "door"},
            {"pos": +4.45, "w": 2.0, "z0": 1.05, "z1": 2.95, "kind": "window", "mullions": 1},
        ],
        emi_mat="oi_emi_amber",
    )
    # Rear (+Y) Base-Facing Wall: 100% FLUSH 2.8×2.9 m armored interior blast doorway (ZERO pop-out!)
    b.add_wall_with_openings(
        (0.0, +4.0 - WALL_T * 0.5, 0.0), 12.0, FLOOR_H, facing="+Y",
        openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}],
        emi_mat="oi_emi_cyan",
    )
    b.add_wall_with_openings((-6.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="-X", openings=[])
    b.add_wall_with_openings((+6.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="+X", openings=[])

    # Retracted heavy hangar blast-door leaves parked flush against front (-Y) piers
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 3.18, -3.50, 1.72), (0.68, 0.24, 3.40), cut=0.04, mat="oi_mil_armor_rib", bucket="struct")
        b.box((sx * 2.86, -3.50, 1.72), (0.08, 0.28, 3.18), "oi_mil_hazard_stripe", bucket="mech")
        b.box((sx * 3.12, -4.08, 2.85), (0.20, 0.16, 0.42), "oi_emi_cyan", bucket="raw")

    # 100% FLUSH Back-Wall (+Y) Interior Doorway Header, Illuminated `HANGAR BAY 01` Sign & Security Keypads!
    b.chamfer_box((0.0, +3.68, 3.36), (3.60, 0.14, 0.56), cut=0.03, mat="oi_mil_armor_rib", bucket="struct")
    b.add_atlas_screen((0.0, +3.60, 3.36), 2.55, 0.44, facing="-Y", atlas_mat="mk_signage_plate", sign_key="hangar_bay_01")
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 1.68, +3.68, 1.65), (0.28, 0.16, 3.30), cut=0.03, mat="oi_mil_armor_rib", bucket="struct")
        b.box((sx * 1.53, +3.60, 1.65), (0.04, 0.04, 2.55), "oi_emi_cyan", bucket="raw")
        b.add_atlas_screen((sx * 3.65, +3.60, 2.05), 2.10, 1.05, facing="-Y", tile=(0, 1) if sx < 0 else (3, 0), atlas_mat="mk_ui_screen")

    # Flight-crew EVA & Pilot Gear Locker Bays, Flight-Line Check-In Console & Fire Suppression tucked on ±X walls!
    b.include_part(mkh.build_mkh_eva_suit_locker_bay, loc=(-5.15, +0.45, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=0.94)
    b.include_part(mkl.build_mkl_fire_suppression_cabinet, loc=(-5.38, -2.25, 0.0), rot_deg=(0.0, 0.0, 90.0))
    b.include_part(mk.build_mk_int_tactical_console, loc=(+4.75, +0.35, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=0.88)
    b.include_part(mk.build_mk_switchgear_box, loc=(+5.30, -2.10, 0.30), rot_deg=(0.0, 0.0, -90.0), scale=0.88)

    # Wave 6D Tier-3 Hangar Access Blast Airlock Mechanical & Security Detailing
    for sx in (-1.0, 1.0):
        t3.add_telescoping_hydraulic_piston(b, p0=(sx * 4.45, -3.50, 3.55), p1=(sx * 3.15, -3.50, 3.55), barrel_r=0.065, extend_frac=0.40, palette=OIM_TIER3_PALETTE)
        t3.add_ballistic_reactive_armor_tile(b, center=(sx * 3.18, -3.35, 1.48), width=0.58, height=0.44, thick=0.055, rot=(0.0, 0.0, math.pi), palette=OIM_TIER3_PALETTE)
        t3.add_keypad_access_terminal(b, center=(sx * 2.15, +3.62, 1.40), width=0.22, height=0.32, palette=OIM_TIER3_PALETTE)
        t3.add_tie_down_d_ring_recess(b, center=(sx * 2.85, -1.75, 0.0), size=0.24, depth=0.04, palette=OIM_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 2.35, +3.52, 3.28), radius=0.095, height=0.22, rot=(math.pi, 0.0, 0.0), emitter_mat="emi_amber", palette=OIM_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(-5.56, +2.35, 2.35), pipe_r=0.068, bend_r=0.20, palette=OIM_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(-5.56, +2.35, 1.62), radius=0.16, stem_h=0.16, rot=(0.0, math.pi * 0.5, 0.0), palette=OIM_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(b, center=(+5.63, +2.35, 2.55), width=0.92, height=0.42, depth=0.07, rot=(0.0, 0.0, -math.pi * 0.5), palette=OIM_TIER3_PALETTE)

    b.add_ceiling_deck(12.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, emi_mat="oi_emi_amber")


# ---------------------------------------------------------------------------
# 23. `oim_control_tower_hq_bridge_16m` (14.4 × 12.4 × 4.6 m — Panoramic Tower HQ Bridge!)
#     Crowning Base Command Bridge inside `m45_garrison_control_tower_32m` & `m45_command_monolith_56m`!
# ---------------------------------------------------------------------------
def build_oim_control_tower_hq_bridge_16m(b: OutpostInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    hx, hy, ch = 7.10, 6.10, 1.90
    ceil_h = 4.55
    sill_h = 0.96
    win_top = 3.88

    # Octagonal chamfered deck ring (leaves open vertical elevator shaft bay X:-1.65..+1.65, Y:+0.35..+3.65!)
    # Front main command floor slab (Y in [-6.10, +0.35], X in [-7.10, +7.10] trimmed at corners)
    b.box((0.0, -2.88, -0.14), (11.6, 6.45, 0.28), "oi_mil_deck_floor", bucket="monolith")
    # Left & right panoramic side floor decks flanking the rear elevator core (Y in [-4.20, +4.20])
    b.box((-4.42, +0.0, -0.14), (5.36, 8.40, 0.28), "oi_mil_deck_floor", bucket="monolith")
    b.box((+4.42, +0.0, -0.14), (5.36, 8.40, 0.28), "oi_mil_deck_floor", bucket="monolith")
    # Rear bridge floor apron behind elevator shaft (Y in [+3.65, +6.10])
    b.box((0.0, +4.88, -0.14), (10.4, 2.45, 0.28), "oi_mil_deck_floor", bucket="monolith")
    # Chamfered octagonal perimeter floor trim ring & illuminated tactical bridge deck ring
    b.box((0.0, -2.15, 0.012), (6.4, 4.6, 0.022), "oi_mil_deck_walk", bucket="raw")
    b.ring((0.0, -2.15, 0.025), 2.75, 2.55, 0.032, "oi_emi_cyan", segs=32, bucket="raw")
    b.ring((0.0, -2.15, 0.028), 2.95, 2.78, 0.040, "oi_mil_armor_rib", segs=32, bucket="mech")

    # 8-sided chamfered octagonal outer perimeter: low console parapet (Z=0..0.96m) + 360° OPEN-MULLIONED PANORAMIC FRAME (ZERO glass!)
    oct_pts = [
        (-hx + ch, -hy), (+hx - ch, -hy),
        (+hx, -hy + ch), (+hx, +hy - ch),
        (+hx - ch, +hy), (-hx + ch, +hy),
        (-hx, +hy - ch), (-hx, -hy + ch),
    ]
    for i in range(8):
        p0 = Vector((oct_pts[i][0], oct_pts[i][1], 0.0))
        p1 = Vector((oct_pts[(i + 1) % 8][0], oct_pts[(i + 1) % 8][1], 0.0))
        seg = p1 - p0
        seg_len = seg.length
        mid = (p0 + p1) * 0.5
        ang = math.atan2(seg.y, seg.x)
        # Outward normal of CCW polygon edge
        out_n = Vector((seg.y, -seg.x, 0.0)).normalized()
        # Low beveled armored knee parapet wall (Z = 0..0.96 m) + brushed window sill ledge
        b.box((mid.x, mid.y, sill_h * 0.5), (seg_len + 0.16, 0.28, sill_h), "oi_mil_wall_slate", bucket="monolith", rot=(0.0, 0.0, ang))
        b.chamfer_box((mid.x, mid.y, sill_h + 0.04), (seg_len + 0.20, 0.36, 0.10), cut=0.02, mat="oi_mil_armor_rib", bucket="struct", rot=(0.0, 0.0, ang))
        b.box((mid.x - out_n.x * 0.18, mid.y - out_n.y * 0.18, 0.18), (seg_len - 0.12, 0.04, 0.04), "oi_emi_amber", bucket="raw", rot=(0.0, 0.0, ang))
        # Slim structural corner column at vertex p0
        b.chamfer_box((p0.x, p0.y, ceil_h * 0.5), (0.34, 0.34, ceil_h), cut=0.04, mat="oi_mil_armor_rib", bucket="struct", rot=(0.0, 0.0, ang))
        # Upper perimeter armored brow header beam (Z = 3.88..4.55 m)
        b.chamfer_box((mid.x, mid.y, 0.5 * (win_top + ceil_h)), (seg_len + 0.22, 0.36, ceil_h - win_top), cut=0.04, mat="oi_mil_armor_rib", bucket="struct", rot=(0.0, 0.0, ang))
        b.box((mid.x - out_n.x * 0.20, mid.y - out_n.y * 0.20, win_top + 0.08), (seg_len - 0.45, 0.045, 0.045), "oi_emi_cyan", bucket="raw", rot=(0.0, 0.0, ang))
        # Recessed overhead glare sun-baffle transom bar (replaces translucent oi_glass_armored — 100% open sightline!)
        b.chamfer_box((mid.x - out_n.x * 0.06, mid.y - out_n.y * 0.06, win_top - 0.12), (seg_len - 0.24, 0.16, 0.08), cut=0.015, mat="oi_mil_olive_trim", bucket="mech", rot=(0.0, 0.0, ang))
        # Slim vertical mullions on long spans (>= 6m)
        if seg_len >= 6.0:
            for frac in (0.33, 0.67):
                mp = p0.lerp(p1, frac)
                b.chamfer_box((mp.x, mp.y, 0.5 * (sill_h + win_top)), (0.14, 0.24, win_top - sill_h), cut=0.02, mat="oi_mil_armor_rib", bucket="mech", rot=(0.0, 0.0, ang))

    # INTEGRATED REAR-CENTER ELEVATOR LANDING CORE at (0.0, +2.0, 0.0) (X:-2..+2, Y:0..+4)!
    # Aligns at 0.000 m with `oim_elevator_shaft_riser_4m` stacked right underneath!
    # Front (-Y at Y=0.0) flush open sliding elevator doors opening straight into the HQ Bridge!
    b.add_wall_with_openings(
        (0.0, +0.16, 0.0), 4.0, FLOOR_H, facing="-Y",
        openings=[{"pos": 0.0, "w": 2.20, "z0": 0.0, "z1": 2.70, "kind": "door"}],
        emi_mat="oi_emi_cyan",
    )
    # Retracted sliding elevator door leaves tucked into pocket + glowing `TOWER HQ` overhead header + call panel!
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 1.18, +0.26, 1.35), (0.22, 0.12, 2.66), cut=0.02, mat="oi_mil_wall_upper", bucket="plate")
        b.box((sx * 1.06, +0.26, 1.35), (0.04, 0.14, 2.50), "oi_mil_hazard_stripe", bucket="fine")
    b.chamfer_box((0.0, +0.02, 3.16), (2.75, 0.14, 0.54), cut=0.025, mat="oi_mil_armor_rib", bucket="struct")
    b.add_atlas_screen((0.0, -0.06, 3.16), 2.30, 0.40, facing="-Y", atlas_mat="mk_signage_plate", sign_key="sector_07_transit")
    b.chamfer_box((+1.52, +0.02, 1.38), (0.34, 0.10, 0.64), cut=0.02, mat="oi_mil_armor_rib", bucket="mech")
    b.add_atlas_screen((+1.52, -0.04, 1.38), 0.24, 0.46, facing="-Y", tile=(2, 2), atlas_mat="mk_ui_screen")
    b.box((0.0, +0.08, 0.010), (2.35, 0.16, 0.018), "oi_mil_hazard_stripe", bucket="fine")
    # Left, Right & Open-Mullioned Rear enclosure of the Elevator Shaft Top Headhouse inside the bridge
    b.add_wall_with_openings((-2.0 + WALL_T * 0.5, +2.0, 0.0), 4.0, FLOOR_H, facing="-X", openings=[])
    b.add_wall_with_openings((+2.0 - WALL_T * 0.5, +2.0, 0.0), 4.0, FLOOR_H, facing="+X", openings=[])
    b.add_wall_with_openings(
        (0.0, +4.0 - WALL_T * 0.5, 0.0), 4.0, FLOOR_H, facing="+Y",
        openings=[{"pos": 0.0, "w": 2.40, "z0": 0.45, "z1": 3.55, "kind": "window", "mullions": 1}],
        emi_mat=None,
    )
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 1.56, +2.0, 2.0), (0.18, 0.26, 3.92), cut=0.02, mat="oi_mil_armor_rib", bucket="struct")
        b.cylinder((sx * 1.56, +2.32, 2.0), 0.055, 3.92, "mk_chrome", segs=12, bucket="smooth")
        b.box((sx * 1.46, +0.68, 2.0), (0.04, 0.04, 3.80), "oi_emi_cyan", bucket="raw")
    # Tactical status displays mounted cleanly on the outer ±X flanks of the elevator core
    b.add_atlas_screen((-2.06, +2.0, 2.05), 2.4, 1.15, facing="-X", tile=(0, 0), atlas_mat="mk_ui_screen")
    b.add_atlas_screen((+2.06, +2.0, 2.05), 2.4, 1.15, facing="+X", tile=(1, 0), atlas_mat="mk_ui_screen")

    # HERO CENTRAL HOLOGRAPHIC BASE-COMMAND & AIRSPACE WAR-TABLE at (0.0, -2.15, 0.0)!
    b.cylinder((0.0, -2.15, 0.14), 1.75, 0.28, "oi_mil_armor_rib", segs=24, bucket="struct")
    b.cylinder((0.0, -2.15, 0.52), 1.45, 0.50, "oi_mil_wall_slate", segs=24, bucket="struct")
    b.cylinder((0.0, -2.15, 0.86), 1.72, 0.18, "oi_mil_armor_rib", segs=24, bucket="plate")
    b.ring((0.0, -2.15, 0.96), 1.66, 1.42, 0.05, "oi_mil_olive_trim", segs=24, bucket="mech")
    b.ring((0.0, -2.15, 0.98), 1.38, 1.28, 0.03, "oi_emi_cyan", segs=32, bucket="raw")
    # Holographic Tactical Base Grid, Radar Sweeps & Orbital Threat Rings floating above table!
    b.cylinder((0.0, -2.15, 1.02), 0.32, 0.10, "oi_mil_armor_rib", segs=20, bucket="mech")
    t3.add_holo_projector_emitter_lens(b, center=(0.0, -2.15, 1.04), radius=0.22, height=0.11, emitter_mat="emi_cyan", palette=OIM_TIER3_PALETTE)
    b.ring((0.0, -2.15, 1.10), 0.28, 0.18, 0.025, "oi_emi_cyan", segs=20, bucket="raw")
    b.ring((0.0, -2.15, 1.32), 1.22, 1.16, 0.022, "oi_holo_cyan", segs=32, bucket="raw")
    b.ring((0.0, -2.15, 1.56), 0.86, 0.80, 0.025, "oi_emi_cyan", segs=32, rot=(math.radians(10.0), 0.0, 0.0), bucket="raw")
    b.sphere((0.0, -2.15, 1.62), 0.34, "oi_holo_cyan", u_segs=20, v_segs=14, bucket="raw")
    b.ring((0.0, -2.15, 1.62), 1.05, 0.99, 0.022, "oi_holo_amber", segs=32, rot=(math.radians(-16.0), math.radians(14.0), 0.0), bucket="raw")
    for ma, mr, mz, mm in ((0.5, 0.88, 1.74, "oi_emi_amber"), (2.4, 1.06, 1.52, "oi_emi_cyan"), (4.5, 0.92, 1.82, "oi_emi_red")):
        b.chamfer_box((math.cos(ma) * mr, -2.15 + math.sin(ma) * mr, mz), (0.15, 0.08, 0.05), cut=0.012, mat=mm, bucket="raw", rot=(0.0, 0.0, ma))

    # Wave 6D Tier-3 Control Tower HQ Bridge Tactical & Comms Hardware (zero glass!)
    t3.add_keypad_access_terminal(b, center=(-1.52, -0.02, 1.38), width=0.20, height=0.30, palette=OIM_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-2.04, +0.95, 1.48), width=0.44, height=0.30, rot=(0.0, 0.0, -math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+2.04, +0.95, 1.50), width=0.34, height=0.26, depth=0.10, rot=(0.0, 0.0, math.pi * 0.5), palette=OIM_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(b, center=(0.0, -5.92, 0.52), width=2.40, height=0.36, depth=0.06, rot=(0.0, 0.0, math.pi), palette=OIM_TIER3_PALETTE)
    for sx in (-1.0, 1.0):
        t3.add_recessed_mfd_bezel_screen(b, center=(sx * 2.04, +3.10, 1.55), width=0.56, height=0.38, tile="military_radar", rot=(0.0, 0.0, sx * math.pi * 0.5), palette=OIM_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 4.80, -5.65, 3.84), radius=0.09, height=0.22, rot=(math.pi, 0.0, 0.0), emitter_mat="emi_amber", palette=OIM_TIER3_PALETTE)
        t3.add_cooling_fin_heatsink_block(b, center=(sx * 2.04, +2.00, 3.22), width=0.88, depth=0.14, height=0.34, fin_count=14, rot=(0.0, 0.0, sx * math.pi * 0.5), palette=OIM_TIER3_PALETTE)

    # 6 Angled Panoramic ATC & Base Defense Operator Consoles + Chairs nestled along window sill!
    # Forward center (-Y) stays wide open so Commander looks straight out over carrier arm & hangars!
    for cx, cy, yaw_c, chx, chy in (
        (-4.10, -4.45,  150.0, -3.55, -3.55),
        (+4.10, -4.45, -150.0, +3.55, -3.55),
        (-5.65, -1.05,   90.0, -4.60, -1.05),
        (+5.65, -1.05,  -90.0, +4.60, -1.05),
        (-5.25, +2.55,   65.0, -4.30, +2.05),
        (+5.25, +2.55,  -65.0, +4.30, +2.05),
    ):
        b.include_part(mk.build_mk_int_tactical_console, loc=(cx, cy, 0.0), rot_deg=(0.0, 0.0, yaw_c), scale=0.82)
        b.include_part(mk.build_mk_int_ergo_chair, loc=(chx, chy, 0.0), rot_deg=(0.0, 0.0, yaw_c + 180.0), scale=0.92)

    # Overhead canted ATC flight-status telemetry screens tucked cleanly high at Z=3.58 (ZERO eye-level occlusion!)
    if not cutaway_roof:
        for sx, tile in ((-2.4, (2, 0)), (0.0, (0, 0)), (+2.4, (3, 0))):
            b.add_atlas_screen((sx, -5.55, 3.60), 1.85, 0.56, facing="+Y", tile=tile, atlas_mat="mk_ui_screen", tilt_deg=-18.0)
        # Coffered armored octagonal bridge roof cap (Z = 4.25..4.55 m) + warm-cool perimeter light troughs
        b.box((0.0, 0.0, ceil_h - 0.14), (11.6, 10.6, 0.28), "oi_mil_wall_slate", bucket="monolith")
        b.box((-5.8, 0.0, ceil_h - 0.14), (2.4, 8.2, 0.28), "oi_mil_wall_slate", bucket="monolith")
        b.box((+5.8, 0.0, ceil_h - 0.14), (2.4, 8.2, 0.28), "oi_mil_wall_slate", bucket="monolith")
        for ry in (-3.2, -0.8, +2.0):
            b.chamfer_box((0.0, ry, ceil_h - 0.34), (12.0, 0.26, 0.24), cut=0.03, mat="oi_mil_armor_rib", bucket="struct")
        b.ring((0.0, -2.15, ceil_h - 0.34), 2.30, 2.08, 0.06, "oi_emi_cool", segs=28, bucket="raw")


# ===========================================================================
# 18-Part Military Interior Catalog (Exact Portals, Floors & Walk-Net Nodes!)
# ===========================================================================
OIM_CATALOG: list[dict[str, Any]] = [
    {
        "id": "oim_corridor_straight_8m",
        "category": "corridor",
        "footprint_m": [8.0, 8.0, 4.0],
        "builder": build_oim_corridor_straight_8m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "north", "pos": [0.0, +4.0, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, 0.0, 0.0], [0.0, +4.0, 0.0]]],
        "desc": "8x8x4m Armored straight military corridor with bulkhead ribs, floor grate trench, cable trays, fire/med cabinets & amber/cyan strip lighting",
    },
    {
        "id": "oim_corridor_t_junction_8m",
        "category": "corridor",
        "footprint_m": [8.0, 8.0, 4.0],
        "builder": build_oim_corridor_t_junction_8m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "north", "pos": [0.0, +4.0, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "east",  "pos": [+4.0, 0.0, 0.0], "normal": [+1.0, 0.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "internal_walks": [
            [[0.0, -4.0, 0.0], [0.0, 0.0, 0.0], [0.0, +4.0, 0.0]],
            [[0.0, 0.0, 0.0], [+4.0, 0.0, 0.0]],
        ],
        "desc": "8x8x4m Armored 3-way military T-junction with sector wayfinding screen wall, switchgear & grated trenches",
    },
    {
        "id": "oim_corridor_corner_8m",
        "category": "corridor",
        "footprint_m": [8.0, 8.0, 4.0],
        "builder": build_oim_corridor_corner_8m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "east",  "pos": [+4.0, 0.0, 0.0], "normal": [+1.0, 0.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.2, -0.2, 0.0], [+4.0, 0.0, 0.0]]],
        "desc": "8x8x4m Chamfered L-turn armored military corridor with corner security console & fire suppression cabinet",
    },
    {
        "id": "oim_airlock_blast_vestibule_8m",
        "category": "portal",
        "footprint_m": [8.0, 8.0, 4.0],
        "builder": build_oim_airlock_blast_vestibule_8m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "exterior_south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 4.4, "height_m": 3.4, "exterior": True},
            {"id": "interior_north", "pos": [0.0, +4.0, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, 0.0, 0.0], [0.0, +4.0, 0.0]]],
        "desc": "8x8x4m Heavy open blast-door airlock vestibule transitioning outdoor tarmac/hangar directly into military base interior",
    },
    {
        "id": "oim_stairwell_2story_8m",
        "category": "vertical",
        "footprint_m": [8.0, 8.0, 8.0],
        "builder": build_oim_stairwell_2story_8m,
        "floor_z_levels": [0.0, 4.0],
        "portals": [
            {"id": "south_1f", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "east_1f",  "pos": [+4.0, 0.0, 0.0], "normal": [+1.0, 0.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "south_2f", "pos": [0.0, -4.0, 4.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "east_2f",  "pos": [+4.0, 0.0, 4.0], "normal": [+1.0, 0.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "stair_links": [
            {"from": [-2.62, -1.60, 0.0], "to": [-2.62, +2.62, 2.0], "width_m": 2.0},
            {"from": [-1.62, +2.62, 2.0], "to": [+2.62, +2.62, 4.0], "width_m": 2.0},
        ],
        "internal_walks": [
            [[0.0, -4.0, 0.0], [0.0, -2.0, 0.0], [+4.0, 0.0, 0.0]],
            [[0.0, -2.0, 0.0], [-2.62, -1.60, 0.0], [-2.62, +2.62, 2.0], [+2.62, +2.62, 4.0], [+2.62, 0.0, 4.0], [+4.0, 0.0, 4.0]],
            [[+2.62, 0.0, 4.0], [+2.4, -2.4, 4.0], [0.0, -2.4, 4.0], [0.0, -4.0, 4.0]],
        ],
        "desc": "8x8x8m Two-story headroom-verified L-shaped steel military stairwell connecting Ground Deck (Z=0) <-> Upper Ops Deck (Z=+4m)",
    },
    {
        "id": "oim_lift_shaft_2story_6m",
        "category": "vertical",
        "footprint_m": [6.0, 6.0, 8.0],
        "builder": build_oim_lift_shaft_2story_6m,
        "floor_z_levels": [0.0, 4.0],
        "portals": [
            {"id": "south_1f", "pos": [0.0, -3.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 2.6, "height_m": 2.8},
            {"id": "south_2f", "pos": [0.0, -3.0, 4.0], "normal": [0.0, -1.0, 0.0], "width_m": 2.6, "height_m": 2.8},
        ],
        "stair_links": [{"from": [0.0, +0.4, 0.0], "to": [0.0, +0.4, 4.0], "width_m": 2.4, "kind": "lift"}],
        "internal_walks": [[[0.0, -3.0, 0.0], [0.0, +0.4, 0.0], [0.0, +0.4, 4.0], [0.0, -3.0, 4.0]]],
        "desc": "6x6x8m Glazed armored 2-story military base elevator shaft with open cab doors, hydraulic rails & deck indicators",
    },
    {
        "id": "oim_tactical_ops_command_16m",
        "category": "command",
        "footprint_m": [16.0, 16.0, 8.0],
        "builder": build_oim_tactical_ops_command_16m,
        "floor_z_levels": [0.0, 4.0],
        "portals": [
            {"id": "south_1f", "pos": [0.0, -8.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 3.4, "height_m": 3.1},
            {"id": "south_2f", "pos": [0.0, -8.0, 4.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "west_2f",  "pos": [-8.0, 0.0, 4.0], "normal": [-1.0, 0.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "east_2f",  "pos": [+8.0, 0.0, 4.0], "normal": [+1.0, 0.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "stair_links": [{"from": [+6.35, +7.10, 0.0], "to": [+6.35, +1.70, 4.0], "width_m": 1.85}],
        "internal_walks": [
            [[0.0, -8.0, 0.0], [0.0, -4.4, 0.0], [-3.2, -3.0, 0.0], [-3.2, +3.0, 0.0], [0.0, +4.4, 0.0], [+3.2, +3.0, 0.0], [+3.2, -3.0, 0.0], [0.0, -4.4, 0.0]],
            [[+3.2, +3.0, 0.0], [+4.8, +6.6, 0.0], [+6.35, +7.10, 0.0], [+6.35, +4.40, 2.0], [+6.35, +1.60, 4.0], [+6.35, 0.0, 4.0], [+8.0, 0.0, 4.0]],
            [[+6.35, 0.0, 4.0], [+6.35, -6.2, 4.0], [0.0, -6.2, 4.0], [0.0, -8.0, 4.0]],
            [[0.0, -6.2, 4.0], [-6.35, -6.2, 4.0], [-6.35, 0.0, 4.0], [-8.0, 0.0, 4.0]],
        ],
        "desc": "16x16x8m Two-story Tactical Command Center with glowing 3D orbital holographic war-table, console ring, panoramic wall displays & 2F commander catwalk",
    },
    {
        "id": "oim_hangar_control_gallery_12m",
        "category": "command",
        "footprint_m": [12.0, 8.0, 4.0],
        "builder": build_oim_hangar_control_gallery_12m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "north", "pos": [0.0, +4.0, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "west",  "pos": [-6.0, 0.0, 0.0], "normal": [-1.0, 0.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "east",  "pos": [+6.0, 0.0, 0.0], "normal": [+1.0, 0.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "internal_walks": [
            [[-6.0, 0.0, 0.0], [0.0, +0.4, 0.0], [+6.0, 0.0, 0.0]],
            [[0.0, +0.4, 0.0], [0.0, +4.0, 0.0]],
        ],
        "desc": "12x8x4m Upper 2F Hangar Control Observation Gallery with wide canted armored glass looking down onto Hangar Bay 01 & flight consoles",
    },
    {
        "id": "oim_barracks_bunkroom_12m",
        "category": "quarters",
        "footprint_m": [12.0, 8.0, 4.0],
        "builder": build_oim_barracks_bunkroom_12m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, -2.0, 0.0], [-3.2, -1.8, 0.0], [-3.2, +0.6, 0.0], [+3.2, +0.6, 0.0], [+3.2, -1.8, 0.0], [0.0, -2.0, 0.0]]],
        "desc": "12x8x4m Military Barracks Bunkroom with double-stacked recessed bunks, personal armor lockers, footlockers & squad briefing bench",
    },
    {
        "id": "oim_armory_and_briefing_12m",
        "category": "tactical",
        "footprint_m": [12.0, 8.0, 4.0],
        "builder": build_oim_armory_and_briefing_12m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, -1.8, 0.0], [-3.2, -1.2, 0.0], [-3.2, +1.8, 0.0], [+3.2, +1.8, 0.0], [+3.2, -1.2, 0.0], [0.0, -1.8, 0.0]]],
        "desc": "12x8x4m Military Armory & Briefing Room with illuminated weapon racks, armor benches, ammo cages & tactical mission board",
    },
    {
        "id": "oim_reactor_power_core_12m",
        "category": "engineering",
        "footprint_m": [12.0, 12.0, 8.0],
        "builder": build_oim_reactor_power_core_12m,
        "floor_z_levels": [0.0, 4.0],
        "portals": [
            {"id": "south_1f", "pos": [0.0, -6.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "south_2f", "pos": [0.0, -6.0, 4.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "stair_links": [{"from": [+4.72, -1.10, 0.0], "to": [+4.72, +3.70, 4.0], "width_m": 1.65}],
        "internal_walks": [
            [[0.0, -6.0, 0.0], [0.0, -4.0, 0.0], [-3.8, 0.0, 0.0], [0.0, +3.8, 0.0], [+3.8, -1.1, 0.0], [0.0, -4.0, 0.0]],
            [[+3.8, -1.1, 0.0], [+4.72, -1.10, 0.0], [+4.72, +1.30, 2.0], [+4.72, +4.70, 4.0], [-4.70, +4.70, 4.0], [-4.70, -4.70, 4.0], [0.0, -4.70, 4.0], [0.0, -6.0, 4.0]],
        ],
        "desc": "12x12x8m Two-story Fusion Power Core Hall with glowing plasma core column, copper toroidal coils, coolant manifolds & 2F grated catwalk ring",
    },
    {
        "id": "oim_medbay_and_triage_12m",
        "category": "medical",
        "footprint_m": [12.0, 8.0, 4.0],
        "builder": build_oim_medbay_and_triage_12m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, -1.2, 0.0], [-3.0, -0.8, 0.0]], [[0.0, -1.2, 0.0], [+3.0, -0.8, 0.0]]],
        "desc": "12x8x4m Military Medbay & Triage Bay with 2 scanner med-beds, overhead surgical ring lamps, cryo-med cabinets & triage console",
    },
    {
        "id": "oim_mess_hall_canteen_12m",
        "category": "quarters",
        "footprint_m": [12.0, 8.0, 4.0],
        "builder": build_oim_mess_hall_canteen_12m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, -1.0, 0.0], [0.0, +0.9, 0.0], [-3.2, +0.9, 0.0]], [[0.0, +0.9, 0.0], [+3.2, +0.9, 0.0]]],
        "desc": "12x8x4m Military Mess Hall & Canteen with 4 bolted alloy dining tables, galley serving counter, dispensers & pendant lamps",
    },
    {
        "id": "oim_guard_tower_interior_8m",
        "category": "command",
        "footprint_m": [8.0, 8.0, 4.0],
        "builder": build_oim_guard_tower_interior_8m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 2.6, "height_m": 2.8},
        ],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, -1.8, 0.0], [-1.4, +0.8, 0.0], [+1.4, +0.8, 0.0], [0.0, -1.8, 0.0]]],
        "desc": "8x8x4m 3F Guard Tower Panoramic Observatory with 360-degree armored glass belt, radar console ring & airspace holo-pedestal",
    },
    {
        "id": "oim_comms_server_vault_8m",
        "category": "tactical",
        "footprint_m": [8.0, 8.0, 4.0],
        "builder": build_oim_comms_server_vault_8m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, 0.0, 0.0], [0.0, +1.8, 0.0]]],
        "desc": "8x8x4m Cryptographic Comms & Server Vault with 6 blinking cryogenic server rack towers, raised illuminated cable floor & encryption terminal",
    },
    {
        "id": "oim_security_brig_8m",
        "category": "tactical",
        "footprint_m": [8.0, 8.0, 4.0],
        "builder": build_oim_security_brig_8m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, -1.2, 0.0], [-1.6, -0.2, 0.0]], [[0.0, -1.2, 0.0], [+1.8, -0.2, 0.0]]],
        "desc": "8x8x4m Military Security Brig with 2 recessed cyan force-field detention cells, guard console desk & security locker",
    },
    {
        "id": "oim_hangar_mech_bay_12m",
        "category": "engineering",
        "footprint_m": [12.0, 8.0, 4.0],
        "builder": build_oim_hangar_mech_bay_12m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "hangar_south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 8.4, "height_m": 3.55, "exterior": True},
            {"id": "spine_north",  "pos": [0.0, +4.0, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, 0.0, 0.0], [0.0, +4.0, 0.0]]],
        "desc": "12x8x4m Open-front Hangar Mech Maintenance Bay with spare thruster cradle, welding bot arm, tool racks, overhead crane & rear spine door",
    },
    {
        "id": "oim_interior_wall_bulkhead_cap_8m",
        "category": "cap",
        "footprint_m": [8.0, 1.2, 4.0],
        "builder": build_oim_interior_wall_bulkhead_cap_8m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "seal_south", "pos": [0.0, -0.6, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H, "is_cap": True},
        ],
        "internal_walks": [],
        "desc": "8x1.2x4m Sealed armored interior bulkhead end-cap with vertical pipes, fire station & warning stencil preventing void leaks",
    },
    {
        "id": "oim_elevator_shaft_modular_4m",
        "category": "vertical",
        "footprint_m": [4.0, 4.0, 4.0],
        "builder": build_oim_elevator_shaft_modular_4m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "south", "pos": [0.0, -2.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 2.4, "height_m": 2.8},
        ],
        "internal_walks": [[[0.0, -2.0, 0.0], [0.0, 0.0, 0.0]]],
        "desc": "4x4x4m Universal stackable physicalized elevator landing shaft segment (buildings & multi-deck ships) with flush sliding doors, glowing floor header & call panel",
    },
    {
        "id": "oim_elevator_shaft_riser_4m",
        "category": "vertical",
        "footprint_m": [4.0, 4.0, 4.0],
        "builder": build_oim_elevator_shaft_riser_4m,
        "floor_z_levels": [],
        "portals": [],
        "internal_walks": [],
        "desc": "4x4x4m Universal stackable closed-front express vertical elevator shaft riser with panoramic viewing slits, steel guide rails & hydraulic rods",
    },
    {
        "id": "oim_elevator_cab_interactive",
        "category": "vertical",
        "footprint_m": [2.9, 2.9, 3.1],
        "builder": build_oim_elevator_cab_interactive,
        "floor_z_levels": [0.0],
        "portals": [],
        "internal_walks": [],
        "desc": "2.9x2.9x3.1m Standalone physicalized interactive animated elevator cab with brushed-titanium frame, panoramic rear glass & illuminated deck selector panel",
    },
    {
        "id": "oim_hangar_access_airlock_12m",
        "category": "portal",
        "footprint_m": [12.0, 8.0, 4.0],
        "builder": build_oim_hangar_access_airlock_12m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "hangar_south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 5.8, "height_m": 3.45, "exterior": True},
            {"id": "interior_north", "pos": [0.0, +4.0, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, 0.0, 0.0], [0.0, +4.0, 0.0]]],
        "desc": "12x8x4m Military ship-hangar access blast airlock opening directly onto hangar deck with flush back-wall corridor doorway, hangar windows & EVA lockers",
    },
    {
        "id": "oim_control_tower_hq_bridge_16m",
        "category": "command",
        "footprint_m": [14.4, 12.4, 4.6],
        "builder": build_oim_control_tower_hq_bridge_16m,
        "floor_z_levels": [0.0],
        "portals": [],
        "internal_walks": [
            [[0.0, +2.0, 0.0], [0.0, 0.0, 0.0], [0.0, -0.8, 0.0], [-2.8, -1.8, 0.0], [-4.8, -1.6, 0.0], [-4.8, +2.2, 0.0]],
            [[0.0, -0.8, 0.0], [+2.8, -1.8, 0.0], [+4.8, -1.6, 0.0], [+4.8, +2.2, 0.0]],
            [[-2.8, -1.8, 0.0], [0.0, -4.2, 0.0], [+2.8, -1.8, 0.0]],
        ],
        "desc": "14.4x12.4x4.6m Panoramic octagonal Control Tower HQ Command Bridge with integrated rear elevator landing core, 360-degree armored windows, holo war-table & ATC consoles",
    },
]
OIM_BY_ID: dict[str, dict[str, Any]] = {spec["id"]: spec for spec in OIM_CATALOG}


# ===========================================================================
# Reusable Cache & GLB Exporter Helper (Shared by OIM, OII & OIF!)
# ===========================================================================
def build_kit_cache_generic(
    *,
    kit_id: str,
    ue_folder: str,
    catalog: list[dict[str, Any]],
    builder_cls: type[OutpostInteriorBuilder],
    theme_mats: dict[str, bpy.types.Material],
    part_ids: list[str] | None = None,
    cutaway_roof: bool = False,
    export_dir: str | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, Any]]:
    by_id = {s["id"]: s for s in catalog}
    targets = catalog if part_ids is None else [by_id[pid] for pid in part_ids]
    cache: dict[str, bpy.types.Mesh] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    for idx, spec in enumerate(targets, 1):
        pid = spec["id"]
        t0 = time.time()
        mesh_name = f"{pid}__cutaway" if cutaway_roof else pid
        cb = builder_cls(mesh_name)
        spec["builder"](cb, cutaway_roof=cutaway_roof)
        mesh = cb.finish(theme_mats)
        cache[mesh_name] = mesh

        tris = mk._mesh_tri_count(mesh)
        verts = len(mesh.vertices)
        bmin, bmax = mk._mesh_bounds(mesh)
        size = [round(bmax[i] - bmin[i], 3) for i in range(3)]
        slot_keys = json.loads(mesh.get("mk_slot_keys", "[]"))
        total_tris += tris

        size_bytes = 0
        glb_rel = None
        if export_dir:
            tmp_obj = bpy.data.objects.new(pid, mesh)
            bpy.context.scene.collection.objects.link(tmp_obj)
            glb_path = os.path.join(export_dir, f"{pid}.glb")
            export_glb(tmp_obj, glb_path)
            size_bytes = os.path.getsize(glb_path)
            glb_rel = os.path.relpath(glb_path, PROJECT).replace(os.sep, "/")
            bpy.data.objects.remove(tmp_obj, do_unlink=True)

        rec: dict[str, Any] = {
            "index": idx,
            "id": pid,
            "category": spec["category"],
            "description": spec["desc"],
            "interior": True,
            "visual_glb": glb_rel,
            "ue_static_mesh": f"{ue_folder}/SM_{pid}.SM_{pid}",
            "triangles": tris,
            "vertices": verts,
            "size_bytes": size_bytes,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size_m": size,
            "footprint_m": spec["footprint_m"],
            "portals": spec.get("portals", []),
            "floor_z_levels": spec.get("floor_z_levels", [0.0]),
            "stair_links": spec.get("stair_links", []),
            "internal_walks": spec.get("internal_walks", []),
            "material_slots": slot_keys,
            "build_s": round(time.time() - t0, 2),
        }
        manifest_parts.append(rec)
        if verbose:
            kb = f"{size_bytes // 1024:5d} KB" if export_dir else "in-mem "
            print(
                f"[{kit_id}] ({idx:02d}/{len(targets):02d}) {pid:36s} | "
                f"{tris:7,d} tris | {size[0]:5.1f}x{size[1]:5.1f}x{size[2]:5.1f}m | "
                f"{len(slot_keys):2d} mats | {kb} ({rec['build_s']:.2f}s)",
                flush=True,
            )

    manifest: dict[str, Any] = {
        "schema_version": "1.0.0",
        "kit_id": kit_id,
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "ue_content_folder": ue_folder,
        "grid_m": 4.0,
        "grid_h_m": FLOOR_H,
        "module_count": len(manifest_parts),
        "total_unique_tris": total_tris,
        "avg_tris_per_module": round(total_tris / max(1, len(manifest_parts)), 1),
        "parts": manifest_parts,
    }
    if export_dir:
        man_path = os.path.join(export_dir, f"{kit_id}_manifest.json")
        with open(man_path, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(f"[{kit_id}] Wrote manifest ({len(manifest_parts)} parts, {total_tris:,d} tris): {man_path}", flush=True)
    return cache, manifest


def build_oim_kit_cache(
    mats: dict[str, bpy.types.Material] | None = None,
    *,
    part_ids: list[str] | None = None,
    cutaway_roof: bool = False,
    theme: str = "military_fortress",
    export_dir: str | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, Any]]:
    theme_mats = mats if mats is not None else build_oim_materials(theme=theme)
    return build_kit_cache_generic(
        kit_id="outpost_interior_military_kit",
        ue_folder=OIM_UE_FOLDER,
        catalog=OIM_CATALOG,
        builder_cls=OutpostInteriorBuilder,
        theme_mats=theme_mats,
        part_ids=part_ids,
        cutaway_roof=cutaway_roof,
        export_dir=export_dir,
        verbose=verbose,
    )


def export_all_oim_kit(out_dir: str = OIM_OUT_DIR) -> dict[str, Any]:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    _cache, manifest = build_oim_kit_cache(export_dir=out_dir, verbose=True)
    return manifest


if __name__ == "__main__":
    export_all_oim_kit()

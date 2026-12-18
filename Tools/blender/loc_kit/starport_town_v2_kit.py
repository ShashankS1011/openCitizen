"""Frontier Trade & Starport Town v2 Kit (`starport_town_v2_kit.py`).

Builds 10 purpose-sculpted, cohesive mid-scale (~240 m town) high-concept sci-fi
Frontier Spaceport Town modules bridging `homestead_v3` and `megacity_v6`
(Star Wars Andor Ferrix x Star Citizen Pyro/Hurston civic frontier).

Permanent Manmade Design Laws enforced 100%:
  1. ZERO bare/flat slabs: full world-aligned triplanar scanned PBR textures
     (`concrete_brutalist`, `interior_plaster`, `brushed_titanium`, `painted_steel`,
     `corrugated_rust`, `sandstone_block`, `asphalt_pad`, `canvas_tarp`) with crisp
     normal relief (0.6-1.0), roughness breakup, arid dust weathering, and real 3D
     recessed architectural panel expansion seams on every macro surface.
  2. Unified purpose-scaled variants (ONE seamless 64m twin-ship starport apron,
     ONE unified 32m Guildhall centerpiece, varied 20m wide & 12m narrow corner
     townhouses — ZERO awkward side-by-side center seams!).
  3. Extra 10% hand-crafted assembly + direct cross-kitbashing with `micro_kit`,
     `micro_kit_frontier`, and `micro_kit_variants` via BMVert-keyed `include_part`.
  4. ONE cohesive Frontier-Civic architectural culture: warm weathered sandstone-concrete
     & oxidized slate-titanium shells, chamfered cantilevered sun-visors, deep recessed
     shaded arcades, amber/ochre + muted teal signage, utilitarian aerospace roof hardware.
  5. ZERO `dark_metal` (diamond-plate tread), ZERO helicopter 'H' markings, ZERO blank
     white emissive screens.

Exports 10 unique `.glb` modules (`450k-700k` unique tris) + `starport_town_v2_manifest.json`
into `SourceAssets/generated/loc_kit/starport_town_v2/`.

ALWAYS run on live NVIDIA L4 GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/starport_town_v2_kit.py \\
      --sync-out SourceAssets/generated/loc_kit/starport_town_v2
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
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import micro_kit_variants as mkv  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

ST2_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "starport_town_v2")

# ---------------------------------------------------------------------------
# Bevel & SubD Buckets + Superset Material Slots (Distinct Datablock Per Slot!)
# ---------------------------------------------------------------------------
# (bevel_width_m, bevel_segments, sharp_angle_deg, subd_levels)
ST2_BUCKETS: dict[str, tuple[float, int, float, int]] = {
    **mkf.FRONTIER_BUCKETS,
    "mega":     (0.18,  2, 26.0, 0),  # Apron retaining bastions, Guildhall & Gatehouse battered pylons
    "monolith": (0.095, 2, 26.0, 0),  # Multi-storey shells, cantilevered sun-hoods, warehouse ribs
    "struct":   (0.042, 2, 26.0, 0),  # Arcade piers, mezzanine girders, skybridge ribs, mullions
}

ST2_EXTRA_SLOTS: list[str] = [
    "st2_sandstone_conc",   # Primary warm weathered sandstone-concrete shell (concrete_brutalist)
    "st2_plaster_warm",     # Warm desert bone architectural plaster for vaults & soffits (interior_plaster)
    "st2_slate_titanium",   # Oxidized cool slate-titanium aerospace cladding & hoods (brushed_titanium)
    "st2_gunmetal_forged",  # Dark forged gunmetal mullions, buttress ribs & hardware (brushed_titanium)
    "st2_steel_painted",    # Weathered painted structural steel beams & frames (painted_steel)
    "st2_accent_ochre",     # Warm burnt amber-ochre civic fascia & trim (painted_steel)
    "st2_accent_teal",      # Muted weathered frontier teal civic accent bands (painted_steel)
    "st2_corrugated_trim",  # Weathered corrugated iron-oxide freight cladding (corrugated_rust)
    "st2_paver_stone",      # Warm desert flagstone civic plaza & arcade paving (sandstone_block)
    "st2_apron_asphalt",    # Heavy weathered starport landing apron tarmac (asphalt_pad)
    "st2_pad_deck",         # Real make_scifi_pad_material() octagonal PAD 01 reticle (ZERO 'H'!)
    "st2_clear_glass",      # Ultra-clear anti-reflective panoramic interior glass (shadow transparent)
    "st2_visor_glass",      # Smoked bronze-teal exterior window/ATC glazing w/ warm amber interior hint
    "st2_water_basin",      # Clear reflective desert condenser fountain water surface
    "st2_bench_fabric",     # Matte woven canvas-tarp trade hall seating fabric (ZERO shiny leather!)
    "st2_dark_recess",      # Deep matte shadowed recess backing (panel seams, louver interiors)
    "st2_armored_viewport", # Wave 5A 100% opaque dark-anodized armored viewport (ZERO glass/translucency!)
]

# Wave 5A Tier-3 semantic palette mapping -> native Starport Town v2 opaque slots (ZERO translucent glass!)
ST2_TIER3_PALETTE: dict[str, str] = {
    "hull": "st2_slate_titanium",
    "gunmetal": "st2_gunmetal_forged",
    "frame": "st2_steel_painted",
    "dark": "st2_dark_recess",
    "chrome": "mk_chrome",
    "brass": "mkf_brass_copper",
    "copper": "mkf_brass_copper",
    "rubber": "mk_upholstery",
    "fabric": "st2_bench_fabric",
    "wood": "st2_plaster_warm",
    "concrete": "st2_sandstone_conc",
    "grate": "mk_grate",
    "ceramic": "st2_plaster_warm",
    "accent": "st2_accent_ochre",
    "accent_red": "mk_accent_red",
    "accent_blue": "st2_accent_teal",
    "hazard": "mk_hazard_yellow",
    "emi_cyan": "mk_emissive_cyan",
    "emi_amber": "mk_emissive_amber",
    "emi_warm": "mk_emissive_warm",
    "emi_red": "mk_emissive_red",
    "emi_green": "mk_emissive_cyan",
    "ui_screen": "mk_ui_screen",
    "signage": "mk_signage_plate",
}

ST2_SLOTS: list[str] = (
    list(mk.MICRO_SLOTS)
    + list(mkf.EXTRA_FRONTIER_SLOTS)
    + list(mkv.EXTRA_VARIANT_SLOTS)
    + ST2_EXTRA_SLOTS
)
ST2_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(ST2_SLOTS)}


# ---------------------------------------------------------------------------
# Specialized Frontier-Civic Shaders (Anti-Reflective Glass, Visor, Water)
# ---------------------------------------------------------------------------
def _make_clear_panoramic_glass(
    name: str,
    tint: tuple[float, float, float] = (0.90, 0.94, 0.96),
    fresnel_blend: float = 0.016,
) -> bpy.types.Material:
    """Anti-reflective shadow-transparent panoramic glass for navigable interiors."""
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
    glossy.inputs["Roughness"].default_value = 0.03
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


def _make_civic_visor_glass(
    name: str,
    tint: tuple[float, float, float] = (0.022, 0.036, 0.045),
    emit_rgb: tuple[float, float, float] = (1.00, 0.52, 0.14),
    emit_str: float = 0.26,
) -> bpy.types.Material:
    """Smoked dark bronze-teal exterior architectural glazing with subtle warm lived-in interior amber hint."""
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
    bsdf.inputs["Metallic"].default_value = 0.42
    bsdf.inputs["Roughness"].default_value = 0.055
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.80
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.65
        bsdf.inputs["Coat Roughness"].default_value = 0.04
    if bsdf.inputs.get("Emission Color") is not None:
        # Subtle spatial noise so exterior windows have realistic interior depth (never flat cream!)
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 0.42
        n.inputs["Detail"].default_value = 4.0
        nt.links.new(geom.outputs["Position"], n.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.34
        mr.inputs["From Max"].default_value = 0.80
        mr.inputs["To Min"].default_value = emit_str * 0.12
        mr.inputs["To Max"].default_value = emit_str * 1.15
        mr.clamp = True
        nt.links.new(n.outputs["Fac"], mr.inputs["Value"])
        bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Emission Strength"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_water_basin_mat(name: str = "ST2_WaterBasin") -> bpy.types.Material:
    """Reflective arid condenser fountain water with crisp micro-ripple bump & cool cyan tint."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.14, 0.42, 0.46, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.08
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["IOR"].default_value = 1.333
    if bsdf.inputs.get("Transmission Weight") is not None:
        bsdf.inputs["Transmission Weight"].default_value = 0.55
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.45
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 4.8
    n.inputs["Detail"].default_value = 6.0
    n.inputs["Roughness"].default_value = 0.45
    nt.links.new(geom.outputs["Position"], n.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_starport_town_v2_materials(theme: str = "frontier_civic") -> dict[str, bpy.types.Material]:
    """Builds all 71 DISTINCT PBR material datablocks for Frontier Starport Town v2.

    Every slot receives its own uniquely named bpy.types.Material datablock so
    bpy.ops.object.join() NEVER collapses or shifts material indices.
    ZERO `dark_metal` (diamond-plate tread) anywhere!
    """
    is_int = (theme == "interior")
    clim = "none" if is_int else "arid"
    camt = 0.0 if is_int else 0.30
    wlth = 0.68 if is_int else 0.56
    wr = 0.28 if is_int else 0.48
    pfx = f"ST2_{theme}"

    # Start with distinct datablocks for all 38 frontier slots (21 base + 17 frontier)
    mats: dict[str, bpy.types.Material] = {}
    base_frontier = mkf.build_theme_materials("frontier_arid")
    for k, m in base_frontier.items():
        mats[k] = m

    # Override key shared base slots with our cohesive Frontier-Civic sandstone + slate-titanium language
    mats["mk_armor_hull"] = pbr.get_layered_material(
        f"{pfx}_mk_armor", "brushed_titanium",
        tint=(0.30, 0.33, 0.36), climate=clim, climate_amount=camt * 0.42,
        wealth=wlth, wear=wr * 0.85, uv_scale=0.58, triplanar=True,
        rough_bias=0.00, metallic_override=0.72, bump_strength=0.62,
    )
    mats["mk_gunmetal"] = pbr.get_layered_material(
        f"{pfx}_mk_gunmetal", "brushed_titanium",
        tint=(0.13, 0.145, 0.165), climate=clim, climate_amount=camt * 0.32,
        wealth=wlth, wear=wr * 0.88, uv_scale=0.72, triplanar=True,
        rough_bias=0.02, metallic_override=0.84, bump_strength=0.60,
    )
    mats["mk_steel_frame"] = pbr.get_layered_material(
        f"{pfx}_mk_frame", "painted_steel",
        tint=(0.24, 0.26, 0.29), climate=clim, climate_amount=camt * 0.38,
        wealth=wlth, wear=wr * 0.92, uv_scale=0.62, triplanar=True,
        rough_bias=0.04, metallic_override=0.68, bump_strength=0.66,
    )
    mats["mk_steel_dark"] = pbr.get_layered_material(
        f"{pfx}_mk_dark", "brushed_titanium",
        tint=(0.075, 0.082, 0.092), climate=clim, climate_amount=camt * 0.22,
        wealth=wlth, wear=wr * 0.82, uv_scale=0.78, triplanar=True,
        rough_bias=0.04, metallic_override=0.82, bump_strength=0.54,
    )
    mats["mk_concrete"] = pbr.get_layered_material(
        f"{pfx}_mk_conc", "concrete_brutalist",
        tint=(0.46, 0.39, 0.32), climate=clim, climate_amount=camt * 0.50,
        wealth=wlth, wear=wr, uv_scale=0.36, triplanar=True,
        rough_bias=0.06, metallic_override=0.0, bump_strength=0.92,
    )
    mats["mk_interior_wall"] = pbr.get_layered_material(
        f"{pfx}_mk_intwall", "interior_plaster",
        tint=(0.64, 0.56, 0.47), climate="none", climate_amount=0.0,
        wealth=0.72, wear=0.30, uv_scale=0.52, triplanar=True,
        rough_bias=0.06, metallic_override=0.0, bump_strength=0.64,
    )
    mats["mk_ceramic_tile"] = pbr.get_layered_material(
        f"{pfx}_mk_tile", "sandstone_block",
        tint=(0.42, 0.36, 0.30), climate=clim, climate_amount=camt * 0.26,
        wealth=wlth, wear=wr * 0.78, uv_scale=0.48, triplanar=True,
        rough_bias=-0.04 if is_int else 0.04, metallic_override=0.04, bump_strength=0.68,
    )
    mats["mk_accent_paint"] = pbr.get_layered_material(
        f"{pfx}_mk_accpaint", "painted_steel",
        tint=(0.76, 0.36, 0.10), climate=clim, climate_amount=camt * 0.20,
        wealth=0.64, wear=wr * 0.82, uv_scale=0.66, triplanar=True,
        rough_bias=-0.02, metallic_override=0.22, bump_strength=0.56,
    )
    mats["mk_accent_blue"] = pbr.get_layered_material(
        f"{pfx}_mk_accblue", "painted_steel",
        tint=(0.15, 0.38, 0.42), climate=clim, climate_amount=camt * 0.22,
        wealth=0.64, wear=wr * 0.80, uv_scale=0.66, triplanar=True,
        rough_bias=-0.02, metallic_override=0.28, bump_strength=0.56,
    )
    mats["mk_hazard_yellow"] = pbr.get_layered_material(
        f"{pfx}_mk_hazyel", "painted_steel",
        tint=(0.94, 0.60, 0.06), climate=clim, climate_amount=camt * 0.16,
        wealth=0.70, wear=wr * 0.72, uv_scale=0.76, triplanar=True,
        rough_bias=-0.04, metallic_override=0.14, bump_strength=0.42,
    )
    mats["mk_upholstery"] = pbr.get_layered_material(
        f"{pfx}_mk_upholst", "canvas_tarp",
        tint=(0.24, 0.19, 0.16), climate="none", climate_amount=0.0,
        wealth=0.72, wear=0.34, uv_scale=1.8, triplanar=True,
        rough_bias=0.22, metallic_override=0.0, bump_strength=0.62,
    )
    mats["mk_grate"] = pbr.get_layered_material(
        f"{pfx}_mk_grate", "rusty_grate",
        tint=(0.18, 0.17, 0.17), climate=clim, climate_amount=camt * 0.22,
        wealth=0.54, wear=0.72, uv_scale=1.15, triplanar=True,
        rough_bias=0.02, metallic_override=0.84, bump_strength=1.02,
    )
    mats["mk_glass"] = _make_clear_panoramic_glass(
        f"{pfx}_mk_glass",
        tint=(0.88, 0.93, 0.96) if is_int else (0.72, 0.84, 0.88),
        fresnel_blend=0.016 if is_int else 0.09,
    )
    mats["mk_emissive_amber"] = pbr.get_emissive_material(f"{pfx}_emi_amber", (1.00, 0.56, 0.12), strength=7.5 if is_int else 9.0)
    mats["mk_emissive_warm"] = pbr.get_emissive_material(f"{pfx}_emi_warm", (1.00, 0.82, 0.50), strength=6.2 if is_int else 8.2)
    mats["mk_emissive_cyan"] = pbr.get_emissive_material(f"{pfx}_emi_cyan", (0.16, 0.86, 0.94), strength=7.0 if is_int else 8.0)
    mats["mk_emissive_red"] = pbr.get_emissive_material(f"{pfx}_emi_red", (1.00, 0.16, 0.06), strength=11.0)
    mats["mk_ui_screen"] = mk._make_atlas_material(
        f"{pfx}_ui", mk.UI_ATLAS_PATH, emission_strength=3.8 if is_int else 2.8, roughness=0.14, base_mult=0.20,
    )
    mats["mk_signage_plate"] = mk._make_atlas_material(
        f"{pfx}_sign", mk.SIGNAGE_ATLAS_PATH, emission_strength=1.8 if is_int else 2.2, roughness=0.28, base_mult=0.58,
    )

    # Distinct datablocks for all 17 `micro_kit_variants` extra slots (tuned to frontier-civic harmony)
    variant_mats = mkv.build_variant_materials("industrial_heavy")
    for k in mkv.EXTRA_VARIANT_SLOTS:
        src = variant_mats[k]
        # Ensure unique datablock name per theme so zero collisions occur
        clone_name = f"{pfx}_v_{k}"
        existing = bpy.data.materials.get(clone_name)
        if existing is None:
            existing = src.copy()
            existing.name = clone_name
        mats[k] = existing

    # 16 Dedicated Frontier Starport Town v2 Signature Architectural Materials
    # ALL properly scaled triplanar scanned PBR with crisp bump (0.6-1.0) — ZERO bare flat slabs!
    st2_extra: dict[str, bpy.types.Material] = {
        "st2_sandstone_conc": pbr.get_layered_material(
            f"{pfx}_sandstone_conc", "concrete_brutalist",
            tint=(0.50, 0.42, 0.34), climate=clim, climate_amount=camt * 0.46,
            wealth=wlth, wear=wr * 0.95, uv_scale=0.34, triplanar=True,
            rough_bias=0.06, metallic_override=0.0, bump_strength=0.96,
        ),
        "st2_plaster_warm": pbr.get_layered_material(
            f"{pfx}_plaster_warm", "interior_plaster",
            tint=(0.66, 0.57, 0.47), climate=clim, climate_amount=camt * 0.28,
            wealth=wlth * 1.05, wear=wr * 0.72, uv_scale=0.46, triplanar=True,
            rough_bias=0.06, metallic_override=0.0, bump_strength=0.70,
        ),
        "st2_slate_titanium": pbr.get_layered_material(
            f"{pfx}_slate_ti", "brushed_titanium",
            tint=(0.21, 0.24, 0.28), climate=clim, climate_amount=camt * 0.30,
            wealth=wlth * 1.04, wear=wr * 0.82, uv_scale=0.46, triplanar=True,
            rough_bias=-0.02, metallic_override=0.80, bump_strength=0.66,
        ),
        "st2_gunmetal_forged": pbr.get_layered_material(
            f"{pfx}_gunmetal_forged", "brushed_titanium",
            tint=(0.105, 0.118, 0.136), climate=clim, climate_amount=camt * 0.24,
            wealth=wlth, wear=wr * 0.86, uv_scale=0.58, triplanar=True,
            rough_bias=0.00, metallic_override=0.86, bump_strength=0.64,
        ),
        "st2_steel_painted": pbr.get_layered_material(
            f"{pfx}_steel_painted", "painted_steel",
            tint=(0.26, 0.28, 0.30), climate=clim, climate_amount=camt * 0.36,
            wealth=wlth * 0.94, wear=wr * 0.94, uv_scale=0.54, triplanar=True,
            rough_bias=0.02, metallic_override=0.66, bump_strength=0.72,
        ),
        "st2_accent_ochre": pbr.get_layered_material(
            f"{pfx}_accent_ochre", "painted_steel",
            tint=(0.74, 0.34, 0.10), climate=clim, climate_amount=camt * 0.22,
            wealth=0.62, wear=wr * 0.85, uv_scale=0.60, triplanar=True,
            rough_bias=0.00, metallic_override=0.22, bump_strength=0.64,
        ),
        "st2_accent_teal": pbr.get_layered_material(
            f"{pfx}_accent_teal", "painted_steel",
            tint=(0.14, 0.36, 0.40), climate=clim, climate_amount=camt * 0.24,
            wealth=0.62, wear=wr * 0.84, uv_scale=0.60, triplanar=True,
            rough_bias=0.00, metallic_override=0.30, bump_strength=0.64,
        ),
        "st2_corrugated_trim": pbr.get_layered_material(
            f"{pfx}_corrugated_trim", "corrugated_rust",
            tint=(0.46, 0.25, 0.15), climate=clim, climate_amount=camt * 0.32,
            wealth=0.40, wear=0.72, uv_scale=0.52, triplanar=True,
            rough_bias=0.04, metallic_override=0.56, bump_strength=0.92,
        ),
        "st2_paver_stone": pbr.get_layered_material(
            f"{pfx}_paver_stone", "sandstone_block",
            tint=(0.45, 0.37, 0.30), climate=clim, climate_amount=camt * 0.32,
            wealth=wlth, wear=wr * 0.85, uv_scale=0.38, triplanar=True,
            rough_bias=0.02 if not is_int else -0.06, metallic_override=0.0, bump_strength=0.84,
        ),
        "st2_apron_asphalt": pbr.get_layered_material(
            f"{pfx}_apron_asphalt", "asphalt_pad",
            tint=(0.12, 0.115, 0.11), climate=clim, climate_amount=camt * 0.34,
            wealth=0.58, wear=0.56, uv_scale=0.28, triplanar=True,
            rough_bias=-0.02, metallic_override=0.06, bump_strength=0.84,
        ),
        "st2_pad_deck": pbr.make_scifi_pad_material(
            f"{pfx}_scifi_pad", climate="arid", wealth=0.60,
        ),
        "st2_clear_glass": _make_clear_panoramic_glass(
            f"{pfx}_clear_glass", tint=(0.90, 0.94, 0.97), fresnel_blend=0.015,
        ),
        "st2_visor_glass": _make_civic_visor_glass(
            f"{pfx}_visor_glass", tint=(0.022, 0.036, 0.045), emit_rgb=(1.00, 0.52, 0.14), emit_str=0.24,
        ),
        "st2_water_basin": _make_water_basin_mat(f"{pfx}_water_basin"),
        "st2_bench_fabric": pbr.get_layered_material(
            f"{pfx}_bench_fabric", "canvas_tarp",
            tint=(0.42, 0.24, 0.15), climate="none", climate_amount=0.0,
            wealth=0.72, wear=0.30, uv_scale=1.9, triplanar=True,
            rough_bias=0.24, metallic_override=0.0, bump_strength=0.68,
        ),
        "st2_dark_recess": pbr.get_layered_material(
            f"{pfx}_dark_recess", "concrete_brutalist",
            tint=(0.055, 0.055, 0.060), climate="none", climate_amount=0.0,
            wealth=0.50, wear=0.50, uv_scale=0.65, triplanar=True,
            rough_bias=0.18, metallic_override=0.08, bump_strength=0.65,
        ),
        "st2_armored_viewport": _make_civic_visor_glass(
            f"{pfx}_armored_viewport", tint=(0.028, 0.042, 0.052), emit_rgb=(1.00, 0.54, 0.16), emit_str=0.26,
        ),
    }
    mats.update(st2_extra)
    return mats


# ---------------------------------------------------------------------------
# `TownBuilder`: Unified 71-Slot Frontier-Civic Monumental + Micro CAD Engine
# ---------------------------------------------------------------------------
def _chamfer_rect(hw: float, hd: float, cut: float) -> list[tuple[float, float]]:
    c = min(cut, hw * 0.44, hd * 0.44)
    return [
        (-hw + c, -hd), (hw - c, -hd),
        (hw, -hd + c), (hw, hd - c),
        (hw - c, hd), (-hw + c, hd),
        (-hw, hd - c), (-hw, -hd + c),
    ]


def _oct_pts(r: float) -> list[tuple[float, float]]:
    return [
        (math.cos(i * math.pi / 4.0 + math.pi / 8.0) * r,
         math.sin(i * math.pi / 4.0 + math.pi / 8.0) * r)
        for i in range(8)
    ]


class TownBuilder(mkf.FrontierMicroBuilder, mkv.VariantBuilder):
    """Monumental + Frontier + Variant CAD builder supporting all 71 ST2_SLOTS."""

    def _tag(self, faces, mat: str) -> None:
        idx = ST2_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def corrugated_sheet(self, *args, **kwargs) -> None:
        """Dispatches seamlessly between FrontierMicroBuilder.corrugated_sheet(w, h, ...)
        and VariantBuilder.corrugated_sheet(center, w, h, amp=..., ridges=...)."""
        if args and isinstance(args[0], (tuple, list)):
            mkv.VariantBuilder.corrugated_sheet(self, *args, **kwargs)
        elif "amp" in kwargs or "ridges" in kwargs or "warp" in kwargs:
            mkv.VariantBuilder.corrugated_sheet(self, *args, **kwargs)
        else:
            mkf.FrontierMicroBuilder.corrugated_sheet(self, *args, **kwargs)

    def include_part(
        self,
        builder_fn: Callable[[Any], None],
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
        """Safe BMVert-keyed cross-kitbashing from micro_kit, micro_kit_frontier, and micro_kit_variants."""
        tmp = TownBuilder(f"{self.name}_inc")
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
                allowed_idx = {ST2_SLOT_IDX[m] for m in allowed_mats if m in ST2_SLOT_IDX} if allowed_mats else None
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

        if dent_boxes:
            for dmin, dmax, amp, seed in dent_boxes:
                for bm in tmp.buckets.values():
                    for v in bm.verts:
                        if mkv._in_box(v.co, dmin, dmax):
                            p = v.co
                            w = math.sin(p.x * 3.7 + seed) * math.cos(p.z * 4.3 + seed * 1.7)
                            w2 = math.sin((p.x + p.z) * 6.1 + seed * 0.5)
                            v.co.y += (w * 0.7 + w2 * 0.3) * amp
                            v.co.x += math.sin(p.z * 5.2 + seed) * amp * 0.28
                            v.co.z += math.cos(p.x * 4.8 + seed) * amp * 0.25

        # Wave 5A Zero-Glass Nanite Guard: automatically remap legacy donor glass slots to opaque armored viewport
        effective_remap: dict[str, str] = {
            "mk_glass": "st2_armored_viewport",
            "mkv_luxury_glass": "st2_armored_viewport",
        }
        if mat_remap:
            effective_remap.update(mat_remap)

        idx_remap: dict[int, int] = {}
        for k, v in effective_remap.items():
            if k in ST2_SLOT_IDX and v in ST2_SLOT_IDX:
                idx_remap[ST2_SLOT_IDX[k]] = ST2_SLOT_IDX[v]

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
        mat: str = "st2_pad_deck",
    ) -> None:
        """Emits a horizontal +Z quad with exact 0..1 UVs for `make_scifi_pad_material()` (ZERO 'H'!)."""
        hw, hd = width * 0.5, depth * 0.5
        cx, cy, cz = center
        pts = [
            tuple(self.xform @ Vector((cx - hw, cy - hd, cz))),
            tuple(self.xform @ Vector((cx + hw, cy - hd, cz))),
            tuple(self.xform @ Vector((cx + hw, cy + hd, cz))),
            tuple(self.xform @ Vector((cx - hw, cy + hd, cz))),
        ]
        self.atlas_quads.append((pts, mat, (0.0, 0.0, 1.0, 1.0)))

    def paneled_facade_strip(
        self,
        origin: tuple[float, float, float],
        length: float,
        height: float,
        thick: float = 0.22,
        n_cols: int = 4,
        n_rows: int = 2,
        gap: float = 0.09,
        facing: str = "-Y",
        mat: str = "st2_sandstone_conc",
        seam_mat: str = "st2_dark_recess",
        bucket: str = "struct",
    ) -> None:
        """Architectural wall face broken into crisp beveled 3D expansion-seam panels (ZERO bare slabs!)."""
        ox, oy, oz = origin
        n_cols = max(1, n_cols)
        n_rows = max(1, n_rows)
        pw = (length - gap * (n_cols + 1)) / n_cols
        ph = (height - gap * (n_rows + 1)) / n_rows

        if facing in ("-Y", "+Y"):
            sgn = -1.0 if facing == "-Y" else 1.0
            # Recessed dark backing behind expansion seams
            self.box((ox, oy - sgn * thick * 0.35, oz), (length, thick * 0.70, height), seam_mat, bucket="raw")
            for ic in range(n_cols):
                px = ox - length * 0.5 + gap + pw * 0.5 + ic * (pw + gap)
                for ir in range(n_rows):
                    pz = oz - height * 0.5 + gap + ph * 0.5 + ir * (ph + gap)
                    self.chamfer_box((px, oy + sgn * thick * 0.12, pz), (pw, thick * 0.56, ph), cut=0.035, mat=mat, bucket=bucket, axis="Y")
        else:
            sgn = -1.0 if facing == "-X" else 1.0
            self.box((ox - sgn * thick * 0.35, oy, oz), (thick * 0.70, length, height), seam_mat, bucket="raw")
            for ic in range(n_cols):
                py = oy - length * 0.5 + gap + pw * 0.5 + ic * (pw + gap)
                for ir in range(n_rows):
                    pz = oz - height * 0.5 + gap + ph * 0.5 + ir * (ph + gap)
                    self.chamfer_box((ox + sgn * thick * 0.12, py, pz), (thick * 0.56, pw, ph), cut=0.035, mat=mat, bucket=bucket, axis="X")

    def window_bay(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        depth: float = 0.55,
        facing: str = "-Y",
        n_mullions: int = 2,
        visor_overhang: float = 0.65,
        glass_mat: str = "st2_armored_viewport",
        frame_mat: str = "st2_gunmetal_forged",
        visor_mat: str = "st2_slate_titanium",
        add_louvers: bool = True,
    ) -> None:
        """Deep recessed Frontier-Civic armored viewport niche with mullions, sill, sun-louvers & cantilevered visor brow (ZERO glass!)."""
        cx, cy, cz = center
        rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
        self.push_xform(Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Rotation(rot_z, 4, "Z"))
        hw, hh = width * 0.5, height * 0.5
        # Deep chamfered armored surround frame
        self.box((0.0, -depth * 0.15, hh + 0.08), (width + 0.30, depth + 0.16, 0.16), frame_mat, bucket="struct")
        self.box((0.0, -depth * 0.22, -hh - 0.09), (width + 0.34, depth + 0.24, 0.18), visor_mat, bucket="struct")
        for sx in (-1.0, 1.0):
            self.box((sx * (hw + 0.09), -depth * 0.15, 0.0), (0.18, depth + 0.14, height + 0.16), frame_mat, bucket="struct")
        # Recessed opaque dark-anodized armored viewport backing (ZERO translucent glass!)
        vp_mat = "st2_armored_viewport" if "glass" in glass_mat.lower() else glass_mat
        self.box((0.0, depth * 0.22, 0.0), (width - 0.06, 0.06, height - 0.06), vp_mat, bucket="raw")
        # Vertical mullions
        if n_mullions > 0:
            for mi in range(1, n_mullions + 1):
                mx = -hw + width * mi / (n_mullions + 1)
                self.box((mx, depth * 0.08, 0.0), (0.09, 0.26, height), frame_mat, bucket="mech")
        # Horizontal transom bar + subtle recessed amber top cove
        self.box((0.0, depth * 0.08, hh * 0.32), (width, 0.22, 0.08), frame_mat, bucket="mech")
        self.box((0.0, 0.04, hh - 0.06), (width - 0.20, 0.06, 0.045), "mk_emissive_amber", bucket="raw")
        # Angled cantilevered sun-visor hood
        if visor_overhang > 0.05:
            self.chamfer_box(
                (0.0, -visor_overhang * 0.48, hh + 0.22),
                (width + 0.52, visor_overhang, 0.16),
                cut=0.05, mat=visor_mat, bucket="struct",
                rot=(math.radians(-11.0), 0.0, 0.0),
            )
            for sx in (-1.0, 1.0):
                self.beam((sx * (hw + 0.16), 0.0, hh - 0.26), (sx * (hw + 0.16), -visor_overhang * 0.78, hh + 0.14), 0.09, 0.11, frame_mat, bucket="mech")
        # Upper sun-louver blades
        if add_louvers and height >= 1.5:
            self.louver_slats((0.0, -0.06, hh * 0.62), width=width - 0.16, height=height * 0.28, depth=0.18, count=3, angle_deg=26.0, mat=visor_mat)
        self.pop_xform()

    def _build_bucket_obj(self, bucket: str, bm: bmesh.types.BMesh, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for slot_name in ST2_SLOTS:
            mesh.materials.append(theme_mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg, subd_lvl = ST2_BUCKETS[bucket]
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

        # Clean world-scale box UV projection for GLB / UE5 parity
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
                f.material_index = ST2_SLOT_IDX[mat]
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_atlas")
        bm.to_mesh(mesh)
        bm.free()
        for slot_name in ST2_SLOTS:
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
            raise RuntimeError(f"TownBuilder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()

        joined = bpy.context.view_layer.objects.active
        mesh = joined.data

        # Blender 5.2.1 safe slot compaction: save & remap material_index BEFORE clear()!
        orig_mat_indices = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", orig_mat_indices)
        used_indices = sorted(set(orig_mat_indices))
        remap = {old_i: new_i for new_i, old_i in enumerate(used_indices)}
        slot_keys = [ST2_SLOTS[i] for i in used_indices]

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
# MODULE 1: `st2_trade_guildhall_32m`
# Landmark 4-storey (32m x 22m x 22m) Frontier Trade Guildhall & Port Authority
# ===========================================================================
def build_st2_trade_guildhall_32m(b: TownBuilder) -> None:
    # 1. Deep battered sandstone-concrete foundation plinth (-3.2m..0.8m) + stepped entry podium
    p_base = _chamfer_rect(17.2, 12.2, 2.2)
    p_top = _chamfer_rect(16.2, 11.2, 1.8)
    b.tapered_prism(p_base, p_top, -3.2, 0.8, mat="st2_sandstone_conc", bucket="mega")
    # Recessed dark foundation shadow seam + titanium drip collar
    b.tapered_prism(_chamfer_rect(16.28, 11.28, 1.8), _chamfer_rect(16.28, 11.28, 1.8), 0.72, 0.96, mat="st2_slate_titanium", bucket="struct")

    # Ceremonial entry steps on -Y front (X=-8..+8, Y=-14.2..-11.0)
    for si in range(4):
        z_step = 0.20 * (si + 1)
        b.chamfer_box(
            (0.0, -11.4 - (3 - si) * 0.62, z_step - 0.10),
            (13.6 + (3 - si) * 0.9, 0.85, 0.22),
            cut=0.06, mat="st2_paver_stone", bucket="struct",
        )
    # Stepped flanking plinth cheek walls with warm amber step strips
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 7.8, -12.6, 0.55), (1.35, 3.2, 1.10), cut=0.10, mat="st2_sandstone_conc", bucket="struct")
        b.box((sx * 7.8, -12.6, 1.14), (1.42, 3.26, 0.10), "st2_slate_titanium", bucket="mech")
        b.box((sx * 7.12, -12.6, 0.42), (0.06, 2.8, 0.06), "mk_emissive_amber", bucket="raw")

    # 2. Ground & 2nd-Storey Main Core Massing (Z=0.8..8.8m) with deep shaded front portico recess
    # Rear core block + two massive forward flanking wings creating a 10.4m-wide recessed civic entry arch!
    b.chamfer_box((0.0, 2.2, 4.8), (31.0, 16.4, 8.0), cut=1.2, mat="st2_sandstone_conc", bucket="monolith")
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 10.4, -7.8, 4.8), (10.2, 6.2, 8.0), cut=0.85, mat="st2_sandstone_conc", bucket="monolith")
        # Paneled architectural cladding slabs on wing front faces (ZERO bare slabs!)
        b.paneled_facade_strip((sx * 10.4, -10.95, 4.8), 8.6, 7.2, thick=0.26, n_cols=3, n_rows=2, facing="-Y", mat="st2_sandstone_conc")
        # Battered titanium buttress ribs framing each wing
        for bx in (sx * 5.6, sx * 14.8):
            b.beam((bx, -11.35, 0.8), (bx, -10.85, 16.2), 0.72, 0.85, "st2_slate_titanium", bucket="struct")

    # Recessed monumental entry arch wall (Y=-6.0) + vaulted warm plaster portico soffit
    b.paneled_facade_strip((0.0, -6.0, 5.0), 10.4, 7.6, thick=0.22, n_cols=4, n_rows=2, facing="-Y", mat="st2_plaster_warm")
    # Grand portal doors (double-height dark titanium surround + opaque armored viewport + warm cove — ZERO glass!)
    b.chamfer_box((0.0, -6.25, 3.0), (5.8, 0.55, 4.4), cut=0.35, mat="st2_gunmetal_forged", bucket="struct")
    b.box((0.0, -6.12, 2.85), (4.6, 0.14, 3.9), "st2_armored_viewport", bucket="raw")
    for mx in (-1.5, 0.0, 1.5):
        b.box((mx, -6.25, 2.85), (0.14, 0.34, 3.95), "st2_slate_titanium", bucket="mech")
    b.box((0.0, -6.26, 3.85), (4.7, 0.24, 0.14), "st2_gunmetal_forged", bucket="mech")
    b.box((0.0, -6.28, 4.72), (4.4, 0.10, 0.08), "mk_emissive_amber", bucket="raw")
    # Sweeping cantilevered entry portico hood (Z=7.4..8.4m) with civic signage & amber soffit strips
    b.chamfer_box((0.0, -9.6, 7.85), (12.8, 7.2, 0.88), cut=0.35, mat="st2_slate_titanium", bucket="monolith")
    b.chamfer_box((0.0, -12.9, 8.10), (13.2, 0.95, 0.62), cut=0.14, mat="st2_accent_ochre", bucket="struct")
    b.box((0.0, -13.38, 7.98), (11.2, 0.06, 0.10), "mk_emissive_amber", bucket="raw")
    # Illuminated signage headers over the Guildhall portal
    b.atlas_quad((-3.1, -13.42, 8.18), 3.6, 0.95, atlas="signage", region="sector_07_transit", facing="-Y")
    b.atlas_quad((+3.1, -13.42, 8.18), 3.6, 0.95, atlas="signage", region="hangar_bay_01", facing="-Y")
    # Portico soffit warm recessed linear light bars
    for ly in (-7.2, -9.4, -11.4):
        b.box((0.0, ly, 7.38), (9.6, 0.22, 0.06), "mk_emissive_warm", bucket="raw")

    # 3. Upper 3rd & 4th Storeys (Z=8.8..16.4m) — terraced inward with crisp belt bands & deep windows
    b.chamfer_box((0.0, 0.0, 9.0), (31.8, 22.0, 0.62), cut=1.2, mat="st2_slate_titanium", bucket="struct")
    b.chamfer_box((0.0, 0.2, 12.6), (29.4, 19.8, 7.2), cut=1.1, mat="st2_sandstone_conc", bucket="monolith")
    # Full paneled expansion-seam cladding on all 4 upper facades!
    b.paneled_facade_strip((0.0, -9.75, 12.6), 26.8, 6.4, thick=0.26, n_cols=8, n_rows=2, facing="-Y", mat="st2_sandstone_conc")
    b.paneled_facade_strip((0.0, +10.15, 12.6), 26.8, 6.4, thick=0.26, n_cols=8, n_rows=2, facing="+Y", mat="st2_sandstone_conc")
    b.paneled_facade_strip((-14.75, 0.2, 12.6), 17.4, 6.4, thick=0.26, n_cols=5, n_rows=2, facing="-X", mat="st2_sandstone_conc")
    b.paneled_facade_strip((+14.75, 0.2, 12.6), 17.4, 6.4, thick=0.26, n_cols=5, n_rows=2, facing="+X", mat="st2_sandstone_conc")

    # Lower side & rear facades paneled too (ZERO bare slabs anywhere on 360 deg!)
    b.paneled_facade_strip((0.0, +10.45, 4.8), 28.0, 7.2, thick=0.26, n_cols=8, n_rows=2, facing="+Y", mat="st2_sandstone_conc")
    b.paneled_facade_strip((-15.55, 2.2, 4.8), 14.4, 7.2, thick=0.26, n_cols=4, n_rows=2, facing="-X", mat="st2_sandstone_conc")
    b.paneled_facade_strip((+15.55, 2.2, 4.8), 14.4, 7.2, thick=0.26, n_cols=4, n_rows=2, facing="+X", mat="st2_sandstone_conc")

    # Civic teal accent frieze belt at Z=15.9m
    b.chamfer_box((0.0, 0.2, 15.95), (29.9, 20.3, 0.56), cut=1.1, mat="st2_accent_teal", bucket="struct")

    # Deep recessed window bays on all 4 sides (ground wings + 3rd/4th floor rhythm)
    for sx in (-10.4, +10.4):
        b.window_bay((sx, -11.0, 3.1), 4.8, 2.6, depth=0.55, facing="-Y", n_mullions=3, visor_overhang=0.72)
        b.window_bay((sx, -11.0, 6.4), 4.8, 2.1, depth=0.55, facing="-Y", n_mullions=3, visor_overhang=0.68)
    for wx in (-10.2, -3.6, +3.6, +10.2):
        b.window_bay((wx, -9.8, 11.2), 4.4, 2.4, depth=0.58, facing="-Y", n_mullions=2, visor_overhang=0.80)
        b.window_bay((wx, -9.8, 14.4), 4.4, 1.9, depth=0.58, facing="-Y", n_mullions=2, visor_overhang=0.75)
        b.window_bay((wx, +10.2, 11.2), 4.4, 2.4, depth=0.58, facing="+Y", n_mullions=2, visor_overhang=0.72)
        b.window_bay((wx, +10.2, 14.4), 4.4, 1.9, depth=0.58, facing="+Y", n_mullions=2, visor_overhang=0.65)
        b.window_bay((wx, +10.5, 4.8), 4.2, 2.8, depth=0.55, facing="+Y", n_mullions=2, visor_overhang=0.65)
    for wy in (-4.4, +4.8):
        for sx, fc in ((-14.8, "-X"), (+14.8, "+X")):
            b.window_bay((sx, wy, 11.2), 4.2, 2.3, depth=0.55, facing=fc, n_mullions=2, visor_overhang=0.72)
            b.window_bay((sx, wy, 14.4), 4.2, 1.8, depth=0.55, facing=fc, n_mullions=2, visor_overhang=0.65)

    # 4. Sweeping Cantilevered Aerospace Sun-Hood Roof (Z=16.3..18.2m)
    b.tapered_prism(_chamfer_rect(17.4, 12.2, 1.8), _chamfer_rect(16.0, 11.0, 1.6), 16.3, 17.65, mat="st2_slate_titanium", bucket="monolith")
    b.chamfer_box((0.0, 0.2, 17.72), (30.6, 20.8, 0.36), cut=1.2, mat="st2_gunmetal_forged", bucket="struct")
    # Underside cantilevered steel soffit bracket ribs around full perimeter
    for rx in (-12.5, -7.5, -2.5, +2.5, +7.5, +12.5):
        b.beam((rx, -9.8, 15.2), (rx, -11.9, 16.4), 0.34, 0.42, "st2_gunmetal_forged", bucket="struct")
        b.beam((rx, +10.2, 15.2), (rx, +12.1, 16.4), 0.34, 0.42, "st2_gunmetal_forged", bucket="struct")
    # Warm architectural uplight strip tucked under the overhanging visor
    b.box((0.0, -10.8, 16.26), (27.4, 0.16, 0.08), "mk_emissive_amber", bucket="raw")
    b.box((0.0, +11.1, 16.26), (27.4, 0.16, 0.08), "mk_emissive_amber", bucket="raw")

    # 5. Clock / Departure Telemetry Tower Crown (Z=17.8..23.2m, centered slightly aft)
    b.tapered_prism(_chamfer_rect(5.4, 4.4, 0.9), _chamfer_rect(4.4, 3.6, 0.75), 17.8, 22.0, mat="st2_sandstone_conc", bucket="monolith")
    b.tapered_prism(_chamfer_rect(4.7, 3.9, 0.75), _chamfer_rect(4.2, 3.4, 0.65), 22.0, 22.8, mat="st2_slate_titanium", bucket="struct")
    # Dual giant illuminated PRT-03 departure / port-clock telemetry faces (-Y and +Y)
    for sy, fc in ((-1.0, "-Y"), (+1.0, "+Y")):
        b.chamfer_box((0.0, sy * 3.95, 20.1), (5.8, 0.45, 2.8), cut=0.14, mat="st2_gunmetal_forged", bucket="struct")
        b.atlas_quad((0.0, sy * 4.20, 20.1), 5.1, 2.25, atlas="ui", region="flight_departures", facing=fc)
        b.box((0.0, sy * 4.22, 21.48), (5.4, 0.12, 0.10), "mk_emissive_amber", bucket="raw")
    # Fluted titanium spire & aviation beacon crown (Z=22.8..26.5m)
    b.cylinder((0.0, 0.0, 24.4), 0.36, 3.2, "st2_slate_titanium", segs=16, bucket="smooth", r_top=0.16)
    b.ring((0.0, 0.0, 23.6), 1.45, 1.18, 0.24, "st2_accent_ochre", segs=24, bucket="mech")
    b.sphere((0.0, 0.0, 26.15), 0.24, "mk_emissive_red", u_segs=14, v_segs=10, bucket="raw")

    # 6. Embedded `micro_kit` + `micro_kit_frontier` Rooftop Aerospace Hardware & Street Arcades
    b.include_part(mk.build_mk_comms_dish_assembly, loc=(9.6, 4.2, 17.9), rot_deg=(0.0, 0.0, -32.0), scale=1.08)
    b.include_part(mk.build_mk_hvac_louver_bay_4m, loc=(-9.4, 4.4, 17.9), rot_deg=(0.0, 0.0, 0.0), scale=1.0)
    b.include_part(mkf.build_mkf_atmo_condenser_fin_unit, loc=(-11.2, -3.6, 17.9), scale=1.05)
    b.include_part(mkf.build_mkf_solar_wing_panel_4m, loc=(9.8, -3.4, 17.9), rot_deg=(0.0, 0.0, 18.0), scale=1.0)
    b.include_part(mk.build_mk_floodlight_bank, loc=(-5.8, -11.4, 8.2), rot_deg=(0.0, 0.0, -15.0), scale=0.88)
    b.include_part(mk.build_mk_floodlight_bank, loc=(+5.8, -11.4, 8.2), rot_deg=(0.0, 0.0, +15.0), scale=0.88)
    b.include_part(mkf.build_mkf_transit_totem_holo, loc=(-8.8, -12.8, 0.8), rot_deg=(0.0, 0.0, 12.0), scale=0.95)
    b.include_part(mkf.build_mkf_transit_totem_holo, loc=(+8.8, -12.8, 0.8), rot_deg=(0.0, 0.0, -12.0), scale=0.95)

    # Wave 5A Tier-3 Ceremonial Entry Portal Surround, Wing Anchor Plates, Louvers & Roof Parapet Coping
    a = t3.Tier3Adapter(b, palette=ST2_TIER3_PALETTE)
    t3.add_sliding_door_track_and_seal(a, center=(0.0, -6.42, 4.92), length=5.6, track_w=0.22, track_h=0.11, is_overhead=True)
    t3.add_grated_trench_frame(a, center=(0.0, -6.95, 0.82), length=5.2, width=0.52, depth=0.045, bar_pitch=0.08)
    t3.add_keypad_access_terminal(a, center=(+3.35, -6.18, 2.22), width=0.22, height=0.34, depth=0.07)
    t3.add_industrial_toggle_breaker_panel(a, center=(-3.45, -6.18, 2.28), width=0.44, height=0.32, depth=0.06)
    t3.add_cable_gland_junction_box(a, center=(-3.45, -6.18, 1.66), width=0.36, height=0.26, depth=0.12)
    for sx in (-1.0, 1.0):
        t3.add_fresnel_strobe_beacon(a, center=(sx * 3.15, -6.38, 5.02), radius=0.10, height=0.24, emitter_mat="emi_amber")
        t3.add_gusset_bracket_rib(a, center=(sx * 5.6, -11.35, 7.25), length=0.72, height=0.62, thick=0.065, rot=(0.0, 0.0, -math.pi * 0.5))
        t3.add_recessed_hex_bolt_plate(a, center=(sx * 10.4, -11.12, 1.52), width=0.58, height=0.38, thick=0.028, rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_rivet_seam_strip(a, p0=(sx * 14.8, -11.38, 1.0), p1=(sx * 14.8, -10.90, 15.8), width=0.11, pitch=0.45, up=(0.0, -1.0, 0.0))
        t3.add_angled_louver_vent_grille(a, center=(sx * 15.58, -1.8, 3.2), width=2.4, height=1.25, depth=0.14, blade_count=6, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5))
        t3.add_cooling_fin_heatsink_block(a, center=(sx * 15.58, +5.8, 2.2), width=1.45, depth=0.22, height=0.72, fin_count=12, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5))
        t3.add_fresnel_strobe_beacon(a, center=(sx * 6.1, -13.1, 8.42), radius=0.11, height=0.24, emitter_mat="emi_amber")
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -10.8, 17.75), length=26.4, width=0.42, height=0.12, joints=6)
    t3.add_architectural_coping_drip_trim(a, center=(0.0, +11.1, 17.75), length=26.4, width=0.42, height=0.12, joints=6)


# ===========================================================================
# MODULE 2: `st2_unified_twin_starport_apron_64m`
# ONE seamless unified 64m x 36m two-ship Frontier Starport Landing Apron
# (ZERO side-by-side seam! ZERO helicopter 'H'!)
# ===========================================================================
def build_st2_unified_twin_starport_apron_64m(b: TownBuilder) -> None:
    # 1. Deep battered sandstone-concrete cliffside/plaza retaining plinth (Z=-5.5..0.0m)
    p_bot = _chamfer_rect(33.4, 19.4, 3.6)
    p_top = _chamfer_rect(32.0, 18.0, 3.0)
    b.tapered_prism(p_bot, p_top, -5.5, -0.35, mat="st2_sandstone_conc", bucket="mega")
    # Continuous titanium edge coping frame around full 64m x 36m deck perimeter
    b.tapered_prism(_chamfer_rect(32.2, 18.2, 3.0), _chamfer_rect(32.0, 18.0, 3.0), -0.35, 0.0, mat="st2_slate_titanium", bucket="struct")

    # Rhythmic sloped retaining buttress ribs + recessed ventilation grilles along front (-Y) and side walls
    for bx in range(-27, 28, 6):
        b.beam((float(bx), -19.2, -5.5), (float(bx), -18.05, -0.25), 0.95, 1.15, "st2_slate_titanium", bucket="struct")
        b.beam((float(bx), +19.2, -5.5), (float(bx), +18.05, -0.25), 0.95, 1.15, "st2_slate_titanium", bucket="struct")
    for by in range(-12, 13, 6):
        b.beam((-33.2, float(by), -5.5), (-32.05, float(by), -0.25), 1.15, 0.95, "st2_slate_titanium", bucket="struct")
        b.beam((+33.2, float(by), -5.5), (+32.05, float(by), -0.25), 1.15, 0.95, "st2_slate_titanium", bucket="struct")
    # Recessed concrete expansion panel strips on the front plinth wall
    b.paneled_facade_strip((0.0, -18.55, -2.8), 54.0, 4.4, thick=0.28, n_cols=9, n_rows=1, facing="-Y", mat="st2_sandstone_conc")

    # 2. ONE Seamless Unified 64m x 36m Weathered Asphalt Flight Deck (Z = 0.0m!)
    b.chamfer_box((0.0, 0.0, -0.18), (63.4, 35.4, 0.36), cut=2.8, mat="st2_apron_asphalt", bucket="struct")
    # Continuous recessed titanium expansion seam channels (grid lines — ZERO center split seam!)
    for gx in (-28.0, -4.0, +4.0, +28.0):
        b.box((gx, 0.0, 0.012), (0.24, 32.8, 0.024), "st2_gunmetal_forged", bucket="raw")
    for gy in (-12.5, +12.5):
        b.box((0.0, gy, 0.012), (59.0, 0.24, 0.024), "st2_gunmetal_forged", bucket="raw")
    # Central walkable titanium service promenade spine between the two pads (X=-3.6..+3.6)
    b.box((0.0, -2.0, 0.018), (6.4, 24.0, 0.036), "st2_paver_stone", bucket="struct")
    for sx in (-3.25, +3.25):
        b.box((sx, -2.0, 0.032), (0.22, 24.0, 0.04), "mk_hazard_yellow", bucket="mech")

    # 3. TWO Integrated Recessed Octagonal Sci-Fi Landing Pads (X = -15.5m and X = +15.5m)
    # Real `make_scifi_pad_material()` (PAD 01 octagonal reticle — ZERO helicopter 'H'!)
    for pad_x in (-15.5, +15.5):
        # Outer beveled titanium octagonal collar + recessed blast-grate exhaust ring
        b.ring((pad_x, 0.0, 0.04), 11.4, 10.55, 0.09, "st2_slate_titanium", segs=8, bucket="struct", rot=(0.0, 0.0, math.pi / 8.0))
        b.ring((pad_x, 0.0, 0.025), 10.52, 9.85, 0.05, "mk_grate", segs=8, bucket="fine", rot=(0.0, 0.0, math.pi / 8.0))
        # Exact 0..1 UV sci-fi landing pad deck quad sitting cleanly at Z = 0.035m
        b.pad_quad((pad_x, 0.0, 0.036), 19.6, 19.6, mat="st2_pad_deck")
        # 8 Perimeter guidance beacon housings + warm amber touchdown strips around each octagon
        for ai in range(8):
            ang = ai * math.pi / 4.0 + math.pi / 8.0
            bx = pad_x + math.cos(ang) * 11.15
            by = math.sin(ang) * 11.15
            b.chamfer_box((bx, by, 0.22), (0.68, 0.68, 0.42), cut=0.10, mat="st2_gunmetal_forged", bucket="mech", rot=(0.0, 0.0, ang))
            b.cylinder((bx, by, 0.46), 0.14, 0.12, "mk_emissive_amber", segs=12, bucket="raw")
            # Embedded radial taxiway guide strips on approach (-Y)
        b.include_part(mk.build_mk_taxiway_guide_strip, loc=(pad_x, -13.8, 0.01), rot_deg=(0.0, 0.0, 0.0), scale=1.0)
        b.include_part(mk.build_mk_deck_strobe_bollard, loc=(pad_x - 8.2, -13.6, 0.0), scale=0.95)
        b.include_part(mk.build_mk_deck_strobe_bollard, loc=(pad_x + 8.2, -13.6, 0.0), scale=0.95)

    # 4. Integrated Angled Rear Blast-Deflector Parapet Wall (Y = +16.2m, full 58m span!)
    for seg_x in (-21.0, -10.5, +10.5, +21.0):
        # Sloped blast shield panel tilted 32 deg to deflect starship thruster wash upward
        b.chamfer_box(
            (seg_x, 16.0, 1.75), (9.8, 0.52, 3.6), cut=0.14,
            mat="st2_slate_titanium", bucket="struct", rot=(math.radians(-30.0), 0.0, 0.0),
        )
        # Rear angled steel bracing struts
        for sx in (-3.8, 0.0, +3.8):
            b.beam((seg_x + sx, 16.8, 0.0), (seg_x + sx, 15.8, 2.8), 0.28, 0.34, "st2_gunmetal_forged", bucket="mech")
        # Hazard chevron trim along deflector lip
        b.atlas_quad((seg_x, 15.42, 0.65), 8.6, 0.42, atlas="signage", region="chevron_band", facing="-Y")
    # Central rear Port Control Utility Bastion between the two deflectors (X=-5.2..+5.2, Y=15.6)
    b.chamfer_box((0.0, 15.8, 2.1), (9.6, 2.8, 4.2), cut=0.35, mat="st2_sandstone_conc", bucket="monolith")
    b.chamfer_box((0.0, 15.6, 4.35), (10.2, 3.4, 0.42), cut=0.18, mat="st2_slate_titanium", bucket="struct")
    b.atlas_quad((0.0, 14.36, 3.15), 4.6, 1.20, atlas="signage", region="mag_lock_deck", facing="-Y")
    b.atlas_quad((0.0, 14.36, 1.55), 3.2, 1.10, atlas="ui", region="flight_departures", facing="-Y")

    # 5. Service Fueling Booms & Utility Manifolds (Central Island + Outer Flanks)
    for fx, side in ((0.0, 1.0), (-29.2, 1.0), (+29.2, -1.0)):
        # Armored fueling skid pedestal
        b.chamfer_box((fx, 6.5, 0.75), (2.6, 6.2, 1.5), cut=0.18, mat="st2_gunmetal_forged", bucket="struct")
        b.chamfer_box((fx, 6.5, 1.62), (2.2, 5.4, 0.28), cut=0.08, mat="st2_accent_ochre", bucket="mech")
        # Twin horizontal pressurized fuel drums with saddle bands
        for dy in (4.8, 8.2):
            b.cylinder((fx, dy, 2.25), 0.56, 2.1, "st2_steel_painted", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
            for ox in (-0.65, 0.0, +0.65):
                b.ring((fx + ox, dy, 2.25), 0.61, 0.54, 0.12, "st2_accent_ochre", segs=18, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        # Articulated overhead swing fueling boom arm with Bezier hose
        b.cylinder((fx, 3.8, 2.4), 0.24, 3.6, "st2_slate_titanium", segs=14, bucket="smooth")
        b.beam((fx, 3.8, 4.1), (fx + side * 3.6, 2.4, 4.4), 0.22, 0.26, "st2_accent_ochre", bucket="mech")
        b.bezier_hose(
            (fx + side * 3.5, 2.4, 4.25),
            (fx + side * 3.8, 1.8, 2.6),
            (fx + side * 2.8, 2.0, 1.2),
            (fx + side * 1.4, 3.2, 0.9),
            radius=0.065, mat="mk_upholstery", clamp_mat="st2_gunmetal_forged",
        )

    # Embedded `micro_kit` + `micro_kit_variants` industrial fueling & lighting hardware
    b.include_part(mk.build_mk_pipe_bundle_4m, loc=(0.0, 10.6, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=1.0)
    b.include_part(mk.build_mk_switchgear_box, loc=(-2.2, 13.8, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=1.0)
    b.include_part(mk.build_mk_switchgear_box, loc=(+2.2, 13.8, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=1.0)
    b.include_part(mk.build_mk_floodlight_bank, loc=(-29.4, 14.2, 0.0), rot_deg=(0.0, 0.0, -36.0), scale=1.18)
    b.include_part(mk.build_mk_floodlight_bank, loc=(+29.4, 14.2, 0.0), rot_deg=(0.0, 0.0, +36.0), scale=1.18)
    b.include_part(mk.build_mk_floodlight_bank, loc=(0.0, 14.4, 4.55), rot_deg=(0.0, 0.0, 0.0), scale=1.05)
    b.include_part(mkf.build_mkf_cable_reel_and_hoses, loc=(-2.4, 2.2, 0.0), rot_deg=(0.0, 0.0, 22.0), scale=1.0)
    b.include_part(mkf.build_mkf_cable_reel_and_hoses, loc=(+2.4, 2.2, 0.0), rot_deg=(0.0, 0.0, -18.0), scale=1.0)

    # 6. Perimeter Safety Curbs & Wide Front Pedestrian/Cargo Access Apron Lip (-Y)
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 31.2, 0.0, 0.28), (1.1, 31.0, 0.56), cut=0.14, mat="st2_sandstone_conc", bucket="struct")
        b.chamfer_box((sx * 19.8, -17.2, 0.26), (22.0, 1.1, 0.52), cut=0.14, mat="st2_sandstone_conc", bucket="struct")
        b.box((sx * 19.8, -16.6, 0.24), (20.8, 0.08, 0.09), "mk_emissive_amber", bucket="raw")

    # Wave 6B Tier-3 Frontier Working Starport Apron: Tie-Down D-Rings, Blast-Shield Pistons, Fuel Manifolds & Bastion Controls
    # Keeps twin octagonal landing pads (X=±15.5, Y=0, R<11.4m) 100% flat & unobstructed!
    a = t3.Tier3Adapter(b, palette=ST2_TIER3_PALETTE)
    for pad_x in (-15.5, +15.5):
        for ax in (-10.8, 0.0, +10.8):
            for ay in (-12.2, +11.6):
                t3.add_tie_down_d_ring_recess(a, center=(pad_x + ax * 0.85, ay, 0.025), size=0.40, depth=0.045, ring_r=0.13)
    for seg_x in (-21.0, -10.5, +10.5, +21.0):
        t3.add_telescoping_hydraulic_piston(
            a, p0=(seg_x, 16.95, 0.35), p1=(seg_x, 15.85, 2.75),
            barrel_r=0.13, extend_frac=0.56, stages=2,
        )
        t3.add_gusset_bracket_rib(a, center=(seg_x, 16.75, 0.65), length=0.68, height=0.56, thick=0.075, rot=(0.0, 0.0, math.pi * 0.5))
    # Central & flank fueling island valves, flanged manifolds, braided transfer looms & corrugated service patches
    for fx, side in ((0.0, 1.0), (-29.2, 1.0), (+29.2, -1.0)):
        t3.add_flanged_pipe_elbow_manifold(a, center=(fx + side * 1.15, 6.5, 1.85), pipe_r=0.16, bend_r=0.36, rot=(0.0, 0.0, math.pi * 0.5 if side > 0 else -math.pi * 0.5))
        t3.add_rotary_handwheel_valve(a, center=(fx + side * 1.38, 5.4, 1.25), radius=0.22, rot=(0.0, math.pi * 0.5 * side, 0.0))
        t3.add_braided_hose_loom(
            a,
            p0=(fx + side * 1.25, 8.0, 1.55), p1=(fx + side * 1.55, 7.2, 1.15),
            p2=(fx + side * 1.55, 6.0, 0.95), p3=(fx + side * 1.25, 5.2, 1.05),
            radius=0.042, strands=2, n_clamps=3,
        )
        t3.add_corrugated_ribbed_sheet_panel(a, center=(fx - side * 1.32, 6.5, 0.85), width=4.6, height=1.15, depth=0.07, ribs=10, rot=(0.0, 0.0, -math.pi * 0.5 if side > 0 else math.pi * 0.5), sheet_mat="st2_corrugated_trim")
        t3.add_fresnel_strobe_beacon(a, center=(fx, 3.8, 4.32), radius=0.12, height=0.26, emitter_mat="emi_amber")
    # Central walkable promenade flush drainage grates + rear Port Control Utility Bastion switchgear & louvers
    for gy in (-9.0, -2.0, +4.5):
        t3.add_grated_trench_frame(a, center=(0.0, gy, 0.03), length=4.2, width=0.68, depth=0.04, bar_pitch=0.085, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_keypad_access_terminal(a, center=(-3.6, 14.38, 1.48), width=0.24, height=0.36, depth=0.075)
    t3.add_industrial_toggle_breaker_panel(a, center=(+3.6, 14.38, 1.54), width=0.50, height=0.36, depth=0.06)
    t3.add_cable_gland_junction_box(a, center=(+3.6, 14.38, 0.94), width=0.38, height=0.28, depth=0.12)
    t3.add_recessed_mfd_bezel_screen(a, center=(0.0, 14.38, 1.55), width=1.15, height=0.72, tile="flight_departures")
    t3.add_cooling_fin_heatsink_block(a, center=(-4.85, 15.8, 2.2), width=1.65, depth=0.24, height=0.92, fin_count=12, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_angled_louver_vent_grille(a, center=(+4.85, 15.8, 2.4), width=1.85, height=0.95, depth=0.16, blade_count=5, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_architectural_coping_drip_trim(a, center=(0.0, 14.05, 4.58), length=9.8, width=0.32, height=0.09, joints=3)
    # Front retaining plinth splice bolt plates & coping drip trim
    for rx in (-24.0, -12.0, 0.0, +12.0, +24.0):
        t3.add_recessed_hex_bolt_plate(a, center=(rx, -18.75, -2.8), width=0.82, height=0.52, thick=0.032, rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -18.12, -0.32), length=56.0, width=0.36, height=0.10, joints=8)


# ===========================================================================
# MODULE 3: `st2_control_tower_monolith_36m`
# Purpose-sculpted 36m canted Starport ATC & Comms Tower
# ===========================================================================
def build_st2_control_tower_monolith_36m(b: TownBuilder) -> None:
    # 1. Battered Sandstone-Concrete & Slate-Titanium Bastion Base (Z=-3.0..6.5m)
    b.tapered_prism(_chamfer_rect(6.8, 6.8, 1.6), _chamfer_rect(5.4, 5.4, 1.3), -3.0, 6.5, mat="st2_sandstone_conc", bucket="mega")
    b.tapered_prism(_chamfer_rect(5.6, 5.6, 1.3), _chamfer_rect(5.4, 5.4, 1.3), 6.2, 6.85, mat="st2_slate_titanium", bucket="struct")
    # Recessed paneled cladding on bastion sides + embedded security entry airlock on -Y
    b.paneled_facade_strip((0.0, +5.9, 3.2), 7.8, 5.4, thick=0.26, n_cols=3, n_rows=2, facing="+Y", mat="st2_sandstone_conc")
    b.paneled_facade_strip((-5.9, 0.0, 3.2), 7.8, 5.4, thick=0.26, n_cols=3, n_rows=2, facing="-X", mat="st2_sandstone_conc")
    b.paneled_facade_strip((+5.9, 0.0, 3.2), 7.8, 5.4, thick=0.26, n_cols=3, n_rows=2, facing="+X", mat="st2_sandstone_conc")
    b.include_part(mk.build_mk_int_bulkhead_frame, loc=(0.0, -5.85, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=1.05)

    # 2. Canted Trapezoidal Shaft (Z=6.8..23.6m, leaning forward slightly toward -Y!)
    # Sculpted in 4 interlocking architectural tiers with recessed expansion bands & corner fins
    tiers = [
        (6.8,  11.2, 4.4, 4.0, 0.0,  -0.35),
        (11.2, 15.6, 4.0, 3.7, -0.35, -0.80),
        (15.6, 19.8, 3.7, 3.5, -0.80, -1.25),
        (19.8, 23.6, 3.5, 3.9, -1.25, -1.55),
    ]
    for idx, (z0, z1, r0, r1, y0, y1) in enumerate(tiers):
        pb = [(x, y + y0) for (x, y) in _chamfer_rect(r0, r0 * 0.92, r0 * 0.26)]
        pt = [(x, y + y1) for (x, y) in _chamfer_rect(r1, r1 * 0.92, r1 * 0.26)]
        m_tier = "st2_sandstone_conc" if idx % 2 == 0 else "st2_slate_titanium"
        b.tapered_prism(pb, pt, z0, z1, mat=m_tier, bucket="monolith")
        # Crisp dark recessed expansion reveal collar between tiers
        pr = [(x, y + y1) for (x, y) in _chamfer_rect(r1 + 0.16, r1 * 0.92 + 0.16, r1 * 0.26)]
        b.tapered_prism(pr, pr, z1 - 0.22, z1 + 0.16, mat="st2_gunmetal_forged", bucket="struct")

    # External vertical structural titanium buttress spines along all 4 diagonal corners + rear cable spine
    for sx in (-1.0, 1.0):
        b.beam((sx * 4.5, -3.5, 6.2), (sx * 4.1, -4.9, 23.8), 0.56, 0.68, "st2_slate_titanium", bucket="struct")
        b.beam((sx * 4.5, +3.5, 6.2), (sx * 3.8, +2.0, 23.8), 0.56, 0.68, "st2_slate_titanium", bucket="struct")
    # Rear vertical conduit elevator & cable chase (+Y face)
    b.beam((0.0, 4.3, 6.5), (0.0, 2.6, 24.0), 1.65, 1.15, "st2_gunmetal_forged", bucket="struct")
    for cz in (9.0, 13.4, 17.8, 21.8):
        cy = 4.3 - (cz - 6.5) * 0.10
        b.box((0.0, cy + 0.62, cz), (1.85, 0.22, 0.36), "st2_accent_ochre", bucket="mech")

    # Track M1: Dress lower bastion +/-X & +Y faces + canted shaft +/-X flanks + rear caged maintenance ladder!
    for sx_b in (-1.0, 1.0):
        gdl.dress_blank_wall_quad(
            b,
            (sx_b * 6.0, -4.4, 0.4), (sx_b * 6.0, +4.4, 0.4),
            (sx_b * 5.4, +4.0, 6.1), (sx_b * 5.4, -4.0, 6.1),
            outward_hint=(sx_b, 0.0, 0.0),
            pal=gdl.STARPORT_V2_PAL,
            add_buttresses=True, add_louvers=True, add_pipes=True,
            add_catwalk=False, add_ladder=False, add_hatch=False, add_floods=False,
            bay_width_target=5.0,
        )
        # Canted shaft +/-X recessed cooling louvers & vertical conduit risers (Z=7.2..23.0m)
        M_sh, _, h_sh = gdl.wall_frame_from_quad(
            (sx_b * 4.3, -2.2, 7.2), (sx_b * 4.3, +2.2, 7.2),
            (sx_b * 3.8, +1.0, 22.8), (sx_b * 3.8, -3.2, 22.8),
            outward_hint=(sx_b, 0.0, 0.0),
        )
        b.push_xform(M_sh)
        gdl.add_recessed_louver_bay(b, 2.6, 3.2, center=(0.0, -0.25, -2.8), depth=0.55, slats=4, pal=gdl.STARPORT_V2_PAL)
        gdl.add_recessed_louver_bay(b, 2.4, 3.0, center=(0.0, -0.25, +3.6), depth=0.55, slats=4, pal=gdl.STARPORT_V2_PAL)
        gdl.add_pipe_manifold_run(b, length=h_sh * 0.88, vertical=True, center=(+1.55, -0.32, 0.0),
                                  n_pipes=2, pipe_r=0.14, spacing=0.38, add_valves=False, pal=gdl.STARPORT_V2_PAL)
        b.pop_xform()
    # Rear (+Y) armored service hatch on bastion + caged vertical ladder up the rear shaft to Z=23.6m balcony!
    b.push_xform(gdl.wall_frame_from_axis((0.0, +6.05, 2.1), facing="+Y", slope_deg=8.0))
    gdl.add_armored_service_hatch(b, center=(0.0, -0.18, 0.0), width=2.4, height=3.1, pal=gdl.STARPORT_V2_PAL)
    b.pop_xform()
    M_rl, _, h_rl = gdl.wall_frame_from_quad(
        (-1.8, +4.1, 6.8), (-0.8, +4.1, 6.8),
        (-0.8, +2.3, 23.6), (-1.8, +2.3, 23.6),
        outward_hint=(0.0, 1.0, 0.0),
    )
    b.push_xform(M_rl)
    gdl.add_caged_ladder_run(b, height=h_rl * 0.96, center=(0.0, -0.35, 0.0), width=0.58, cage=True, pal=gdl.STARPORT_V2_PAL)
    b.pop_xform()

    # Mid-tower mechanical telemetry collar (Z=15.4m) with vertical radiator louvers & amber strip
    b.chamfer_box((0.0, -0.80, 15.6), (8.6, 7.8, 1.45), cut=1.1, mat="st2_gunmetal_forged", bucket="struct")
    b.box((0.0, -4.72, 15.6), (5.2, 0.08, 0.14), "mk_emissive_amber", bucket="raw")
    b.atlas_quad((0.0, -4.74, 16.05), 3.4, 0.85, atlas="signage", region="sector_07_transit", facing="-Y")

    # 3. Wrap-Around External Service Balcony & Catwalk Collar (Z=23.6m, centered Y=-1.55)
    b.push_xform(Matrix.Translation(Vector((0.0, -1.55, 23.6))))
    b.ring((0.0, 0.0, 0.0), 6.85, 4.35, 0.34, "st2_slate_titanium", segs=8, bucket="struct", rot=(0.0, 0.0, math.pi / 8.0))
    b.ring((0.0, 0.0, 0.18), 6.65, 4.55, 0.08, "mk_grate", segs=8, bucket="fine", rot=(0.0, 0.0, math.pi / 8.0))
    # 8 Angled cantilever knee brackets + perimeter safety handrail stanchions
    for ai in range(8):
        a0 = ai * math.pi / 4.0 + math.pi / 8.0
        a1 = (ai + 1) * math.pi / 4.0 + math.pi / 8.0
        p0 = (math.cos(a0) * 6.65, math.sin(a0) * 6.65)
        p1 = (math.cos(a1) * 6.65, math.sin(a1) * 6.65)
        pi = (math.cos(a0) * 3.85, math.sin(a0) * 3.85)
        b.beam((pi[0], pi[1], -2.6), (p0[0], p0[1], -0.14), 0.34, 0.42, "st2_gunmetal_forged", bucket="struct")
        b.tube((p0[0], p0[1], 0.16), (p0[0], p0[1], 1.24), 0.052, "st2_gunmetal_forged", segs=8, bucket="smooth")
        b.tube((p0[0], p0[1], 0.68), (p1[0], p1[1], 0.68), 0.042, "st2_slate_titanium", segs=8, bucket="smooth")
        b.tube((p0[0], p0[1], 1.22), (p1[0], p1[1], 1.22), 0.048, "st2_accent_ochre", segs=8, bucket="smooth")

    # 4. Dramatic Overhanging Armored ATC Observation Cab (Z=24.0..29.6m, local Z=0.4..6.0 — ZERO translucent glass!)
    # Lower armored cab skirt flaring outward
    b.tapered_prism(_oct_pts(4.6), _oct_pts(5.6), 0.25, 1.75, mat="st2_sandstone_conc", bucket="monolith")
    # Wave 6B Zero-Glass Recessed Opaque Dark-Anodized Armored ATC Viewport Shell (replaces st2_visor_glass!)
    b.tapered_prism(_oct_pts(5.15), _oct_pts(5.85), 1.72, 4.45, mat="st2_armored_viewport", bucket="raw")
    # 8 Heavy canted armored window mullions + upper window transom ring
    for ai in range(8):
        a_ang = ai * math.pi / 4.0 + math.pi / 8.0
        b.beam((math.cos(a_ang) * 5.25, math.sin(a_ang) * 5.25, 1.65),
               (math.cos(a_ang) * 5.98, math.sin(a_ang) * 5.98, 4.55), 0.32, 0.44, "st2_gunmetal_forged", bucket="struct")
    # Warm glowing interior ATC perimeter strip + exterior anti-glare armored transom bar
    b.ring((0.0, 0.0, 2.35), 4.2, 3.2, 0.45, "st2_gunmetal_forged", segs=8, bucket="mech", rot=(0.0, 0.0, math.pi / 8.0))
    b.ring((0.0, 0.0, 2.62), 4.0, 3.6, 0.14, "mk_emissive_amber", segs=8, bucket="raw", rot=(0.0, 0.0, math.pi / 8.0))
    b.ring((0.0, 0.0, 3.92), 5.82, 5.56, 0.16, "st2_gunmetal_forged", segs=8, bucket="mech", rot=(0.0, 0.0, math.pi / 8.0))
    # Overhanging sloped anti-glare aerospace sun-visor cab roof (local Z=4.45..6.05)
    b.tapered_prism(_oct_pts(7.2), _oct_pts(5.8), 4.45, 5.55, mat="st2_slate_titanium", bucket="monolith")
    b.tapered_prism(_oct_pts(5.8), _oct_pts(4.9), 5.55, 6.15, mat="st2_gunmetal_forged", bucket="struct")
    # Accent teal fascia band around cab visor lip + underside amber cove
    b.ring((0.0, 0.0, 4.62), 7.22, 6.95, 0.34, "st2_accent_teal", segs=8, bucket="mech", rot=(0.0, 0.0, math.pi / 8.0))
    b.ring((0.0, 0.0, 4.38), 6.45, 6.28, 0.08, "mk_emissive_amber", segs=8, bucket="raw", rot=(0.0, 0.0, math.pi / 8.0))

    # 5. Fluted Titanium Communications Mast, Radar Bar & Sensor Arrays (local Z=6.1..13.2 -> World Z=36.8m)
    b.tapered_prism(_oct_pts(2.2), _oct_pts(1.35), 6.1, 8.2, mat="st2_sandstone_conc", bucket="struct")
    b.cylinder((0.0, 0.0, 10.6), 0.46, 5.2, "st2_slate_titanium", segs=16, bucket="smooth", r_top=0.18)
    # Fluted vertical structural ribs around mast
    for ai in range(6):
        a_ang = ai * math.pi / 3.0
        b.beam((math.cos(a_ang) * 0.56, math.sin(a_ang) * 0.56, 8.0),
               (math.cos(a_ang) * 0.24, math.sin(a_ang) * 0.24, 12.8), 0.09, 0.14, "st2_gunmetal_forged", bucket="mech")
    # Rotating dual-band slotted ATC radar bar at local Z=9.8m (world Z=33.4m)
    b.chamfer_box((0.0, 0.0, 9.85), (5.8, 0.52, 0.66), cut=0.12, mat="st2_accent_ochre", bucket="mech", rot=(0.0, 0.0, math.radians(24.0)))
    b.cylinder((0.0, 0.0, 9.35), 0.72, 0.55, "st2_gunmetal_forged", segs=16, bucket="smooth")
    # Red aviation warning beacon sphere at top (world Z=36.6m)
    b.sphere((0.0, 0.0, 13.15), 0.26, "mk_emissive_red", u_segs=14, v_segs=10, bucket="raw")

    # Embedded `micro_kit` dishes, masts & floodlights on the ATC tower roof & balcony
    b.include_part(mk.build_mk_comms_dish_assembly, loc=(2.8, 1.4, 6.15), rot_deg=(0.0, 0.0, -40.0), scale=0.88)
    b.include_part(mk.build_mk_sensor_mast_tall, loc=(-2.6, 1.8, 6.15), scale=0.92)
    b.include_part(mk.build_mk_floodlight_bank, loc=(-4.2, -4.4, 0.20), rot_deg=(0.0, 0.0, -35.0), scale=0.85)
    b.include_part(mk.build_mk_floodlight_bank, loc=(+4.2, -4.4, 0.20), rot_deg=(0.0, 0.0, +35.0), scale=0.85)

    # Wave 6B Tier-3 ATC Cab Balcony & Visor Louvers (in local ATC cab space!)
    a = t3.Tier3Adapter(b, palette=ST2_TIER3_PALETTE)
    for ai in range(4):
        ang_c = ai * math.pi * 0.5
        ca, sa = math.cos(ang_c), math.sin(ang_c)
        t3.add_angled_louver_vent_grille(a, center=(ca * 5.62, sa * 5.62, 4.18), width=3.2, height=0.52, depth=0.14, blade_count=4, rot=(0.0, 0.0, ang_c + math.pi * 0.5))
        t3.add_fresnel_strobe_beacon(a, center=(ca * 6.25, sa * 6.25, 1.38), radius=0.11, height=0.24, emitter_mat="emi_amber")
        t3.add_gusset_bracket_rib(a, center=(ca * 4.95, sa * 4.95, -0.45), length=0.72, height=0.62, thick=0.07, rot=(0.0, 0.0, ang_c))
    t3.add_machined_anchor_flange(a, center=(0.0, 0.0, 8.22), outer_r=0.88, inner_r=0.46, height=0.14, bolt_count=8)
    b.pop_xform()

    # Wave 6B Tier-3 Working Frontier ATC Base Airlock, Patched Fascia, Jury-Rigged Conduits & Mid-Collar Cooling
    # Preserves the -Y entry airlock bulkhead at (0.0, -5.85, 0.0) 100% unobstructed!
    t3.add_sliding_door_track_and_seal(a, center=(0.0, -6.02, 3.25), length=3.4, track_w=0.20, track_h=0.10, is_overhead=True)
    t3.add_grated_trench_frame(a, center=(0.0, -6.28, 0.02), length=3.2, width=0.48, depth=0.04, bar_pitch=0.075)
    t3.add_keypad_access_terminal(a, center=(+2.15, -5.98, 1.48), width=0.22, height=0.34, depth=0.07)
    t3.add_industrial_toggle_breaker_panel(a, center=(-2.25, -5.98, 1.54), width=0.46, height=0.34, depth=0.06)
    t3.add_cable_gland_junction_box(a, center=(-2.25, -5.98, 0.94), width=0.36, height=0.26, depth=0.12)
    t3.add_recessed_mfd_bezel_screen(a, center=(+3.35, -5.98, 1.72), width=0.92, height=0.58, tile="flight_departures")
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -5.52, 6.86), length=9.6, width=0.32, height=0.09, joints=3)
    for sx in (-1.0, 1.0):
        t3.add_fresnel_strobe_beacon(a, center=(sx * 2.45, -5.92, 3.68), radius=0.10, height=0.22, emitter_mat="emi_amber")
        t3.add_corrugated_ribbed_sheet_panel(a, center=(sx * 6.08, -2.4, 2.2), width=2.4, height=1.85, depth=0.07, ribs=7, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5), sheet_mat="st2_corrugated_trim")
        t3.add_cooling_fin_heatsink_block(a, center=(sx * 4.35, -0.80, 15.6), width=2.2, depth=0.24, height=0.92, fin_count=14, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5))
        t3.add_recessed_hex_bolt_plate(a, center=(sx * 4.25, -4.65, 15.6), width=0.58, height=0.42, thick=0.028, rot=(math.pi * 0.5, 0.0, 0.0))
    # Jury-rigged frontier coolant manifold elbow, shutoff valve & braided telemetry conduit on -X bastion flank
    t3.add_flanged_pipe_elbow_manifold(a, center=(-6.05, +1.8, 3.2), pipe_r=0.15, bend_r=0.34, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_rotary_handwheel_valve(a, center=(-6.22, +0.6, 2.2), radius=0.20, rot=(0.0, -math.pi * 0.5, 0.0))
    t3.add_braided_hose_loom(
        a,
        p0=(-6.02, +1.4, 2.95), p1=(-6.28, +0.4, 2.55),
        p2=(-6.28, -0.6, 2.15), p3=(-6.02, -1.6, 1.85),
        radius=0.038, strands=2, n_clamps=3,
    )


# ===========================================================================
# MODULE 4: `st2_arcade_townhouse_wide_20m`
# Cohesive 3-storey (20m wide) unified frontier terrace block w/ vaulted arcade
# ===========================================================================
def build_st2_arcade_townhouse_wide_20m(b: TownBuilder) -> None:
    # 1. Ground Foundation Plinth (Z=-2.6..0.0m) + Arcade Flagstone Floor
    b.chamfer_box((0.0, 0.0, -1.3), (20.2, 12.4, 2.6), cut=0.45, mat="st2_sandstone_conc", bucket="mega")
    b.box((0.0, -4.4, 0.04), (19.8, 3.4, 0.08), "st2_paver_stone", bucket="struct")

    # 2. Ground Floor (Z=0.0..4.0m): Shaded 5-Bay Vaulted Shop Arcade on -Y front!
    # Rear ground-floor shop core (Y=-2.8..+6.0)
    b.box((0.0, 1.6, 2.0), (19.6, 8.8, 4.0), "st2_sandstone_conc", bucket="monolith")
    # Paneled rear & side walls
    b.paneled_facade_strip((0.0, +6.05, 2.0), 19.2, 3.8, thick=0.22, n_cols=6, n_rows=1, facing="+Y", mat="st2_sandstone_conc")
    b.paneled_facade_strip((-9.85, 1.6, 2.0), 8.4, 3.8, thick=0.22, n_cols=3, n_rows=1, facing="-X", mat="st2_sandstone_conc")
    b.paneled_facade_strip((+9.85, 1.6, 2.0), 8.4, 3.8, thick=0.22, n_cols=3, n_rows=1, facing="+X", mat="st2_sandstone_conc")

    # 6 Chamfered sandstone-concrete arcade piers spanning Y=-5.8..-4.9 with titanium base shoes & arched lintels
    pier_xs = [-9.4, -5.64, -1.88, +1.88, +5.64, +9.4]
    for px in pier_xs:
        b.chamfer_box((px, -5.35, 2.0), (0.86, 1.05, 4.0), cut=0.14, mat="st2_sandstone_conc", bucket="struct")
        b.chamfer_box((px, -5.35, 0.32), (0.98, 1.18, 0.64), cut=0.10, mat="st2_slate_titanium", bucket="mech")
        b.chamfer_box((px, -5.35, 3.72), (0.98, 1.22, 0.42), cut=0.10, mat="st2_gunmetal_forged", bucket="mech")
    # Arched chamfered arcade spandrels & warm illuminated recessed storefronts (5 bays!)
    for bi in range(5):
        bx = (pier_xs[bi] + pier_xs[bi + 1]) * 0.5
        # Chamfered arch haunch spandrel corners under arcade header
        for sx in (-1.0, 1.0):
            b.beam((bx + sx * 1.48, -5.35, 2.92), (bx + sx * 0.72, -5.35, 3.68), 0.56, 0.88, "st2_sandstone_conc", bucket="struct")
        # Recessed illuminated storefront glazing & doorway at Y=-2.85
        b.window_bay((bx, -2.85, 1.85), 2.85, 2.65, depth=0.45, facing="-Y", n_mullions=2, visor_overhang=0.0, add_louvers=False)
        # Warm arcade ceiling soffit linear luminaire
        b.box((bx, -4.2, 3.82), (2.2, 0.18, 0.06), "mk_emissive_warm", bucket="raw")

    # Illuminated storefront fascia signage bands along arcade beam (Z=3.95m)
    b.chamfer_box((0.0, -5.55, 4.05), (20.2, 1.35, 0.58), cut=0.14, mat="st2_slate_titanium", bucket="struct")
    b.atlas_quad((-5.6, -6.24, 4.06), 3.1, 0.52, atlas="signage", region="sector_07_transit", facing="-Y")
    b.atlas_quad((+5.6, -6.24, 4.06), 3.1, 0.52, atlas="signage", region="hangar_bay_01", facing="-Y")
    b.box((0.0, -6.24, 4.06), (3.4, 0.08, 0.22), "st2_accent_ochre", bucket="mech")

    # 3. Second Floor (Z=4.0..8.0m): Unified Facade + Deep Cantilevered Balcony Brow!
    b.chamfer_box((0.0, 0.6, 6.0), (19.6, 10.8, 4.0), cut=0.65, mat="st2_sandstone_conc", bucket="monolith")
    b.paneled_facade_strip((0.0, -4.85, 6.0), 18.8, 3.6, thick=0.22, n_cols=6, n_rows=1, facing="-Y", mat="st2_sandstone_conc")
    b.paneled_facade_strip((0.0, +6.05, 6.0), 18.8, 3.6, thick=0.22, n_cols=6, n_rows=1, facing="+Y", mat="st2_sandstone_conc")
    b.paneled_facade_strip((-9.85, 0.6, 6.0), 10.0, 3.6, thick=0.22, n_cols=3, n_rows=1, facing="-X", mat="st2_sandstone_conc")
    b.paneled_facade_strip((+9.85, 0.6, 6.0), 10.0, 3.6, thick=0.22, n_cols=3, n_rows=1, facing="+X", mat="st2_sandstone_conc")

    # Deep cantilevered 2nd-floor balcony deck (Y=-6.65..-4.8, Z=4.1..5.3m) with angled knee struts
    b.chamfer_box((0.0, -5.85, 4.18), (19.8, 2.05, 0.34), cut=0.12, mat="st2_slate_titanium", bucket="struct")
    b.chamfer_box((0.0, -6.75, 4.82), (19.6, 0.28, 0.96), cut=0.06, mat="st2_sandstone_conc", bucket="struct")
    b.box((0.0, -6.75, 5.34), (19.7, 0.36, 0.10), "st2_gunmetal_forged", bucket="mech")
    b.box((0.0, -6.92, 4.45), (18.8, 0.06, 0.08), "mk_emissive_amber", bucket="raw")
    for px in pier_xs:
        b.beam((px, -5.55, 3.35), (px, -6.68, 4.12), 0.24, 0.28, "st2_gunmetal_forged", bucket="mech")

    # 2nd-floor deeply recessed windows with cantilevered visors
    for wx in (-6.6, -2.2, +2.2, +6.6):
        b.window_bay((wx, -4.9, 6.15), 2.8, 2.1, depth=0.48, facing="-Y", n_mullions=1, visor_overhang=0.68)
        b.window_bay((wx, +6.1, 6.15), 2.8, 2.0, depth=0.48, facing="+Y", n_mullions=1, visor_overhang=0.52)

    # 4. Third Floor (Z=8.0..11.6m): Stepped-Back Residential Loft + Sweeping Sun-Visor Crown
    b.chamfer_box((0.0, 1.2, 9.8), (18.4, 9.4, 3.6), cut=0.65, mat="st2_plaster_warm", bucket="monolith")
    b.paneled_facade_strip((0.0, -3.55, 9.8), 17.6, 3.2, thick=0.20, n_cols=5, n_rows=1, facing="-Y", mat="st2_plaster_warm")
    b.paneled_facade_strip((0.0, +5.95, 9.8), 17.6, 3.2, thick=0.20, n_cols=5, n_rows=1, facing="+Y", mat="st2_sandstone_conc")
    # Muted teal architectural band + asymmetric projecting left-side studio bay
    b.chamfer_box((-5.2, -4.3, 9.8), (6.4, 2.0, 3.5), cut=0.32, mat="st2_slate_titanium", bucket="struct")
    b.window_bay((-5.2, -5.32, 9.85), 4.4, 1.9, depth=0.46, facing="-Y", n_mullions=2, visor_overhang=0.76)
    for wx in (+1.6, +6.0):
        b.window_bay((wx, -3.6, 9.85), 2.8, 1.9, depth=0.46, facing="-Y", n_mullions=1, visor_overhang=0.68)

    # Cantilevered sloped roof sun-hood (Z=11.5..12.35m) + parapet trim
    b.tapered_prism(_chamfer_rect(10.4, 6.4, 0.9), _chamfer_rect(9.8, 5.8, 0.8), 11.45, 12.15, mat="st2_slate_titanium", bucket="monolith", center=(0.0, 0.8, 0.0))
    b.box((0.0, -4.9, 11.42), (18.6, 0.14, 0.08), "st2_accent_teal", bucket="mech")

    # 5. Utilitarian Rooftop Aerospace Hardware + Street-Level Blade Sign
    # Track M1: Dress exposed +/-X end walls with titanium pilasters, upper louver vents & conduit chases!
    for sx_e, fc_e in ((-1.0, "-X"), (+1.0, "+X")):
        b.push_xform(gdl.wall_frame_from_axis((sx_e * 9.85, 1.2, 4.0), facing=fc_e, slope_deg=0.0))
        for rx_e in (-3.8, 0.0, +3.8):
            b.chamfer_box((rx_e, -0.22, 0.0), (0.48, 0.42, 7.8), cut=0.07, mat="st2_slate_titanium", bucket="struct")
        gdl.add_recessed_louver_bay(b, 2.8, 1.8, center=(-1.9, -0.24, 1.85), depth=0.45, slats=4, pal=gdl.STARPORT_V2_PAL)
        gdl.add_pipe_manifold_run(b, length=7.2, vertical=True, center=(+2.2, -0.28, 0.0),
                                  n_pipes=2, pipe_r=0.11, spacing=0.32, add_valves=False, pal=gdl.STARPORT_V2_PAL)
        gdl.add_wall_floodlight_pod(b, center=(0.0, -0.22, 3.2), scale=0.72, pal=gdl.STARPORT_V2_PAL)
        b.pop_xform()
    b.include_part(mkf.build_mkf_atmo_condenser_fin_unit, loc=(-6.2, 2.2, 12.15), scale=0.95)
    b.include_part(mkf.build_mkf_water_cistern_pod, loc=(+6.4, 2.6, 12.15), scale=0.92)
    b.include_part(mkf.build_mkf_solar_wing_panel_4m, loc=(0.4, 2.4, 12.15), rot_deg=(0.0, 0.0, 12.0), scale=0.96)
    b.include_part(mk.build_mk_hvac_louver_bay_4m, loc=(+5.8, -1.6, 12.15), rot_deg=(0.0, 0.0, 0.0), scale=0.82)
    b.include_part(mkf.build_mkf_neon_blade_sign_unit, loc=(-9.85, -5.4, 4.6), rot_deg=(0.0, 0.0, -90.0), scale=0.95)

    # Wave 5A Tier-3 Eye-Level Vaulted Arcade Piers, Sidewalk Drains, Shopfront Terminals & Balcony Coping
    a = t3.Tier3Adapter(b, palette=ST2_TIER3_PALETTE)
    for px in pier_xs:
        t3.add_recessed_hex_bolt_plate(a, center=(px, -5.88, 0.42), width=0.46, height=0.32, thick=0.024, rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_gusset_bracket_rib(a, center=(px, -5.58, 3.65), length=0.48, height=0.42, thick=0.048, rot=(0.0, 0.0, -math.pi * 0.5))
        t3.add_rivet_seam_strip(a, p0=(px, -5.88, 0.72), p1=(px, -5.88, 3.52), width=0.075, pitch=0.28, up=(0.0, -1.0, 0.0))
    for bi in range(5):
        bx = (pier_xs[bi] + pier_xs[bi + 1]) * 0.5
        t3.add_grated_trench_frame(a, center=(bx, -4.45, 0.06), length=2.8, width=0.38, depth=0.04, bar_pitch=0.075)
        if bi in (0, 2, 4):
            t3.add_keypad_access_terminal(a, center=(bx + 1.56, -2.88, 1.42), width=0.18, height=0.28, depth=0.06)
        else:
            t3.add_cable_gland_junction_box(a, center=(bx - 1.56, -2.88, 1.32), width=0.30, height=0.22, depth=0.10)
    t3.add_industrial_toggle_breaker_panel(a, center=(-9.35, -2.88, 1.48), width=0.40, height=0.28, depth=0.055)
    t3.add_compression_latch_handle(a, center=(+9.35, -2.88, 1.24), width=0.16, height=0.22, depth=0.042)
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -6.75, 5.42), length=19.4, width=0.34, height=0.095, joints=4)
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -4.92, 12.18), length=18.2, width=0.38, height=0.10, joints=4)
    for sx in (-1.0, 1.0):
        t3.add_cooling_fin_heatsink_block(a, center=(sx * 9.88, 3.6, 2.2), width=1.15, depth=0.20, height=0.62, fin_count=12, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5))
        t3.add_fresnel_strobe_beacon(a, center=(sx * 9.35, -6.68, 5.52), radius=0.085, height=0.18, emitter_mat="emi_amber")


# ===========================================================================
# MODULE 5: `st2_arcade_townhouse_narrow_12m`
# Adapted 2-storey (12m wide) chamfered corner merchant townhouse variant
# ===========================================================================
def build_st2_arcade_townhouse_narrow_12m(b: TownBuilder) -> None:
    # 1. Foundation Plinth with dramatic 45-deg chamfered corner prow (-X/-Y corner)
    prow_poly = [
        (-3.2, -5.6), (6.0, -5.6), (6.0, 5.4), (-6.0, 5.4), (-6.0, -2.8),
    ]
    b.extrude_poly(prow_poly, 2.6, axis="Z", center=(0.0, 0.0, -1.3), mat="st2_sandstone_conc", bucket="mega")

    # 2. Ground Floor Merchant Shop (Z=0.0..3.8m) with angled chamfered corner entrance!
    b.extrude_poly(prow_poly, 3.8, axis="Z", center=(0.0, 0.0, 1.9), mat="st2_sandstone_conc", bucket="monolith")
    # Paneled expansion seams on street-facing sides
    b.paneled_facade_strip((1.5, -5.65, 1.9), 8.2, 3.4, thick=0.22, n_cols=3, n_rows=1, facing="-Y", mat="st2_sandstone_conc")
    b.paneled_facade_strip((-6.05, 1.4, 1.9), 7.4, 3.4, thick=0.22, n_cols=3, n_rows=1, facing="-X", mat="st2_sandstone_conc")
    b.paneled_facade_strip((0.0, +5.45, 1.9), 11.4, 3.4, thick=0.22, n_cols=4, n_rows=1, facing="+Y", mat="st2_sandstone_conc")
    b.paneled_facade_strip((+6.05, 0.0, 1.9), 10.4, 3.4, thick=0.22, n_cols=3, n_rows=1, facing="+X", mat="st2_sandstone_conc")

    # Chamfered 45-deg corner entry hood & recessed doorway facing (-X, -Y — ZERO glass!)
    a = t3.Tier3Adapter(b, palette=ST2_TIER3_PALETTE)
    b.push_xform(Matrix.Translation(Vector((-4.6, -4.2, 0.0))) @ Matrix.Rotation(math.radians(-45.0), 4, "Z"))
    b.chamfer_box((0.0, -0.15, 1.75), (3.1, 0.65, 3.5), cut=0.14, mat="st2_gunmetal_forged", bucket="struct")
    b.box((0.0, 0.02, 1.65), (2.2, 0.14, 2.95), "st2_armored_viewport", bucket="raw")
    b.box((0.0, -0.06, 2.35), (2.25, 0.18, 0.12), "st2_slate_titanium", bucket="mech")
    b.chamfer_box((0.0, -1.1, 3.55), (3.8, 2.2, 0.36), cut=0.10, mat="st2_accent_ochre", bucket="struct")
    b.box((0.0, -2.18, 3.48), (3.2, 0.08, 0.08), "mk_emissive_amber", bucket="raw")
    b.atlas_quad((0.0, -2.22, 3.60), 2.4, 0.56, atlas="signage", region="sector_07_transit", facing="-Y")
    # Wave 5A Tier-3 45-deg corner entrance door track, hinges, latch, keypad & threshold drain
    t3.add_sliding_door_track_and_seal(a, center=(0.0, -0.36, 3.22), length=2.65, track_w=0.18, track_h=0.09, is_overhead=True)
    t3.add_grated_trench_frame(a, center=(0.0, -0.68, 0.02), length=2.3, width=0.42, depth=0.04, bar_pitch=0.075)
    t3.add_keypad_access_terminal(a, center=(+1.36, -0.36, 1.42), width=0.18, height=0.28, depth=0.06)
    t3.add_compression_latch_handle(a, center=(+0.88, -0.08, 1.18), width=0.15, height=0.22, depth=0.042)
    for hz in (0.65, 1.75, 2.75):
        t3.add_hinge_knuckle_pin(a, center=(-1.12, -0.08, hz), length=0.28, leaf_w=0.09)
    t3.add_fresnel_strobe_beacon(a, center=(-1.38, -0.36, 3.30), radius=0.08, height=0.18, emitter_mat="emi_amber")
    b.pop_xform()

    # Ground-floor recessed shop window + corrugated shade brow on -Y face
    b.window_bay((+2.2, -5.68, 1.95), 4.2, 2.2, depth=0.45, facing="-Y", n_mullions=2, visor_overhang=0.85)
    # Embedded shuttered window on -X side + street blade sign
    b.include_part(mkf.build_mkf_shutter_window_4m, loc=(-6.02, 1.4, 1.0), rot_deg=(0.0, 0.0, -90.0), scale=0.88)
    b.include_part(mkf.build_mkf_neon_blade_sign_unit, loc=(+5.8, -5.75, 2.6), rot_deg=(0.0, 0.0, 0.0), scale=0.92)

    # 3. Second Floor Asymmetric Cantilevered Upper Loft (Z=3.8..7.8m)
    # Belt band + projecting slate-titanium cantilevered bay on the right/front + open left roof terrace!
    b.extrude_poly(prow_poly, 0.42, axis="Z", center=(0.0, 0.0, 3.92), mat="st2_slate_titanium", bucket="struct")
    b.chamfer_box((1.2, 0.4, 5.9), (9.2, 9.6, 3.9), cut=0.55, mat="st2_plaster_warm", bucket="monolith")
    b.paneled_facade_strip((1.2, -4.45, 5.9), 8.4, 3.4, thick=0.20, n_cols=3, n_rows=1, facing="-Y", mat="st2_plaster_warm")
    b.paneled_facade_strip((1.2, +5.25, 5.9), 8.4, 3.4, thick=0.20, n_cols=3, n_rows=1, facing="+Y", mat="st2_sandstone_conc")
    b.paneled_facade_strip((+5.85, 0.4, 5.9), 8.8, 3.4, thick=0.20, n_cols=3, n_rows=1, facing="+X", mat="st2_sandstone_conc")
    # Cantilevered titanium bay window overhanging the front street (-Y)
    b.chamfer_box((2.0, -5.2, 6.0), (5.2, 1.8, 3.1), cut=0.26, mat="st2_slate_titanium", bucket="struct")
    b.window_bay((2.0, -6.12, 6.05), 4.0, 1.85, depth=0.42, facing="-Y", n_mullions=2, visor_overhang=0.72)
    b.box((2.0, -6.18, 4.55), (4.6, 0.10, 0.14), "st2_accent_teal", bucket="mech")

    # Left open 2nd-floor terrace parapet + draped catenary canvas sun-sail pergola!
    b.chamfer_box((-4.6, 0.4, 4.55), (2.6, 8.8, 0.92), cut=0.08, mat="st2_sandstone_conc", bucket="struct")
    b.chamfer_box((-4.6, 0.4, 4.65), (2.1, 8.2, 0.85), cut=0.06, mat="st2_paver_stone", bucket="raw")
    for py in (-3.2, +3.6):
        b.tube((-5.6, py, 4.1), (-5.6, py, 7.2), 0.09, "st2_gunmetal_forged", segs=10, bucket="smooth")
    b.catenary_cloth(
        width=2.8, depth=6.4, sag_x=0.14, sag_y=0.22, slope_z=-0.28,
        center=(-4.4, 0.2, 6.95), mat="mkf_canvas_tarp",
    )

    # 4. Roof Visor Hood + Utilitarian Roof Hardware (Z=7.8..10.4m)
    # Track M1: Dress exposed +X and +Y rear walls with titanium corner pilasters, upper louver vents & conduits!
    b.push_xform(gdl.wall_frame_from_axis((+6.02, 0.2, 3.9), facing="+X", slope_deg=0.0))
    for rx_e in (-4.2, 0.0, +4.2):
        b.chamfer_box((rx_e, -0.20, 0.0), (0.44, 0.38, 7.6), cut=0.06, mat="st2_slate_titanium", bucket="struct")
    gdl.add_recessed_louver_bay(b, 3.0, 1.8, center=(0.0, -0.22, 1.9), depth=0.42, slats=4, pal=gdl.STARPORT_V2_PAL)
    gdl.add_pipe_manifold_run(b, length=7.0, vertical=True, center=(-2.4, -0.26, 0.0),
                              n_pipes=2, pipe_r=0.10, spacing=0.28, add_valves=False, pal=gdl.STARPORT_V2_PAL)
    b.pop_xform()
    b.push_xform(gdl.wall_frame_from_axis((0.2, +5.42, 3.9), facing="+Y", slope_deg=0.0))
    gdl.add_recessed_louver_bay(b, 3.4, 1.8, center=(0.0, -0.22, 1.9), depth=0.42, slats=4, pal=gdl.STARPORT_V2_PAL)
    gdl.add_armored_service_hatch(b, center=(-2.2, -0.16, -2.2), width=1.9, height=2.6, pal=gdl.STARPORT_V2_PAL)
    b.pop_xform()
    b.tapered_prism(_chamfer_rect(5.4, 5.5, 0.7), _chamfer_rect(4.9, 5.0, 0.6), 7.82, 8.45, mat="st2_slate_titanium", bucket="monolith", center=(1.2, 0.4, 0.0))
    b.include_part(mkf.build_mkf_atmo_condenser_fin_unit, loc=(3.2, 2.2, 8.45), scale=0.88)
    b.include_part(mk.build_mk_conduit_riser_4m, loc=(+5.92, -3.2, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=1.0)
    b.include_part(mk.build_mk_sensor_mast_tall, loc=(-1.2, 3.4, 8.45), scale=0.72)

    # Wave 5A Tier-3 Pergola Awning Tension Struts, Terrace Coping, Facade Anchor Plates & Street Utility Boxes
    for py_s in (-2.8, +0.4, +3.4):
        t3.add_awning_tension_strut_and_grommet(a, p_wall=(-3.45, py_s, 7.35), p_edge=(-5.55, py_s, 6.82), strut_r=0.026)
    t3.add_architectural_coping_drip_trim(a, center=(-5.82, 0.4, 5.05), length=8.4, width=0.28, height=0.09, joints=2, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_architectural_coping_drip_trim(a, center=(+1.2, -4.45, 8.48), length=9.6, width=0.34, height=0.095, joints=2)
    t3.add_industrial_toggle_breaker_panel(a, center=(-0.45, -5.66, 1.48), width=0.40, height=0.28, depth=0.055)
    t3.add_cable_gland_junction_box(a, center=(-0.45, -5.66, 0.90), width=0.32, height=0.24, depth=0.11)
    t3.add_recessed_hex_bolt_plate(a, center=(+5.25, -5.66, 0.58), width=0.44, height=0.30, thick=0.024, rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_gusset_bracket_rib(a, center=(+2.0, -4.42, 4.42), length=0.52, height=0.44, thick=0.048, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_cooling_fin_heatsink_block(a, center=(+6.06, -1.2, 1.85), width=1.05, depth=0.20, height=0.58, fin_count=10, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_rivet_seam_strip(a, p0=(+5.85, -5.66, 0.45), p1=(+5.85, -5.66, 3.65), width=0.08, pitch=0.30, up=(0.0, -1.0, 0.0))


# ===========================================================================
# MODULE 6: `st2_cargo_customs_warehouse_28m`
# Heavy 28m x 18m x 12m unified arched-rib customs & freight depot
# ===========================================================================
def build_st2_cargo_customs_warehouse_28m(b: TownBuilder) -> None:
    # 1. Heavy Battered Concrete Loading Dock Plinth (Z=-2.5..0.0m)
    b.tapered_prism(_chamfer_rect(14.8, 9.8, 1.6), _chamfer_rect(14.2, 9.2, 1.4), -2.5, 0.0, mat="st2_sandstone_conc", bucket="mega")

    # 2. Main Vaulted Warehouse Shell (28m along X, 18m along Y, Z=0.0..11.2m)
    # Chamfered hexagonal arched cross-section extruded along X!
    arch_pts = [
        (-8.8, 0.0), (+8.8, 0.0), (+8.8, 6.4),
        (+6.2, 10.6), (-6.2, 10.6), (-8.8, 6.4),
    ]
    b.extrude_poly(arch_pts, 27.0, axis="X", center=(0.0, 0.0, 0.0), mat="st2_sandstone_conc", bucket="monolith")
    # Recessed weathered corrugated cladding panels along the upper vault slopes & side bays
    for sx in (-10.8, -6.4, +6.4, +10.8):
        b.corrugated_sheet(3.8, 5.4, center=(sx, -8.88, 3.2), mat="st2_corrugated_trim", vertical_waves=True)
        b.corrugated_sheet(3.8, 5.4, center=(sx, +8.88, 3.2), mat="st2_corrugated_trim", vertical_waves=True)
    # Paneled concrete end gables (-X and +X) — ZERO bare slabs!
    b.paneled_facade_strip((-13.55, 0.0, 4.4), 15.8, 7.6, thick=0.26, n_cols=5, n_rows=2, facing="-X", mat="st2_sandstone_conc")
    b.paneled_facade_strip((+13.55, 0.0, 4.4), 15.8, 7.6, thick=0.26, n_cols=5, n_rows=2, facing="+X", mat="st2_sandstone_conc")
    # Track M1: Structural steel gable buttress ribs, upper exhaust louver banks, armored personnel hatch & floods on +/-X gables!
    for sx_g, fc_g in ((-1.0, "-X"), (+1.0, "+X")):
        b.push_xform(gdl.wall_frame_from_axis((sx_g * 13.62, 0.0, 5.2), facing=fc_g, slope_deg=0.0))
        for rx_g, rh_g in ((-6.2, 6.2), (-2.6, 9.6), (+2.6, 9.6), (+6.2, 6.2)):
            b.chamfer_box((rx_g, -0.28, -5.2 + rh_g * 0.5), (0.58, 0.65, rh_g), cut=0.09, mat="st2_slate_titanium", bucket="struct")
        gdl.add_recessed_louver_bay(b, 4.6, 2.4, center=(0.0, -0.26, 2.7), depth=0.58, slats=5, pal=gdl.STARPORT_V2_PAL)
        gdl.add_wall_floodlight_pod(b, center=(0.0, -0.28, 4.4), scale=0.92, pal=gdl.STARPORT_V2_PAL)
        if sx_g < 0:
            gdl.add_armored_service_hatch(b, center=(0.0, -0.22, -3.5), width=2.4, height=3.0, pal=gdl.STARPORT_V2_PAL)
        b.pop_xform()

    # 3. Seven Monumental External Arched Titanium Portal Ribs (every 4.2m along X!)
    rib_pts_out = [
        (-9.35, 0.0), (+9.35, 0.0), (+9.35, 6.6),
        (+6.55, 11.25), (-6.55, 11.25), (-9.35, 6.6),
    ]
    for ri in range(7):
        rx = -12.6 + ri * 4.2
        b.extrude_poly(rib_pts_out, 0.68, axis="X", center=(rx, 0.0, 0.0), mat="st2_slate_titanium", bucket="struct")
        # Footing steel gusset shoes at base of every rib
        for sy in (-9.35, +9.35):
            b.chamfer_box((rx, sy, 0.65), (1.05, 0.95, 1.30), cut=0.14, mat="st2_gunmetal_forged", bucket="mech")

    # 4. Wide Recessed Front Loading Bay (X=-4.8..+4.8, Y=-9.0, Z=0.0..5.6m)
    b.chamfer_box((0.0, -8.95, 2.95), (10.6, 1.15, 5.9), cut=0.35, mat="st2_gunmetal_forged", bucket="struct")
    # Deep shadowed interior bay recess + partially raised slatted armored blast shutter door!
    b.box((0.0, -8.45, 2.75), (9.2, 0.90, 5.3), "st2_dark_recess", bucket="raw")
    for si in range(7):
        b.box((0.0, -8.78, 3.65 + si * 0.28), (9.1, 0.18, 0.22), "st2_slate_titanium", bucket="mech")
    # Hazard yellow dock bumpers & backlit customs bay signage
    for sx in (-4.95, +4.95):
        b.chamfer_box((sx, -9.45, 1.15), (0.58, 0.45, 2.2), cut=0.08, mat="mk_hazard_yellow", bucket="mech")
    b.atlas_quad((-2.4, -9.56, 6.25), 3.8, 0.95, atlas="signage", region="hangar_bay_01", facing="-Y")
    b.atlas_quad((+2.4, -9.56, 6.25), 3.8, 0.95, atlas="signage", region="mag_lock_deck", facing="-Y")
    b.box((0.0, -9.42, 5.65), (9.0, 0.12, 0.10), "mk_emissive_amber", bucket="raw")

    # 5. Projecting Overhead Exterior Gantry Monorail Beam + Trolley Hoist!
    b.ibeam((0.0, -5.5, 7.6), (0.0, -13.2, 7.6), depth=0.68, flange_w=0.46, mat="st2_accent_ochre", bucket="struct", roll_deg=90.0)
    # Diagonal suspension struts bracing the projecting monorail back to the roof ridge
    for sx in (-1.6, +1.6):
        b.beam((sx, -8.8, 9.8), (0.0, -12.6, 7.75), 0.20, 0.24, "st2_gunmetal_forged", bucket="mech")
    # Wheeled gantry trolley & hoist drum block
    b.chamfer_box((0.0, -11.4, 7.15), (1.35, 1.65, 0.72), cut=0.10, mat="st2_gunmetal_forged", bucket="mech")
    b.cylinder((0.0, -11.4, 6.65), 0.26, 0.78, "st2_accent_ochre", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    for cx in (-0.28, +0.28):
        b.tube((cx, -11.4, 6.55), (cx, -11.4, 4.95), 0.035, "st2_steel_painted", segs=8, bucket="smooth")
    b.chamfer_box((0.0, -11.4, 4.78), (0.95, 0.52, 0.42), cut=0.06, mat="mk_hazard_yellow", bucket="mech")

    # 6. Rooftop Exhaust Turbine Cowls + Bolted Pipe Chases + Side Access Stair
    for tx in (-7.2, 0.0, +7.2):
        b.cylinder((tx, 0.0, 11.4), 1.35, 1.35, "st2_gunmetal_forged", segs=18, bucket="struct")
        b.ring((tx, 0.0, 12.1), 1.48, 1.15, 0.36, "st2_accent_teal", segs=18, bucket="mech")
    b.include_part(mk.build_mk_pipe_bundle_4m, loc=(-13.85, -3.5, 1.2), rot_deg=(0.0, 0.0, 90.0), scale=1.05)
    b.include_part(mk.build_mk_pipe_bundle_4m, loc=(-13.85, +3.5, 1.2), rot_deg=(0.0, 0.0, 90.0), scale=1.05)
    b.include_part(mk.build_mk_cryo_sphere_cluster, loc=(+14.8, -2.5, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=1.05)
    b.include_part(mk.build_mk_stair_flight_4m, loc=(+14.4, +3.6, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=1.0)
    b.include_part(mk.build_mk_floodlight_bank, loc=(-5.8, -9.2, 6.2), rot_deg=(0.0, 0.0, -18.0), scale=0.88)
    b.include_part(mk.build_mk_floodlight_bank, loc=(+5.8, -9.2, 6.2), rot_deg=(0.0, 0.0, +18.0), scale=0.88)

    # Wave 5A Tier-3 Loading Bay Blast-Shutter Track, Manifest Station, Portal Rib Anchors & Pipe Manifold
    a = t3.Tier3Adapter(b, palette=ST2_TIER3_PALETTE)
    t3.add_sliding_door_track_and_seal(a, center=(0.0, -9.12, 5.75), length=9.8, track_w=0.24, track_h=0.12, is_overhead=True)
    t3.add_grated_trench_frame(a, center=(0.0, -9.42, 0.02), length=8.6, width=0.52, depth=0.045, bar_pitch=0.08)
    for tx in (-4.2, -1.6, +1.6, +4.2):
        t3.add_tie_down_d_ring_recess(a, center=(tx, -9.05, 0.02), size=0.30, depth=0.04, ring_r=0.085)
    t3.add_keypad_access_terminal(a, center=(+5.75, -9.02, 1.46), width=0.22, height=0.34, depth=0.07)
    t3.add_recessed_mfd_bezel_screen(a, center=(+6.95, -9.02, 1.72), width=0.88, height=0.56, tile="cargo_manifest")
    t3.add_industrial_toggle_breaker_panel(a, center=(-5.85, -9.02, 1.52), width=0.44, height=0.32, depth=0.06)
    t3.add_cable_gland_junction_box(a, center=(-5.85, -9.02, 0.92), width=0.36, height=0.26, depth=0.12)
    for sx in (-1.0, 1.0):
        t3.add_fresnel_strobe_beacon(a, center=(sx * 5.25, -9.12, 5.88), radius=0.11, height=0.24, emitter_mat="emi_amber")
    t3.add_fresnel_strobe_beacon(a, center=(0.0, -11.4, 7.56), radius=0.10, height=0.22, emitter_mat="emi_amber")
    for ri in range(7):
        rx = -12.6 + ri * 4.2
        t3.add_recessed_hex_bolt_plate(a, center=(rx, -9.85, 0.65), width=0.52, height=0.38, thick=0.026, rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_gusset_bracket_rib(a, center=(rx, -9.35, 6.25), length=0.54, height=0.46, thick=0.052, rot=(0.0, 0.0, -math.pi * 0.5))
    # -X exterior pressurized pipe manifold valves, elbows, cooling fins & braided hose
    t3.add_flanged_pipe_elbow_manifold(a, center=(-13.85, 0.0, 1.85), pipe_r=0.14, bend_r=0.32, rot=(0.0, 0.0, math.pi))
    t3.add_rotary_handwheel_valve(a, center=(-14.08, -1.2, 1.65), radius=0.20, rot=(0.0, -math.pi * 0.5, 0.0))
    t3.add_cooling_fin_heatsink_block(a, center=(-13.68, +6.2, 2.2), width=1.25, depth=0.22, height=0.68, fin_count=12, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_braided_hose_loom(
        a, p0=(-13.85, -1.8, 2.2), p1=(-14.15, -0.8, 2.5), p2=(-14.15, +0.4, 2.5), p3=(-13.85, +1.4, 2.2),
        radius=0.042, strands=2, n_clamps=3,
    )
    t3.add_rivet_seam_strip(a, p0=(-12.2, -9.02, 5.85), p1=(+12.2, -9.02, 5.85), width=0.10, pitch=0.42, up=(0.0, -1.0, 0.0))


# ===========================================================================
# MODULE 7: `st2_civic_plaza_monument_16m`
# Stepped Octagonal Plaza Amphitheater + Illuminated Astrolabe Condenser Fountain
# ===========================================================================
def build_st2_civic_plaza_monument_16m(b: TownBuilder) -> None:
    # 1. Three Broad Stepped Octagonal Amphitheater Plinth Tiers (16m diameter, Z=-1.6..0.72m)
    b.tapered_prism(_oct_pts(8.4), _oct_pts(8.1), -1.6, 0.24, mat="st2_paver_stone", bucket="mega")
    b.tapered_prism(_oct_pts(7.2), _oct_pts(7.0), 0.24, 0.48, mat="st2_paver_stone", bucket="struct")
    b.tapered_prism(_oct_pts(6.0), _oct_pts(5.85), 0.48, 0.72, mat="st2_sandstone_conc", bucket="struct")
    # Titanium step nosing collars + recessed warm linear step LEDs
    for r_step, z_step in ((8.06, 0.23), (6.96, 0.47), (5.82, 0.71)):
        b.ring((0.0, 0.0, z_step), r_step + 0.08, r_step - 0.14, 0.06, "st2_slate_titanium", segs=8, bucket="mech", rot=(0.0, 0.0, math.pi / 8.0))
        b.ring((0.0, 0.0, z_step - 0.06), r_step + 0.06, r_step - 0.02, 0.04, "mk_emissive_amber", segs=8, bucket="raw", rot=(0.0, 0.0, math.pi / 8.0))

    # 2. Central Atmospheric Water-Condenser Catchment Basin (6.8m diameter, Z=0.72..1.48m — ZERO translucent water!)
    b.ring((0.0, 0.0, 1.08), 3.45, 2.85, 0.76, "st2_sandstone_conc", segs=8, bucket="struct", rot=(0.0, 0.0, math.pi / 8.0))
    b.ring((0.0, 0.0, 1.48), 3.52, 2.80, 0.14, "st2_slate_titanium", segs=8, bucket="mech", rot=(0.0, 0.0, math.pi / 8.0))
    # Wave 6B Zero-Glass Dark-Anodized Condenser Sump Floor + Concentric Grated Catchment Screen (replaces st2_water_basin!)
    b.cylinder((0.0, 0.0, 1.16), 2.90, 0.08, "st2_armored_viewport", segs=24, bucket="raw")
    b.ring((0.0, 0.0, 1.26), 2.82, 1.38, 0.05, "mk_grate", segs=24, bucket="fine")
    b.ring((0.0, 0.0, 1.02), 2.65, 2.45, 0.06, "mk_emissive_cyan", segs=24, bucket="raw")

    # 3. Sculpted Atmospheric Water-Condenser Column + 3 Nested Gyroscopic Astrolabe Rings (Z=1.2..8.6m)
    b.tapered_prism(_oct_pts(1.35), _oct_pts(0.88), 0.72, 2.6, mat="st2_sandstone_conc", bucket="struct")
    b.cylinder((0.0, 0.0, 4.1), 0.62, 3.2, "st2_slate_titanium", segs=20, bucket="smooth", r_top=0.38)
    # 8 radial copper-brass condensation collector fins around lower column
    for ai in range(8):
        ang = ai * math.pi / 4.0
        b.push_xform(Matrix.Rotation(ang, 4, "Z"))
        b.chamfer_box((0.82, 0.0, 3.15), (0.64, 0.10, 1.95), cut=0.04, mat="mkf_brass_copper", bucket="mech")
        b.box((0.92, 0.0, 2.22), (0.36, 0.08, 0.16), "mk_emissive_cyan", bucket="raw")
        b.pop_xform()

    # Astrolabe gimbal centerpiece at Z = 5.95m (3 nested tilted machined titanium & brass rings!)
    b.push_xform(Matrix.Translation(Vector((0.0, 0.0, 5.95))))
    # Outer vertical structural meridian ring (R = 2.35m)
    b.ring((0.0, 0.0, 0.0), 2.38, 2.12, 0.24, "st2_slate_titanium", segs=36, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
    # Middle tilted brass ecliptic ring (R = 1.95m)
    b.ring((0.0, 0.0, 0.0), 1.96, 1.74, 0.18, "mkf_brass_copper", segs=32, bucket="mech", rot=(math.radians(52.0), math.radians(24.0), 0.0))
    # Inner tilted telemetry ring (R = 1.48m)
    b.ring((0.0, 0.0, 0.0), 1.48, 1.32, 0.14, "st2_accent_teal", segs=28, bucket="mech", rot=(math.radians(-42.0), math.radians(58.0), 0.0))
    # Degree tick lugs & orbital brass nodes on outer ring
    for ti in range(12):
        ta = ti * math.pi / 6.0
        b.box((math.cos(ta) * 2.44, 0.0, math.sin(ta) * 2.44), (0.16, 0.22, 0.16), "mkf_brass_copper", bucket="fine", rot=(0.0, -ta, 0.0))
    # Glowing amber navigational star-core sphere & axial spire
    b.sphere((0.0, 0.0, 0.0), 0.44, "mk_emissive_amber", u_segs=20, v_segs=14, bucket="raw")
    b.ring((0.0, 0.0, 0.0), 0.72, 0.62, 0.10, "st2_gunmetal_forged", segs=20, bucket="mech", rot=(math.radians(30.0), 0.0, 0.0))
    b.cylinder((0.0, 0.0, 2.75), 0.10, 1.25, "mkf_brass_copper", segs=12, bucket="smooth", r_top=0.02)
    b.pop_xform()

    # 4. Ringed by 4 Built-In Civic Planter Benches + 4 Sculpted Bonsai Planter Trees + 2 Transit Totems!
    for ai in range(4):
        ang = ai * 90.0
        rad = math.radians(ang)
        bx, by = math.cos(rad) * 5.35, math.sin(rad) * 5.35
        b.include_part(mkf.build_mkf_civic_planter_bench_4m, loc=(bx, by, 0.48), rot_deg=(0.0, 0.0, ang + 90.0), scale=0.88)

        # Diagonal corners: sculpted gnarled bonsai plaza trees!
        ang_t = ang + 45.0
        rad_t = math.radians(ang_t)
        tx, ty = math.cos(rad_t) * 6.05, math.sin(rad_t) * 6.05
        b.include_part(mkf.build_mkf_sculpted_planter_tree, loc=(tx, ty, 0.48), rot_deg=(0.0, 0.0, ang_t * 1.3), scale=0.96)

    b.include_part(mkf.build_mkf_transit_totem_holo, loc=(-7.4, -3.2, 0.24), rot_deg=(0.0, 0.0, 24.0), scale=0.92)
    b.include_part(mkf.build_mkf_transit_totem_holo, loc=(+7.4, +3.2, 0.24), rot_deg=(0.0, 0.0, -156.0), scale=0.92)

    # Wave 6B Tier-3 Working Frontier Water-Condenser Plaza: Sump Grates, Pump Valves, Condensation Fins & Service Boxes
    a = t3.Tier3Adapter(b, palette=ST2_TIER3_PALETTE)
    t3.add_machined_anchor_flange(a, center=(0.0, 0.0, 2.62), outer_r=0.92, inner_r=0.58, height=0.12, bolt_count=10)
    for ai in range(4):
        ang_q = ai * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(ang_q), math.sin(ang_q)
        # Flush rainwater/condensate sump grates & bolted rim splice plates around octagonal basin
        t3.add_grated_trench_frame(a, center=(ca * 4.05, sa * 4.05, 0.74), length=1.65, width=0.44, depth=0.04, bar_pitch=0.075, rot=(0.0, 0.0, ang_q + math.pi * 0.5))
        t3.add_recessed_hex_bolt_plate(a, center=(ca * 3.48, sa * 3.48, 1.10), width=0.46, height=0.34, thick=0.026, rot=(math.pi * 0.5, 0.0, ang_q + math.pi * 0.5))
        t3.add_fresnel_strobe_beacon(a, center=(ca * 3.18, sa * 3.18, 1.56), radius=0.085, height=0.18, emitter_mat="emi_amber")
        t3.add_cooling_fin_heatsink_block(a, center=(ca * 1.18, sa * 1.18, 1.85), width=0.72, depth=0.16, height=0.68, fin_count=8, rot=(0.0, 0.0, ang_q + math.pi * 0.5))
    # Condensate return pipe manifold, brass handwheel valve, braided hose & pump switchgear on -Y basin flank
    t3.add_flanged_pipe_elbow_manifold(a, center=(-1.55, -2.55, 1.25), pipe_r=0.12, bend_r=0.26, rot=(0.0, 0.0, -math.pi * 0.25))
    t3.add_rotary_handwheel_valve(a, center=(-0.95, -3.52, 1.12), radius=0.18, rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="brass")
    t3.add_braided_hose_loom(
        a,
        p0=(-1.45, -2.65, 1.22), p1=(-1.25, -3.12, 1.10),
        p2=(-0.75, -3.45, 0.98), p3=(-0.25, -3.55, 0.92),
        radius=0.032, strands=2, n_clamps=2,
    )
    t3.add_industrial_toggle_breaker_panel(a, center=(+0.95, -3.52, 1.14), width=0.42, height=0.30, depth=0.055)
    t3.add_cable_gland_junction_box(a, center=(+1.55, -3.42, 1.02), width=0.32, height=0.24, depth=0.10)
    t3.add_keypad_access_terminal(a, center=(0.0, -3.54, 1.14), width=0.20, height=0.30, depth=0.065)
    t3.add_angled_louver_vent_grille(a, center=(0.0, +3.52, 1.10), width=1.45, height=0.46, depth=0.12, blade_count=4, rot=(0.0, 0.0, math.pi))
    t3.add_tie_down_d_ring_recess(a, center=(-4.2, -4.2, 0.74), size=0.28, depth=0.04, ring_r=0.09)
    t3.add_tie_down_d_ring_recess(a, center=(+4.2, +4.2, 0.74), size=0.28, depth=0.04, ring_r=0.09)


# ===========================================================================
# MODULE 8: `st2_street_skybridge_arcade_16m`
# 16m Covered Pedestrian Skybridge & Overhead Conduit Gallery over High Street
# ===========================================================================
def build_st2_street_skybridge_arcade_16m(b: TownBuilder) -> None:
    # 1. Twin Heavy Battered Sandstone-Concrete & Titanium Abutment Piers (X = +-8.0m, clear street width = 12.6m!)
    for sx in (-1.0, 1.0):
        px = sx * 8.0
        b.tapered_prism(_chamfer_rect(1.9, 3.1, 0.42), _chamfer_rect(1.55, 2.75, 0.36), -2.4, 9.2, mat="st2_sandstone_conc", bucket="mega", center=(px, 0.0, 0.0))
        b.paneled_facade_strip((px, -2.85, 4.5), 2.8, 8.2, thick=0.22, n_cols=1, n_rows=3, facing="-Y", mat="st2_sandstone_conc")
        b.paneled_facade_strip((px, +2.85, 4.5), 2.8, 8.2, thick=0.22, n_cols=1, n_rows=3, facing="+Y", mat="st2_sandstone_conc")
        # Angled steel abutment knee braces supporting the elevated spanning bridge deck (Z=5.55m clear headroom!)
        for sy in (-1.85, +1.85):
            b.beam((sx * 6.55, sy, 3.2), (sx * 4.2, sy, 5.75), 0.38, 0.46, "st2_slate_titanium", bucket="struct")
        # Street-level pedestrian bump guards & amber vertical beacon strip
        b.chamfer_box((sx * 6.35, 0.0, 0.65), (0.36, 4.6, 1.30), cut=0.08, mat="st2_gunmetal_forged", bucket="mech")
        b.box((sx * 6.18, -2.2, 2.6), (0.08, 0.14, 3.4), "mk_emissive_amber", bucket="raw")
        b.box((sx * 6.18, +2.2, 2.6), (0.08, 0.14, 3.4), "mk_emissive_amber", bucket="raw")

    # 2. Structural Underside Truss Belly + Covered Chamfered Bridge Gallery (Z=5.55..9.15m, X=-8.4..+8.4)
    b.chamfer_box((0.0, 0.0, 5.78), (16.4, 4.6, 0.56), cut=0.18, mat="st2_slate_titanium", bucket="struct")
    # 5 Transverse external portal rib hoops wrapping the skybridge gallery
    rib_prof = [
        (-2.55, 5.60), (+2.55, 5.60), (+2.72, 7.20),
        (+2.15, 9.05), (-2.15, 9.05), (-2.72, 7.20),
    ]
    for rx in (-5.6, -2.8, 0.0, +2.8, +5.6):
        b.extrude_poly(rib_prof, 0.44, axis="X", center=(rx, 0.0, 0.0), mat="st2_gunmetal_forged", bucket="struct")
    # Enclosed chamfered gallery roof shell + lower knee wall sill
    b.chamfer_box((0.0, 0.0, 8.70), (16.6, 4.4, 0.68), cut=0.26, mat="st2_sandstone_conc", bucket="monolith")
    b.chamfer_box((0.0, 0.0, 6.32), (15.8, 4.55, 0.70), cut=0.14, mat="st2_sandstone_conc", bucket="struct")
    # Continuous recessed panoramic gallery ribbon armored viewports (-Y and +Y — ZERO glass!) w/ crisp mullions & sun-visor hoods!
    for sy, fc in ((-1.0, "-Y"), (+1.0, "+Y")):
        b.box((0.0, sy * 2.18, 7.46), (14.4, 0.08, 1.62), "st2_armored_viewport", bucket="raw")
        b.box((0.0, sy * 2.22, 8.18), (14.2, 0.08, 0.06), "mk_emissive_amber", bucket="raw")
        # Fine vertical mullions & horizontal transom across skybridge viewport bays
        for mx in (-4.2, -1.4, +1.4, +4.2):
            b.box((mx, sy * 2.24, 7.46), (0.11, 0.18, 1.66), "st2_gunmetal_forged", bucket="mech")
        b.box((0.0, sy * 2.24, 7.82), (14.4, 0.16, 0.10), "st2_gunmetal_forged", bucket="mech")
        # Cantilevered sun-visor brow along gallery windows
        b.chamfer_box(
            (0.0, sy * 2.72, 8.36), (14.8, 0.85, 0.16), cut=0.05,
            mat="st2_slate_titanium", bucket="struct", rot=(math.radians(-sy * 12.0), 0.0, 0.0),
        )
        # Accent ochre civic stripe + backlit overhead transit signage centered over High Street!
        b.box((0.0, sy * 2.34, 6.12), (13.4, 0.10, 0.18), "st2_accent_ochre", bucket="mech")
        b.chamfer_box((0.0, sy * 2.48, 5.95), (5.4, 0.28, 1.12), cut=0.08, mat="st2_gunmetal_forged", bucket="mech")
        b.atlas_quad((0.0, sy * 2.64, 5.95), 4.8, 0.90, atlas="signage", region="sector_07_transit", facing=fc)

    # 3. Overhead Bundled Utility Pipe Conduits along Bridge Roof Spine (Z=9.05..9.9m)
    for py, pr, pm in ((-1.1, 0.22, "st2_steel_painted"), (-0.55, 0.16, "st2_accent_ochre"), (+0.65, 0.24, "st2_slate_titanium"), (+1.25, 0.14, "st2_accent_teal")):
        b.cylinder((0.0, py, 9.38), pr, 17.6, pm, segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        for rx in (-5.6, -2.8, 0.0, +2.8, +5.6):
            b.ring((rx, py, 9.38), pr + 0.07, pr - 0.02, 0.16, "st2_gunmetal_forged", segs=14, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))

    # 4. Hanging Market Floodlights, Underside Soffit Lamps & Catenary Street Cables!
    for lx in (-4.0, 0.0, +4.0):
        b.include_part(mk.build_mk_pendant_cage_lamp, loc=(lx, 0.0, 5.48), scale=1.05)
    for sx in (-1.0, 1.0):
        b.include_part(mk.build_mk_floodlight_bank, loc=(sx * 6.1, -2.6, 9.1), rot_deg=(0.0, 0.0, sx * 22.0), scale=0.82)
        b.include_part(mkf.build_mkf_neon_blade_sign_unit, loc=(sx * 6.32, -2.4, 3.3), rot_deg=(0.0, 0.0, -90.0 if sx > 0 else 90.0), scale=0.92)
    # Two sagging overhead utility cables under the skybridge flanking edges
    for cy in (-2.05, +2.05):
        b.bezier_hose((-6.4, cy, 5.42), (-2.2, cy, 4.92), (+2.2, cy, 4.92), (+6.4, cy, 5.42), radius=0.032, mat="mk_upholstery", clamp_mat="st2_gunmetal_forged")

    # Wave 5A Tier-3 Eye-Level Abutment Pier Armor, Utility Panels, Knee Gussets & Conduit Valves
    a = t3.Tier3Adapter(b, palette=ST2_TIER3_PALETTE)
    for sx in (-1.0, 1.0):
        px = sx * 8.0
        # Eye-level pier impact armor, access controls & louvers facing street approaches (keeps roadway clear!)
        t3.add_ballistic_reactive_armor_tile(a, center=(px, -2.96, 1.15), width=1.15, height=0.68, thick=0.075)
        t3.add_recessed_hex_bolt_plate(a, center=(px, +2.96, 1.15), width=0.56, height=0.38, thick=0.026, rot=(math.pi * 0.5, 0.0, math.pi))
        t3.add_angled_louver_vent_grille(a, center=(px, -2.95, 3.65), width=1.85, height=0.95, depth=0.14, blade_count=5)
        t3.add_angled_louver_vent_grille(a, center=(px, +2.95, 3.65), width=1.85, height=0.95, depth=0.14, blade_count=5, rot=(0.0, 0.0, math.pi))
        if sx < 0:
            t3.add_keypad_access_terminal(a, center=(px + 1.56, -1.2, 1.48), width=0.20, height=0.30, depth=0.065, rot=(0.0, 0.0, math.pi * 0.5))
            t3.add_cable_gland_junction_box(a, center=(px + 1.56, +1.2, 1.38), width=0.34, height=0.26, depth=0.11, rot=(0.0, 0.0, math.pi * 0.5))
        else:
            t3.add_industrial_toggle_breaker_panel(a, center=(px - 1.56, 0.0, 1.52), width=0.42, height=0.30, depth=0.06, rot=(0.0, 0.0, -math.pi * 0.5))
        t3.add_gusset_bracket_rib(a, center=(sx * 6.42, 0.0, 5.25), length=0.62, height=0.52, thick=0.06, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0))
        t3.add_rivet_seam_strip(a, p0=(px, -2.96, 1.65), p1=(px, -2.84, 8.2), width=0.09, pitch=0.38, up=(0.0, -1.0, 0.0))
        t3.add_fresnel_strobe_beacon(a, center=(sx * 6.35, -2.25, 5.88), radius=0.095, height=0.22, emitter_mat="emi_amber")
    t3.add_flanged_pipe_elbow_manifold(a, center=(-7.8, -1.1, 9.38), pipe_r=0.18, bend_r=0.36)
    t3.add_rotary_handwheel_valve(a, center=(+7.8, -1.1, 9.75), radius=0.22)
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -2.18, 9.05), length=15.6, width=0.34, height=0.095, joints=4)


# ===========================================================================
# MODULE 9: `st2_perimeter_gatehouse_24m`
# 24m-span battered titanium-and-concrete Frontier Town Entry Gatehouse
# ===========================================================================
def build_st2_perimeter_gatehouse_24m(b: TownBuilder) -> None:
    # 1. Twin Massive Battered Sandstone-Concrete & Titanium Pylon Bastions (X = +-8.6m)
    # Clear central roadway archway = 9.6m wide x 6.4m tall!
    for sx in (-1.0, 1.0):
        px = sx * 8.6
        b.tapered_prism(_chamfer_rect(3.8, 5.2, 0.95), _chamfer_rect(2.8, 4.1, 0.72), -2.8, 10.6, mat="st2_sandstone_conc", bucket="mega", center=(px, 0.0, 0.0))
        b.tapered_prism(_chamfer_rect(3.0, 4.3, 0.72), _chamfer_rect(2.85, 4.15, 0.72), 10.2, 11.0, mat="st2_slate_titanium", bucket="struct", center=(px, 0.0, 0.0))
        # Crisp paneled expansion seams on outer & front faces of each bastion
        b.paneled_facade_strip((px, -4.45, 5.0), 5.6, 8.8, thick=0.26, n_cols=2, n_rows=3, facing="-Y", mat="st2_sandstone_conc")
        b.paneled_facade_strip((px, +4.45, 5.0), 5.6, 8.8, thick=0.26, n_cols=2, n_rows=3, facing="+Y", mat="st2_sandstone_conc")
        # Heavy battered armored titanium corner spines
        for sy in (-1.0, 1.0):
            b.beam((px + sx * 3.4, sy * 4.6, -2.0), (px + sx * 2.5, sy * 3.7, 10.6), 0.62, 0.62, "st2_slate_titanium", bucket="struct")
            b.beam((px - sx * 3.4, sy * 4.6, -2.0), (px - sx * 2.6, sy * 3.8, 6.8), 0.54, 0.54, "st2_gunmetal_forged", bucket="struct")

        # Retracted twin armored chamfered blast-door leaves tucked into the archway jambs
        b.chamfer_box((sx * 4.45, 0.0, 3.2), (1.35, 0.62, 6.2), cut=0.16, mat="st2_slate_titanium", bucket="struct")
        b.box((sx * 3.78, 0.0, 3.2), (0.14, 0.72, 6.0), "mk_hazard_yellow", bucket="mech")
        # Illuminated security lane bollards & side pedestrian checkpoint signage
        for by in (-3.6, 0.0, +3.6):
            b.include_part(mk.build_mk_deck_strobe_bollard, loc=(sx * 4.95, by, 0.0), scale=0.95)
        b.atlas_quad((px, -4.64, 2.2), 2.8, 0.85, atlas="signage", region="airlock_pressurized" if sx < 0 else "restricted_access", facing="-Y")
        # Track M1: Dress blank battered outer +/-X pylon flanks with buttresses, louvers, conduit risers, hatch & ladder!
        gdl.dress_blank_wall_quad(
            b,
            (px + sx * 3.6, -3.8, 0.2), (px + sx * 3.6, +3.8, 0.2),
            (px + sx * 2.8, +3.2, 10.1), (px + sx * 2.8, -3.2, 10.1),
            outward_hint=(sx, 0.0, 0.0),
            pal=gdl.STARPORT_V2_PAL,
            add_buttresses=True, add_louvers=True, add_pipes=True,
            add_catwalk=False, add_ladder=(sx > 0), add_hatch=True, add_floods=True,
            bay_width_target=6.8,
        )

    # Threshold titanium deck strip across roadway
    b.box((0.0, 0.0, 0.025), (10.4, 7.6, 0.05), "st2_gunmetal_forged", bucket="struct")
    for gy in (-3.4, +3.4):
        b.box((0.0, gy, 0.055), (9.8, 0.18, 0.03), "mk_emissive_amber", bucket="raw")

    # 2. Overhead Armored Bridge Span (Z=6.4..10.8m) + Cantilevered Guard Overlook Blister!
    b.chamfer_box((0.0, 0.0, 8.4), (16.2, 6.4, 4.0), cut=0.55, mat="st2_sandstone_conc", bucket="monolith")
    b.chamfer_box((0.0, 0.0, 10.6), (17.2, 7.2, 0.56), cut=0.26, mat="st2_slate_titanium", bucket="struct")
    # Archway chamfered underside knee gussets
    for sx in (-1.0, 1.0):
        for sy in (-2.4, +2.4):
            b.beam((sx * 5.2, sy, 4.8), (sx * 3.0, sy, 6.5), 0.56, 0.68, "st2_gunmetal_forged", bucket="struct")

    # Cantilevered armored Guard Overlook Blister projecting toward incoming traffic (-Y — ZERO glass!)
    b.chamfer_box((0.0, -3.9, 8.75), (7.6, 2.6, 2.65), cut=0.35, mat="st2_slate_titanium", bucket="struct")
    b.box((0.0, -5.12, 8.85), (6.2, 0.10, 1.25), "st2_armored_viewport", bucket="raw")
    b.box((0.0, -5.15, 9.38), (6.0, 0.08, 0.08), "mk_emissive_amber", bucket="raw")
    for mx in (-2.0, 0.0, +2.0):
        b.box((mx, -5.18, 8.85), (0.14, 0.24, 1.32), "st2_gunmetal_forged", bucket="mech")
    # Overhanging sloped anti-glare hood over guard blister
    b.chamfer_box((0.0, -4.4, 10.18), (8.2, 3.2, 0.34), cut=0.14, mat="st2_gunmetal_forged", bucket="struct", rot=(math.radians(-10.0), 0.0, 0.0))

    # Crisp Huge Backlit `SECTOR 07 TRANSIT` Arrival Signage across the Arch Lintel (both -Y and +Y!)
    for sy, fc in ((-1.0, "-Y"), (+1.0, "+Y")):
        b.chamfer_box((0.0, sy * 3.35, 6.95), (9.4, 0.42, 1.62), cut=0.12, mat="st2_gunmetal_forged", bucket="struct")
        b.atlas_quad((0.0, sy * 3.58, 6.95), 8.4, 1.32, atlas="signage", region="sector_07_transit", facing=fc)
        b.box((0.0, sy * 3.56, 6.18), (8.8, 0.10, 0.08), "mk_emissive_amber", bucket="raw")

    # 3. Rooftop Security Floodlights, Comms Mast & Solar Auxiliary Units
    b.include_part(mk.build_mk_floodlight_bank, loc=(-8.6, -2.6, 11.0), rot_deg=(0.0, 0.0, -16.0), scale=1.02)
    b.include_part(mk.build_mk_floodlight_bank, loc=(+8.6, -2.6, 11.0), rot_deg=(0.0, 0.0, +16.0), scale=1.02)
    b.include_part(mk.build_mk_sensor_mast_tall, loc=(+8.6, +1.8, 11.0), scale=1.05)
    b.include_part(mk.build_mk_comms_dish_assembly, loc=(-8.6, +1.8, 11.0), rot_deg=(0.0, 0.0, 28.0), scale=0.92)
    b.include_part(mkf.build_mkf_solar_wing_panel_4m, loc=(0.0, +1.2, 10.9), rot_deg=(0.0, 0.0, 0.0), scale=1.0)

    # Wave 5A Tier-3 Blast-Door Archway Tracks, Checkpoint Controls, ERA Armor & Guard Blister Hardware
    # Keeps central 9.6m x 6.4m roadway archway 100% OPEN & UNOBSTRUCTED!
    a = t3.Tier3Adapter(b, palette=ST2_TIER3_PALETTE)
    t3.add_sliding_door_track_and_seal(a, center=(0.0, 0.0, 6.32), length=10.2, track_w=0.28, track_h=0.14, is_overhead=True)
    t3.add_grated_trench_frame(a, center=(0.0, -3.45, 0.04), length=8.8, width=0.46, depth=0.04, bar_pitch=0.085)
    t3.add_grated_trench_frame(a, center=(0.0, +3.45, 0.04), length=8.8, width=0.46, depth=0.04, bar_pitch=0.085)
    for sx in (-1.0, 1.0):
        px = sx * 8.6
        # Blast-door leaf hinges, compression lock & vertical rivet seam
        for hz in (1.2, 3.2, 5.2):
            t3.add_hinge_knuckle_pin(a, center=(sx * 5.05, -0.34, hz), length=0.38, leaf_w=0.11)
        t3.add_compression_latch_handle(a, center=(sx * 4.25, -0.34, 1.45), width=0.18, height=0.26, depth=0.048)
        t3.add_rivet_seam_strip(a, p0=(sx * 4.45, -0.34, 0.4), p1=(sx * 4.45, -0.34, 5.9), width=0.09, pitch=0.34, up=(0.0, -1.0, 0.0))
        # Eye-level checkpoint security terminal, tactical MFD, breaker & junction box on front bastions
        t3.add_keypad_access_terminal(a, center=(px - sx * 1.65, -4.62, 1.48), width=0.22, height=0.34, depth=0.07)
        t3.add_recessed_mfd_bezel_screen(a, center=(px, -4.62, 3.65), width=0.95, height=0.60, tile="military_radar")
        t3.add_industrial_toggle_breaker_panel(a, center=(px + sx * 1.65, -4.62, 1.52), width=0.44, height=0.32, depth=0.06)
        t3.add_cable_gland_junction_box(a, center=(px + sx * 1.65, -4.62, 0.92), width=0.36, height=0.26, depth=0.12)
        # Ballistic ERA armor tiles, anchor plates, gussets & warning beacons
        t3.add_ballistic_reactive_armor_tile(a, center=(px, -4.55, 5.45), width=1.25, height=0.72, thick=0.085)
        t3.add_recessed_hex_bolt_plate(a, center=(px, +4.58, 1.65), width=0.62, height=0.42, thick=0.03, rot=(math.pi * 0.5, 0.0, math.pi))
        t3.add_gusset_bracket_rib(a, center=(sx * 5.2, -2.4, 5.75), length=0.68, height=0.58, thick=0.065, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0))
        t3.add_fresnel_strobe_beacon(a, center=(sx * 3.65, -4.85, 10.38), radius=0.11, height=0.24, emitter_mat="emi_amber")
        t3.add_fresnel_strobe_beacon(a, center=(px, -4.25, 11.02), radius=0.12, height=0.26, emitter_mat="emi_red")
        t3.add_angled_louver_vent_grille(a, center=(px, -4.45, 7.65), width=2.4, height=1.2, depth=0.15, blade_count=5)
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -3.55, 10.90), length=15.4, width=0.36, height=0.10, joints=4)


# ===========================================================================
# MODULE 10: `st2_customs_trade_hall_interior_32m`
# Soaring 32m x 18m x 11m Navigable Starport Customs, Bounty & Trade Exchange
# (Panoramic +Y window bay looking right out onto docked Wyvern V4.5s & ATC Tower!)
# ===========================================================================
def build_st2_customs_trade_hall_interior_32m(b: TownBuilder) -> None:
    # 1. Walkable Concourse Floor (Z = 0.0) + Deep Foundation Skirt (-2.8..0.0)
    b.chamfer_box((0.0, 0.0, -1.4), (33.0, 19.0, 2.8), cut=0.8, mat="st2_sandstone_conc", bucket="mega")
    # Crisp inlaid flagstone-and-titanium concourse floor tiles with recessed walkway strips
    b.box((0.0, 0.0, -0.04), (31.6, 17.6, 0.08), "st2_paver_stone", bucket="struct")
    for gx in (-11.0, -5.5, 0.0, +5.5, +11.0):
        b.box((gx, 0.0, 0.008), (0.24, 17.2, 0.016), "st2_slate_titanium", bucket="raw")
    for gy in (-5.0, +2.0, +6.6):
        b.box((0.0, gy, 0.008), (31.0, 0.24, 0.016), "st2_slate_titanium", bucket="raw")
    # Recessed amber floor guidance strip running down the main traveler promenade
    b.box((0.0, 3.6, 0.012), (28.0, 0.14, 0.018), "mk_emissive_amber", bucket="raw")

    # 2. Enclosed Rear (-Y) & Side (-X, +X) Architectural Walls (Z=0.0..10.6m) w/ Sculpted Civic Exterior!
    # Rear -Y wall (Y=-9.0, opaque enclosure w/ sculpted civic plaza facade outside + paneled plaster inside)
    b.box((0.0, -9.1, 5.4), (32.4, 0.65, 10.8), "st2_sandstone_conc", bucket="monolith")
    b.paneled_facade_strip((0.0, -8.72, 5.2), 30.8, 9.6, thick=0.22, n_cols=8, n_rows=3, facing="+Y", mat="st2_plaster_warm")
    b.paneled_facade_strip((0.0, -9.46, 5.2), 30.8, 9.6, thick=0.22, n_cols=8, n_rows=3, facing="-Y", mat="st2_sandstone_conc")
    # Sculpted exterior plaza-facing (-Y) civic facade: buttress ribs, cantilevered entry hood, recessed windows & roof cornice!
    for rx in (-15.0, -10.0, -5.0, 0.0, +5.0, +10.0, +15.0):
        b.beam((rx, -9.85, 0.0), (rx, -9.55, 10.8), 0.62, 0.72, "st2_slate_titanium", bucket="struct")
    b.chamfer_box((0.0, -10.35, 4.6), (11.6, 2.2, 0.52), cut=0.16, mat="st2_slate_titanium", bucket="struct")
    b.atlas_quad((0.0, -11.48, 4.62), 4.6, 0.96, atlas="signage", region="sector_07_transit", facing="-Y")
    b.box((0.0, -11.46, 4.30), (10.4, 0.08, 0.08), "mk_emissive_amber", bucket="raw")
    for wx in (-12.5, -7.5, +7.5, +12.5):
        b.window_bay((wx, -9.52, 7.4), 3.6, 2.2, depth=0.45, facing="-Y", n_mullions=2, visor_overhang=0.68)
    b.chamfer_box((0.0, -10.05, 10.85), (33.4, 2.0, 0.45), cut=0.18, mat="st2_slate_titanium", bucket="struct")

    # Side walls (-X = -16.0 and +X = +16.0) with upper clerestory louvers & paneled masonry
    for sx, fc_in, fc_out in ((-1.0, "+X", "-X"), (+1.0, "-X", "+X")):
        b.box((sx * 16.1, 0.0, 5.4), (0.65, 18.6, 10.8), "st2_sandstone_conc", bucket="monolith")
        b.paneled_facade_strip((sx * 15.72, 0.0, 5.2), 17.2, 9.6, thick=0.22, n_cols=5, n_rows=3, facing=fc_in, mat="st2_plaster_warm")
        b.paneled_facade_strip((sx * 16.46, 0.0, 5.2), 17.2, 9.6, thick=0.22, n_cols=5, n_rows=3, facing=fc_out, mat="st2_sandstone_conc")
        # Civic teal & ochre interior dado trim bands
        b.box((sx * 15.55, 0.0, 1.35), (0.14, 17.2, 0.28), "st2_accent_teal", bucket="mech")
        b.box((sx * 15.55, 0.0, 4.15), (0.16, 17.2, 0.22), "st2_accent_ochre", bucket="mech")
        # Track M1: Sculpted exterior +/-X civic flanks (eliminates blank flat side walls seen in kho_09 & st2_1!)
        # Strictly exterior (|X| >= 16.55) so navigable Trade Hall interior is 100% untouched!
        b.chamfer_box((sx * 16.95, 0.0, 10.85), (1.35, 19.6, 0.45), cut=0.14, mat="st2_slate_titanium", bucket="struct")
        b.chamfer_box((sx * 16.65, 0.0, 4.45), (0.42, 18.2, 0.36), cut=0.06, mat="st2_accent_teal", bucket="mech")
        b.push_xform(gdl.wall_frame_from_axis((sx * 16.56, 0.0, 5.4), facing=fc_out, slope_deg=0.0))
        # 5 heavy battered titanium buttress pilasters dividing the 18.6m side wall into 4 sculpted bays
        for by_p in (-8.4, -4.2, 0.0, +4.2, +8.4):
            b.chamfer_box((by_p, -0.34, 0.0), (0.68, 0.85, 10.6), cut=0.11, mat="st2_slate_titanium", bucket="struct")
            b.chamfer_box((by_p, -0.52, -4.4), (0.88, 1.15, 1.85), cut=0.14, mat="st2_gunmetal_forged", bucket="heavy")
        # 4 upper recessed clerestory louver/exhaust bays w/ overhanging visor brows
        for by_l in (-6.3, -2.1, +2.1, +6.3):
            gdl.add_recessed_louver_bay(b, 2.9, 2.3, center=(by_l, -0.26, 2.15), depth=0.52, slats=5, pal=gdl.STARPORT_V2_PAL)
            b.chamfer_box((by_l, -0.58, 3.55), (3.4, 0.92, 0.18), cut=0.05, mat="st2_slate_titanium", bucket="struct",
                          rot=(math.radians(-12.0), 0.0, 0.0))
        # Exterior armored service hatch, vertical pressurized utility pipe chase & wall floods
        gdl.add_armored_service_hatch(b, center=(-2.1, -0.22, -3.65), width=2.4, height=3.1, pal=gdl.STARPORT_V2_PAL)
        gdl.add_pipe_manifold_run(b, length=9.4, vertical=True, center=(+2.4, -0.38, -0.2),
                                  n_pipes=3, pipe_r=0.14, spacing=0.40, add_valves=True, pal=gdl.STARPORT_V2_PAL)
        for by_f in (-6.3, +6.3):
            gdl.add_wall_floodlight_pod(b, center=(by_f, -0.28, 4.15), scale=0.88, pal=gdl.STARPORT_V2_PAL)
        b.pop_xform()
        # Rooftop environmental condenser cluster mounted cleanly on solid -Y roof strip (avoids skylights!)
        gdl.add_rooftop_mechanical_cluster(
            b, center=(sx * 9.6, -7.2, 11.12), width=6.2, depth=2.8, height=1.65, pal=gdl.STARPORT_V2_PAL,
        )

    # 3. Seven Sweeping Chamfered Sandstone-Concrete & Brushed-Titanium Vault Ribs + Clerestory Skylights!
    rib_xs = [-15.0, -10.0, -5.0, 0.0, +5.0, +10.0, +15.0]
    for rx in rib_xs:
        b.beam((rx, -8.55, 0.0), (rx, -8.35, 8.2), 0.78, 0.95, "st2_sandstone_conc", bucket="struct")
        b.beam((rx, -8.35, 8.2), (rx, -5.2, 10.45), 0.72, 0.85, "st2_slate_titanium", bucket="struct")
        b.beam((rx, +8.55, 0.0), (rx, +8.10, 8.4), 0.68, 0.82, "st2_slate_titanium", bucket="struct")
        b.beam((rx, +8.10, 8.4), (rx, +5.2, 10.45), 0.72, 0.85, "st2_slate_titanium", bucket="struct")
        b.beam((rx, -5.3, 10.45), (rx, +5.3, 10.45), 0.74, 0.78, "st2_slate_titanium", bucket="struct")
        b.box((rx, -8.04, 2.2), (0.10, 0.08, 3.2), "mk_emissive_amber", bucket="raw")

    # Roof Deck with 3 REAL Open Louvered Clerestory Skylight Slots (pouring golden diagonal sunbeams — ZERO glass!)
    for ry, rdepth in ((-7.2, 3.8), (-1.4, 2.8), (+3.6, 2.6), (+7.8, 2.8)):
        b.box((0.0, ry, 10.85), (32.6, rdepth, 0.55), "st2_sandstone_conc", bucket="monolith")
    for sky_y, sky_w in ((-4.0, 2.4), (+1.1, 2.2), (+5.7, 1.7)):
        # Open-louvered sunbeam clerestory (replaces translucent st2_clear_glass sheet!)
        for bx in range(-14, 15, 2):
            b.box((float(bx), sky_y, 10.68), (0.14, sky_w - 0.15, 0.44), "st2_slate_titanium", bucket="mech", rot=(0.0, math.radians(18.0), 0.0))

    # 4. Wide Open-Mullion Armored Starport Viewing Arcade Wall (+Y = +8.8m, 29m wide x 7.8m tall — ZERO glass!)
    b.chamfer_box((0.0, 8.75, 0.46), (31.8, 0.72, 0.92), cut=0.08, mat="st2_sandstone_conc", bucket="struct")
    b.box((0.0, 8.55, 0.96), (31.6, 0.84, 0.10), "st2_slate_titanium", bucket="mech")
    b.box((0.0, 8.72, 0.98), (30.8, 0.32, 0.04), "mk_grate", bucket="fine")
    b.chamfer_box((0.0, 8.65, 9.45), (32.2, 0.88, 2.3), cut=0.14, mat="st2_sandstone_conc", bucket="monolith")
    b.chamfer_box((0.0, 9.85, 8.55), (32.8, 2.2, 0.34), cut=0.12, mat="st2_slate_titanium", bucket="struct", rot=(math.radians(10.0), 0.0, 0.0))
    for mx in (-12.5, -7.5, -2.5, +2.5, +7.5, +12.5):
        b.box((mx, 8.66, 4.65), (0.12, 0.24, 7.45), "st2_gunmetal_forged", bucket="mech")
    b.box((0.0, 8.66, 4.85), (30.6, 0.22, 0.14), "st2_gunmetal_forged", bucket="mech")

    # 5. Grand Two-Level Trading Mezzanine (-Y side: Y=-8.6..-4.4, Z=4.2m) + Far-West Staircase!
    b.chamfer_box((0.0, -6.5, 4.02), (31.2, 4.4, 0.44), cut=0.12, mat="st2_sandstone_conc", bucket="struct")
    b.box((0.0, -6.5, 4.26), (31.0, 4.2, 0.06), "st2_paver_stone", bucket="raw")
    b.box((0.0, -4.26, 4.04), (31.2, 0.18, 0.42), "st2_slate_titanium", bucket="mech")
    b.box((0.0, -4.16, 3.92), (30.4, 0.06, 0.08), "mk_emissive_amber", bucket="raw")
    # Clean perimeter support columns tucked under mezzanine front beam
    for cx in (-10.0, -2.0, +6.0, +14.0):
        b.chamfer_box((cx, -4.55, 2.0), (0.56, 0.56, 4.0), cut=0.10, mat="st2_slate_titanium", bucket="struct")
    # Armored mezzanine gallery balustrade (skipping stair landing at X=-13.8..-10.8; auto-remaps glass -> opaque viewport!)
    for gx in (-8.5, -4.5, -0.5, +3.5, +7.5, +11.5):
        b.include_part(mkf.build_mkf_glass_balustrade_4m, loc=(gx, -4.35, 4.28), rot_deg=(0.0, 0.0, 180.0), scale=0.98)
    # Grand architectural flight of stairs at far West end (-X) keeping the soaring central/east concourse wide open!
    b.include_part(mk.build_mk_stair_flight_4m, loc=(-12.6, -2.1, 0.0), rot_deg=(0.0, 0.0, 180.0), scale=(1.12, 1.12, 1.18))
    # Mezzanine upper port-authority office doors & signage along rear wall (Z=4.28m)
    b.include_part(mk.build_mk_int_bulkhead_frame, loc=(-6.5, -8.55, 4.28), rot_deg=(0.0, 0.0, 180.0), scale=0.92)
    b.include_part(mk.build_mk_int_bulkhead_frame, loc=(+4.5, -8.55, 4.28), rot_deg=(0.0, 0.0, 180.0), scale=0.92)
    b.atlas_quad((-1.0, -8.52, 6.95), 4.8, 1.18, atlas="signage", region="sector_07_transit", facing="+Y")

    # 6. Overhead Suspended Telemetry Gantry & Double-Sided Crisp `PRT-03` / `LOG-09` / `NAV-01` Boards!
    b.beam((-14.6, 1.4, 6.25), (+14.6, 1.4, 6.25), 0.34, 0.40, "st2_gunmetal_forged", bucket="struct")
    for hx in (-10.0, -5.0, 0.0, +5.0, +10.0):
        b.tube((hx, 1.4, 6.45), (hx, 1.4, 10.45), 0.065, "st2_slate_titanium", segs=10, bucket="smooth")
    # 3 Large Double-Sided Backlit Departure & Trade Exchange Telemetry Boards (Z=5.0..7.0m, clearly readable from concourse!)
    for bx, region in ((-6.8, "cargo_manifest"), (0.0, "flight_departures"), (+6.8, "nav_starchart")):
        b.chamfer_box((bx, 1.4, 5.95), (5.2, 0.34, 2.25), cut=0.10, mat="st2_gunmetal_forged", bucket="mech")
        b.atlas_quad((bx, 1.21, 5.95), 4.75, 1.88, atlas="ui", region=region, facing="-Y")
        b.atlas_quad((bx, 1.59, 5.95), 4.75, 1.88, atlas="ui", region=region, facing="+Y")
        b.box((bx, 1.4, 4.80), (4.8, 0.38, 0.08), "mk_emissive_amber", bucket="raw")
    # Suspended warm industrial pendant cage lamps flanking the concourse
    for lx in (-10.5, -3.5, +3.5, +10.5):
        b.include_part(mk.build_mk_pendant_cage_lamp, loc=(lx, 4.8, 8.1), scale=1.12)
        b.include_part(mk.build_mk_pendant_cage_lamp, loc=(lx, -1.8, 8.1), scale=1.05)

    # 7. Ground-Level Customs Check-In Counter, Exposed Trade Terminals, Matte Canvas Benches & Foliage!
    # Low sculpted concrete-and-titanium reception counter (X=-4.8..+4.2, Y=-0.4) w/ crisp angled desktop UI screens on top!
    b.chamfer_box((-0.3, -0.4, 0.50), (9.2, 1.35, 1.00), cut=0.35, mat="st2_sandstone_conc", bucket="struct")
    b.chamfer_box((-0.3, -0.4, 1.04), (9.5, 1.55, 0.12), cut=0.35, mat="st2_slate_titanium", bucket="mech")
    b.box((-0.3, +0.30, 0.28), (8.2, 0.06, 0.08), "mk_emissive_amber", bucket="raw")
    b.atlas_quad((-0.3, +0.31, 0.68), 3.6, 0.54, atlas="signage", region="airlock_pressurized", facing="+Y")
    # 3 Angled Crisp Desktop Customs/Trade Monitor Terminals seated cleanly ON TOP of counter (Z=1.10..1.72m)!
    for dx, tile in ((-3.0, "flight_departures"), (-0.3, "cargo_manifest"), (+2.4, "nav_starchart")):
        b.cylinder((dx, -0.42, 1.24), 0.06, 0.30, "st2_gunmetal_forged", segs=12, bucket="smooth")
        b.push_xform(Matrix.Translation(Vector((dx, -0.40, 1.48))) @ Matrix.Rotation(math.radians(-12.0), 4, "X"))
        b.chamfer_box((0.0, 0.0, 0.0), (1.42, 0.14, 0.82), cut=0.04, mat="st2_gunmetal_forged", bucket="mech")
        b.atlas_quad((0.0, +0.076, 0.0), 1.26, 0.68, atlas="ui", region=tile, facing="+Y")
        b.atlas_quad((0.0, -0.076, 0.0), 1.26, 0.68, atlas="ui", region=tile, facing="-Y")
        b.pop_xform()
        # Ergonomic officer chairs tucked cleanly behind the counter
        b.include_part(mk.build_mk_int_ergo_chair, loc=(dx, -1.95, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.96)

    # Free-standing `micro_kit_variants` Trade & Logistics Kiosk Desks flanking the concourse (ZERO clipping!)
    b.include_part(mkv.build_console_industrial_heavy, loc=(-8.4, +1.8, 0.0), rot_deg=(0.0, 0.0, -32.0), scale=0.94)
    b.include_part(mkv.build_console_core_luxury, loc=(+7.8, -0.8, 0.0), rot_deg=(0.0, 0.0, +28.0), scale=0.94)

    # Custom Matte `canvas_tarp` Upholstered Waiting Benches overlooking the panoramic starport apron!
    for bx in (-8.2, -0.8, +6.6):
        b.chamfer_box((bx, 6.2, 0.24), (3.6, 1.35, 0.44), cut=0.12, mat="st2_sandstone_conc", bucket="struct")
        b.chamfer_box((bx, 6.2, 0.52), (3.4, 1.24, 0.16), cut=0.06, mat="st2_bench_fabric", bucket="mech")
        b.chamfer_box((bx, 6.2, 0.78), (3.2, 0.26, 0.44), cut=0.06, mat="st2_bench_fabric", bucket="mech")
        b.box((bx, 6.2, 0.06), (3.2, 1.40, 0.06), "mk_emissive_amber", bucket="raw")

    # Sculpted Bonsai Planter Trees, Transit Holo-Totem, Bounty Terminal & Strapped Customs Cargo
    b.include_part(mkf.build_mkf_sculpted_planter_tree, loc=(-12.6, 5.6, 0.0), rot_deg=(0.0, 0.0, 28.0), scale=1.08)
    b.include_part(mkf.build_mkf_sculpted_planter_tree, loc=(+11.8, 5.6, 0.0), rot_deg=(0.0, 0.0, -45.0), scale=1.04)
    b.include_part(mkf.build_mkf_transit_totem_holo, loc=(-10.8, -0.4, 0.0), rot_deg=(0.0, 0.0, -32.0), scale=0.98)
    b.include_part(mkf.build_mkf_holo_bounty_jukebox, loc=(+12.6, -1.8, 0.0), rot_deg=(0.0, 0.0, -115.0), scale=1.02)
    b.include_part(mkf.build_mkf_strapped_cargo_cluster, loc=(-13.2, -6.2, 0.0), rot_deg=(0.0, 0.0, 14.0), scale=1.02)
    b.include_part(mkf.build_mkf_padded_booth_table_4m, loc=(-6.4, -6.4, 0.0), rot_deg=(0.0, 0.0, 180.0), scale=0.96)
    b.include_part(mkf.build_mkf_cantina_bar_module_4m, loc=(+11.0, -6.6, 4.28), rot_deg=(0.0, 0.0, 180.0), scale=0.96)

    # Wave 6B Tier-3 Working Frontier Customs & Trade Hall: Zero-Glass Arcade Louvers, Mezzanine Doors, Counter & Conduit Runs
    # 100% preserves concourse walkability, West stairs (-12.6,-2.1), mezzanine doors (-6.5/+4.5,-8.55,4.28) & open view!
    a = t3.Tier3Adapter(b, palette=ST2_TIER3_PALETTE)
    # Upper viewing-wall sun-baffle louvers across all 6 panoramic arcade bays (Z=8.05m)
    for lx_v in (-14.2, -10.0, -5.0, 0.0, +5.0, +10.0, +14.2):
        t3.add_angled_louver_vent_grille(a, center=(lx_v, 8.68, 8.05), width=3.4 if abs(lx_v) < 12.0 else 2.4, height=0.62, depth=0.16, blade_count=4, angle_deg=26.0, rot=(0.0, 0.0, math.pi))
    # Mezzanine port-authority office door tracks, keypads, breaker panels & clearance beacons (doors stay clear!)
    for dx_m in (-6.5, +4.5):
        t3.add_sliding_door_track_and_seal(a, center=(dx_m, -8.45, 7.18), length=3.1, track_w=0.18, track_h=0.10, is_overhead=True)
        t3.add_keypad_access_terminal(a, center=(dx_m + 1.85, -8.56, 5.65), width=0.20, height=0.32, depth=0.065, rot=(0.0, 0.0, math.pi))
        t3.add_fresnel_strobe_beacon(a, center=(dx_m, -8.35, 7.45), radius=0.09, height=0.20, emitter_mat="emi_amber")
    # Ground-level customs reception counter drawers, cantilever braces & rear utility breakers
    for ox_c in (-3.2, -0.3, +2.6):
        t3.add_recessed_drawer_pull_front(a, center=(ox_c, -1.08, 0.68), width=0.82, height=0.24, thick=0.03, rot=(0.0, 0.0, math.pi))
    t3.add_industrial_toggle_breaker_panel(a, center=(-4.2, -1.08, 0.62), width=0.44, height=0.30, depth=0.055, rot=(0.0, 0.0, math.pi))
    t3.add_cable_gland_junction_box(a, center=(+3.6, -1.08, 0.45), width=0.36, height=0.26, depth=0.11, rot=(0.0, 0.0, math.pi))
    # Tufted canvas bolster cushions on all 3 matte concourse waiting benches
    for bx in (-8.2, -0.8, +6.6):
        for ox_b in (-1.05, 0.0, +1.05):
            t3.add_tufted_bolster_cushion(a, center=(bx + ox_b, 6.2, 0.62), width=0.92, depth=0.88, thick=0.09)
    # Flush grated floor utility trenches along traveler concourse (Z=0.015)
    for gx_f in (-5.5, +5.5):
        t3.add_grated_trench_frame(a, center=(gx_f, 3.6, 0.015), length=4.6, width=0.52, depth=0.04, bar_pitch=0.08)
    # Working-class frontier utility infrastructure: corrugated wall patch fascia, exposed HVAC/conduit runs & MFDs
    for sx in (-1.0, 1.0):
        t3.add_corrugated_ribbed_sheet_panel(a, center=(sx * 15.56, +4.2, 2.65), width=3.2, height=2.2, depth=0.07, ribs=8, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5), sheet_mat="st2_corrugated_trim")
        t3.add_recessed_mfd_bezel_screen(a, center=(sx * 15.54, +0.4, 2.05), width=1.15, height=0.72, tile="cargo_manifest" if sx < 0 else "flight_departures", rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5))
        t3.add_cooling_fin_heatsink_block(a, center=(sx * 15.52, -5.4, 6.4), width=1.85, depth=0.22, height=0.88, fin_count=12, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5))
        t3.add_recessed_hex_bolt_plate(a, center=(sx * 10.0, -8.38, 2.2), width=0.58, height=0.42, thick=0.028, rot=(math.pi * 0.5, 0.0, math.pi))
        t3.add_gusset_bracket_rib(a, center=(sx * 14.0, -4.55, 3.65), length=0.58, height=0.48, thick=0.06, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_flanged_pipe_elbow_manifold(a, center=(+15.35, -3.2, 3.4), pipe_r=0.14, bend_r=0.30, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_rotary_handwheel_valve(a, center=(+15.25, -2.2, 2.15), radius=0.20, rot=(0.0, -math.pi * 0.5, 0.0))
    t3.add_braided_hose_loom(
        a,
        p0=(+15.42, -3.2, 3.15), p1=(+15.18, -2.6, 2.65),
        p2=(+15.18, -1.8, 2.25), p3=(+15.42, -1.2, 1.95),
        radius=0.036, strands=2, n_clamps=3,
    )
    # Exterior -Y plaza entry hood coping drip trim & security keypad
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -11.35, 4.88), length=11.4, width=0.28, height=0.08, joints=3)
    t3.add_keypad_access_terminal(a, center=(+2.6, -9.48, 1.48), width=0.22, height=0.34, depth=0.07)


# ===========================================================================
# COMPLETE 10-MODULE FRONTIER STARPORT TOWN V2 REGISTRY
# ===========================================================================
ST2_CATALOG: list[dict[str, Any]] = [
    {"id": "st2_trade_guildhall_32m",             "builder": build_st2_trade_guildhall_32m,             "desc": "Landmark 4-storey (32m x 22m x 22m) Frontier Trade Guildhall & Port Authority w/ telemetry clock crown"},
    {"id": "st2_unified_twin_starport_apron_64m", "builder": build_st2_unified_twin_starport_apron_64m, "desc": "ONE seamless unified 64m x 36m two-ship starport apron w/ dual sci-fi PAD 01 reticles & fueling booms"},
    {"id": "st2_control_tower_monolith_36m",      "builder": build_st2_control_tower_monolith_36m,      "desc": "36m canted Starport ATC & Comms Tower w/ overhanging armored cab, catwalk collar & radar mast"},
    {"id": "st2_arcade_townhouse_wide_20m",       "builder": build_st2_arcade_townhouse_wide_20m,       "desc": "Cohesive 3-storey (20m wide) frontier commercial/residential terrace w/ vaulted shop arcade & balcony"},
    {"id": "st2_arcade_townhouse_narrow_12m",     "builder": build_st2_arcade_townhouse_narrow_12m,     "desc": "Adapted 2-storey (12m wide) chamfered-prow corner merchant townhouse variant w/ roof terrace pergola"},
    {"id": "st2_cargo_customs_warehouse_28m",     "builder": build_st2_cargo_customs_warehouse_28m,     "desc": "28m x 18m x 12m arched-rib customs & freight depot w/ recessed loading bay & overhead gantry rail"},
    {"id": "st2_civic_plaza_monument_16m",        "builder": build_st2_civic_plaza_monument_16m,        "desc": "16m stepped octagonal plaza amphitheater & illuminated Astrolabe water-condenser fountain w/ bonsai"},
    {"id": "st2_street_skybridge_arcade_16m",     "builder": build_st2_street_skybridge_arcade_16m,     "desc": "16m covered pedestrian skybridge & overhead conduit gallery spanning High Street w/ pendant lamps"},
    {"id": "st2_perimeter_gatehouse_24m",         "builder": build_st2_perimeter_gatehouse_24m,         "desc": "24m-span battered Frontier Town Entry Gatehouse w/ blast-door archway, guard blister & arrival signage"},
    {"id": "st2_customs_trade_hall_interior_32m", "builder": build_st2_customs_trade_hall_interior_32m, "desc": "32m x 18m x 11m navigable Starport Customs & Trade Hall w/ skylights, mezzanine & panoramic apron bay"},
]
ST2_BY_ID: dict[str, dict[str, Any]] = {spec["id"]: spec for spec in ST2_CATALOG}


def build_starport_town_v2_kit_cache(
    theme_mats: dict[str, bpy.types.Material] | None = None,
    *,
    part_ids: list[str] | None = None,
    export_dir: str | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, Any]]:
    """Builds, caches, and optionally exports Starport Town v2 modules (+ manifest)."""
    mats = theme_mats if theme_mats is not None else build_starport_town_v2_materials("frontier_civic")
    wanted = set(part_ids) if part_ids is not None else None
    specs = [s for s in ST2_CATALOG if wanted is None or s["id"] in wanted]
    cache: dict[str, bpy.types.Mesh] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    for idx, spec in enumerate(specs, 1):
        pid = spec["id"]
        t0 = time.time()
        tb = TownBuilder(pid)
        spec["builder"](tb)
        mesh = tb.finish(mats)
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
                f"[starport_town_v2_kit] ({idx:02d}/{len(ST2_CATALOG):02d}) {pid:36s} | "
                f"{tris:7,d} tris | {size[0]:6.1f}x{size[1]:6.1f}x{size[2]:6.1f}m ({dt:.2f}s)",
                flush=True,
            )

    manifest = {
        "library": "SpaceGame_StarportTown_V2_Kit",
        "version": "2.0",
        "module_count": len(manifest_parts),
        "total_unique_tris": total_tris,
        "avg_tris_per_module": round(total_tris / max(1, len(manifest_parts)), 1),
        "modules": manifest_parts,
    }

    if export_dir:
        mpath = os.path.join(export_dir, "starport_town_v2_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[starport_town_v2_kit] Manifest written: {mpath} "
                f"({len(manifest_parts)} modules, {total_tris:,d} total unique tris)",
                flush=True,
            )

    return cache, manifest


def build_dressing_micro_cache(
    mats: dict[str, bpy.types.Material],
    *,
    verbose: bool = False,
) -> dict[str, bpy.types.Mesh]:
    """Builds selected street/apron/interior dressing parts from micro_kit, micro_kit_frontier, and micro_kit_variants
    using TownBuilder so all 71 slots & BMVert-safe kitbashing stay 100% consistent."""
    cache: dict[str, bpy.types.Mesh] = {}
    targets: list[tuple[str, Callable[[Any], None]]] = [
        # micro_kit_frontier streetscape, plaza & organic props
        ("mkf_street_kiosk_counter_4m",  mkf.build_mkf_street_kiosk_counter_4m),
        ("mkf_catenary_awning_4m",       mkf.build_mkf_catenary_awning_4m),
        ("mkf_awning_membrane_civic_4m", mkf.build_mkf_awning_membrane_civic_4m),
        ("mkf_sculpted_planter_tree",    mkf.build_mkf_sculpted_planter_tree),
        ("mkf_civic_planter_bench_4m",   mkf.build_mkf_civic_planter_bench_4m),
        ("mkf_street_lamp_arch_4m",      mkf.build_mkf_street_lamp_arch_4m),
        ("mkf_storm_drain_curb_4m",      mkf.build_mkf_storm_drain_curb_4m),
        ("mkf_transit_totem_holo",       mkf.build_mkf_transit_totem_holo),
        ("mkf_neon_blade_sign_unit",     mkf.build_mkf_neon_blade_sign_unit),
        ("mkf_strapped_cargo_cluster",   mkf.build_mkf_strapped_cargo_cluster),
        ("mkf_cable_reel_and_hoses",     mkf.build_mkf_cable_reel_and_hoses),
        ("mkf_atmo_condenser_fin_unit",  mkf.build_mkf_atmo_condenser_fin_unit),
        ("mkf_water_cistern_pod",        mkf.build_mkf_water_cistern_pod),
        ("mkf_solar_wing_panel_4m",      mkf.build_mkf_solar_wing_panel_4m),
        ("mkf_stone_step_riser_4m",      mkf.build_mkf_stone_step_riser_4m),
        ("mkf_tool_workbench_4m",        mkf.build_mkf_tool_workbench_4m),
        ("mkf_holo_bounty_jukebox",      mkf.build_mkf_holo_bounty_jukebox),
        # micro_kit aerospace & apron props
        ("mk_pipe_bundle_4m",            mk.build_mk_pipe_bundle_4m),
        ("mk_pipe_elbow_manifold",       mk.build_mk_pipe_elbow_manifold),
        ("mk_cryo_sphere_cluster",       mk.build_mk_cryo_sphere_cluster),
        ("mk_switchgear_box",            mk.build_mk_switchgear_box),
        ("mk_deck_strobe_bollard",       mk.build_mk_deck_strobe_bollard),
        ("mk_floodlight_bank",           mk.build_mk_floodlight_bank),
        ("mk_radiator_fin_bank",         mk.build_mk_radiator_fin_bank),
        ("mk_holo_sign_housing",         mk.build_mk_holo_sign_housing),
        ("mk_sensor_mast_tall",          mk.build_mk_sensor_mast_tall),
        ("mk_comms_dish_assembly",       mk.build_mk_comms_dish_assembly),
        # micro_kit_variants industrial_heavy & frontier_salvage dressing
        ("mk_pipe_manifold_wall__ind",   mkv.build_armor_panel_industrial_heavy),
        ("mk_floodlight__ind",           mkv.build_floodlight_industrial_heavy),
        ("mk_comms__ind",                mkv.build_comms_industrial_heavy),
        ("mk_balcony__salvage",          mkv.build_balcony_frontier_salvage),
    ]
    for pid, fn in targets:
        tb = TownBuilder(pid)
        fn(tb)
        mesh = tb.finish(mats)
        cache[pid] = mesh
        if verbose:
            print(f"[starport_town_v2_kit] Prop {pid:32s} | {mk._mesh_tri_count(mesh):6,d} tris", flush=True)
    return cache


def main() -> None:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = build_starport_town_v2_materials("frontier_civic")
    _, manifest = build_starport_town_v2_kit_cache(mats, export_dir=ST2_OUT_DIR, verbose=True)
    print(
        f"[starport_town_v2_kit] DONE in {time.time() - t0:.2f}s | "
        f"{manifest['module_count']} GLBs | {manifest['total_unique_tris']:,d} unique tris",
        flush=True,
    )


if __name__ == "__main__":
    main()

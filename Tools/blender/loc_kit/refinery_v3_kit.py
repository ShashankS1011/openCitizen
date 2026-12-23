"""Mega-Refinery, Deep-Core Mine & Heavy Cargo Hub v3 Kit (`refinery_v3_kit.py`).

Upgrades SpaceGame's heavy industrial / refinery / mining / cargo tier to our
Monumental Unified-Architecture + Multi-Scale + `micro_kit_variants` (`industrial_heavy`)
gold standard (Star Citizen Hurston/Lorville x Dune Giedi Prime x Alien Nostromo/Hadley's Hope):

  - 80% Bold Monumental Industrial Planes (Visual Rest Areas):
      Colossal 150m tapered hydro-cracking monoliths, 96m sloped ore-smelter bastions,
      sweeping enclosed ore-conveyor viaducts on sculpted concrete Y-piers, towering
      42m A-frame intermodal straddle cranes, and massive cryo-tank containment bastions.
  - 20% Concentrated `industrial_heavy` Mechanical Detail:
      Flanged manifold pipe runs, red shutoff valves, thermal radiator canyons,
      bolted gusset plates, hazard bumpers, lifting pad-eyes, perforated steel grates,
      real `ui_screens_atlas.png` (`REF-15`, `LOG-09`, `ENG-02`, `MIN-04`) &
      `scifi_signage_atlas.png` decals, plus direct cross-kitbashing with
      `loc_kit.micro_kit_variants` (`industrial_heavy`) & `loc_kit.micro_kit`.

Exports 12 unique monumental & navigable industrial `.glb` modules (`400k-650k` unique tris)
+ `refinery_v3_manifest.json` into `SourceAssets/generated/loc_kit/refinery_v3/`.

ALWAYS run on live NVIDIA L4 GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/refinery_v3_kit.py \\
      --sync-out SourceAssets/generated/loc_kit/refinery_v3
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

RF3_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "refinery_v3")

# ---------------------------------------------------------------------------
# Monumental + Micro Bevel Buckets & Unified Material Slots
# ---------------------------------------------------------------------------
# (bevel_width_m, segments, sharp_angle_deg)
RF3_BUCKETS: dict[str, tuple[float, int, float]] = {
    **mk.MICRO_BUCKETS,
    "mega":     (0.32, 2, 26.0),   # Colossal 150m cracking towers, 96m smelter glacis, piers
    "monolith": (0.14, 2, 26.0),   # Crane portal legs, viaduct hoods, bunker bastions, silos
    "struct":   (0.055, 2, 26.0),  # Bridge girders, arch ribs, gantry decks, container frames
}

RF3_EXTRA_SLOTS: list[str] = [
    "rf3_concrete_monolith",  # Colossal dark brutalist poured concrete (ZERO diamond-plate!)
    "rf3_gunmetal_plate",     # Forged dark titanium-gunmetal armor slabs (brushed_titanium)
    "rf3_steel_weathered",    # Heavy weathered structural steel (painted_steel)
    "rf3_iron_oxide",         # Oxidized red-brown industrial iron cladding & hoppers
    "rf3_crane_orange",       # Iconic heavy intermodal gantry crane safety-vermilion
    "rf3_hazard_yellow",      # Crisp industrial hazard-amber/yellow markings & bumpers
    "rf3_container_slate",    # Intermodal ISO cargo container weathered slate-blue
    "rf3_container_olive",    # Intermodal ISO cargo container muted industrial olive
    "rf3_asphalt_apron",      # Heavy dark industrial slag/tarmac cargo apron
    "rf3_pad_deck",           # Real make_scifi_pad_material() octagonal reticle (ZERO 'H'!)
    "rf3_molten_core",        # Incandescent molten furnace / slag / crucible emission
    "rf3_flare_flame",        # Translucent shadowless gas-flare plume for 150m stack crowns
    "rf3_plasma_beam",        # Deep-core vertical plasma bore column (shadowless translucent!)
    "rf3_clear_glass",        # Ultra-clear anti-reflective bridge glass (shadow transparent)
    "rf3_visor_glass",        # Smoked dark industrial exterior observation visor glass
    "rf3_armored_viewport",   # Wave 5A 100% opaque dark-anodized armored viewport (ZERO glass/translucency!)
]

# Wave 5A Tier-3 semantic palette mapping -> native Refinery v3 opaque slots (ZERO translucent glass!)
RF3_TIER3_PALETTE: dict[str, str] = {
    "hull": "rf3_steel_weathered",
    "gunmetal": "rf3_gunmetal_plate",
    "frame": "rf3_steel_weathered",
    "dark": "mk_steel_dark",
    "chrome": "mk_chrome",
    "brass": "rf3_hazard_yellow",
    "copper": "rf3_iron_oxide",
    "rubber": "mk_upholstery",
    "fabric": "mk_upholstery",
    "wood": "rf3_steel_weathered",
    "concrete": "rf3_concrete_monolith",
    "grate": "mk_grate",
    "ceramic": "rf3_container_slate",
    "accent": "rf3_crane_orange",
    "accent_red": "mk_accent_red",
    "accent_blue": "rf3_container_slate",
    "hazard": "rf3_hazard_yellow",
    "emi_cyan": "mk_emissive_cyan",
    "emi_amber": "mk_emissive_amber",
    "emi_warm": "mk_emissive_warm",
    "emi_red": "mk_emissive_red",
    "emi_green": "mk_emissive_cyan",
    "ui_screen": "mk_ui_screen",
    "signage": "mk_signage_plate",
}

RF3_SLOTS: list[str] = list(mkv.VARIANT_SLOTS) + RF3_EXTRA_SLOTS
RF3_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(RF3_SLOTS)}


# ---------------------------------------------------------------------------
# Specialized Industrial Shaders (Anti-Reflective Glass, Molten Slag, Flares)
# ---------------------------------------------------------------------------
def _make_clear_bridge_glass(
    name: str,
    tint: tuple[float, float, float] = (0.86, 0.92, 0.96),
    fresnel_blend: float = 0.042,
) -> bpy.types.Material:
    """Anti-reflective shadow-transparent panoramic bridge glass (crystal clear view outside!)."""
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


def _make_visor_glass(
    name: str,
    tint: tuple[float, float, float] = (0.04, 0.06, 0.08),
    emit_rgb: tuple[float, float, float] = (1.00, 0.56, 0.16),
    emit_str: float = 1.85,
) -> bpy.types.Material:
    """Smoked exterior armored industrial cab/blister visor with warm amber interior hint."""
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
    bsdf.inputs["Metallic"].default_value = 0.32
    bsdf.inputs["Roughness"].default_value = 0.08
    if bsdf.inputs.get("Emission Color") is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_molten_core_mat(name: str = "RF3_MoltenCore", strength: float = 16.5) -> bpy.types.Material:
    """Procedural incandescent molten metal / furnace slag shader (rich thermal variation!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.06, 0.02, 0.01, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.35

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 0.55
    n1.inputs["Detail"].default_value = 7.0
    n1.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], n1.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.18
    ramp.color_ramp.elements[0].color = (0.35, 0.04, 0.005, 1.0)
    e1 = ramp.color_ramp.elements.new(0.46)
    e1.color = (1.00, 0.24, 0.02, 1.0)
    ramp.color_ramp.elements[2].position = 0.78
    ramp.color_ramp.elements[2].color = (1.00, 0.78, 0.18, 1.0)
    nt.links.new(n1.outputs["Fac"], ramp.inputs["Fac"])

    if bsdf.inputs.get("Emission Color") is not None:
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_flare_flame_mat(
    name: str = "RF3_FlareFlame",
    core_rgb: tuple[float, float, float] = (1.00, 0.76, 0.22),
    tip_rgb: tuple[float, float, float] = (1.00, 0.24, 0.02),
    strength: float = 28.0,
) -> bpy.types.Material:
    """Shadowless translucent gas-flare flame plume fading naturally toward its tip."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    n_turb = nt.nodes.new("ShaderNodeTexNoise")
    n_turb.inputs["Scale"].default_value = 3.2
    n_turb.inputs["Detail"].default_value = 6.0
    n_turb.inputs["Roughness"].default_value = 0.6
    nt.links.new(tc.outputs["Object"], n_turb.inputs["Vector"])

    # Color cools from incandescent gold at base to fierce fiery orange at tip
    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    col_mix.inputs[6].default_value = (*core_rgb, 1.0)
    col_mix.inputs[7].default_value = (*tip_rgb, 1.0)
    nt.links.new(sep.outputs["Z"], col_mix.inputs[0])

    # Opacity fades softly from base (0.85) to tip (0.04) modulated by turbulence
    mr_op = nt.nodes.new("ShaderNodeMapRange")
    mr_op.inputs["From Min"].default_value = 0.0
    mr_op.inputs["From Max"].default_value = 1.0
    mr_op.inputs["To Min"].default_value = 0.88
    mr_op.inputs["To Max"].default_value = 0.06
    mr_op.clamp = True
    nt.links.new(sep.outputs["Z"], mr_op.inputs["Value"])

    mul_op = nt.nodes.new("ShaderNodeMath")
    mul_op.operation = "MULTIPLY"
    mul_op.use_clamp = True
    nt.links.new(mr_op.outputs["Result"], mul_op.inputs[0])
    nt.links.new(n_turb.outputs["Fac"], mul_op.inputs[1])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    emi = nt.nodes.new("ShaderNodeEmission")
    emi.inputs["Strength"].default_value = strength
    nt.links.new(col_mix.outputs[2], emi.inputs["Color"])

    mix_f = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mul_op.outputs["Value"], mix_f.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_f.inputs[1])
    nt.links.new(emi.outputs["Emission"], mix_f.inputs[2])

    mix_s = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_s.inputs["Fac"])
    nt.links.new(mix_f.outputs["Shader"], mix_s.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_s.inputs[2])
    nt.links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_plasma_beam_mat(
    name: str = "RF3_PlasmaBeam",
    rgb: tuple[float, float, float] = (1.00, 0.52, 0.10),
    strength: float = 24.0,
) -> bpy.types.Material:
    """Translucent shadowless plasma-bore energy column with bright Fresnel core."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    emi = nt.nodes.new("ShaderNodeEmission")
    emi.inputs["Color"].default_value = (*rgb, 1.0)
    emi.inputs["Strength"].default_value = strength
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    inv.use_clamp = True
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])
    mix_p = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(inv.outputs["Value"], mix_p.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_p.inputs[1])
    nt.links.new(emi.outputs["Emission"], mix_p.inputs[2])
    mix_s = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_s.inputs["Fac"])
    nt.links.new(mix_p.outputs["Shader"], mix_s.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_s.inputs[2])
    nt.links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_refinery_v3_materials(
    theme: str = "megarefinery",
) -> dict[str, bpy.types.Material]:
    """Builds all 53 PBR materials (`38 industrial_heavy variant slots + 15 monumental rf3 slots`).

    Themes:
      - 'megarefinery': Hurston/Lorville brutalist dark gunmetal + volcanic soot + molten amber
      - 'interior':     Clean high-contrast industrial steel + anti-reflective glass + bright UI
      - 'frontier_arid': Arid ochre dust weathering on the exact same industrial material grammar!
    ZERO `dark_metal` (diamond-plate tread) anywhere!
    """
    is_arid = (theme == "frontier_arid")
    is_int = (theme == "interior")
    clim = "arid" if is_arid else ("none" if is_int else "volcanic")
    camt = 0.34 if is_arid else (0.0 if is_int else 0.22)
    wlth = 0.42 if is_arid else (0.64 if is_int else 0.50)
    wr = 0.66 if is_arid else (0.38 if is_int else 0.58)
    pfx = f"RF3_{theme}"

    # Start from our authentic `industrial_heavy` 38-slot variant material set
    mats = mkv.build_variant_materials("industrial_heavy")

    # Tune key shared base slots for deep, moody, high-contrast Hurston/Lorville industrial PBR!
    mats["mk_armor_hull"] = pbr.get_layered_material(
        f"{pfx}_mk_armor", "brushed_titanium",
        tint=(0.20, 0.21, 0.23) if not is_arid else (0.26, 0.24, 0.22),
        climate=clim, climate_amount=camt * 0.42, wealth=wlth, wear=wr * 0.85,
        uv_scale=0.58, triplanar=True, rough_bias=0.00, metallic_override=0.76, bump_strength=0.54,
    )
    mats["mk_gunmetal"] = pbr.get_layered_material(
        f"{pfx}_mk_gunmetal", "brushed_titanium",
        tint=(0.11, 0.12, 0.14), climate=clim, climate_amount=camt * 0.35,
        wealth=wlth, wear=wr * 0.90, uv_scale=0.72, triplanar=True,
        rough_bias=0.00, metallic_override=0.86, bump_strength=0.52,
    )
    mats["mk_steel_frame"] = pbr.get_layered_material(
        f"{pfx}_mk_frame", "painted_steel",
        tint=(0.18, 0.19, 0.21), climate=clim, climate_amount=camt * 0.40,
        wealth=wlth, wear=wr, uv_scale=0.60, triplanar=True,
        rough_bias=0.02, metallic_override=0.78, bump_strength=0.60,
    )
    mats["mk_steel_dark"] = pbr.get_layered_material(
        f"{pfx}_mk_dark", "brushed_titanium",
        tint=(0.055, 0.060, 0.070), climate=clim, climate_amount=camt * 0.24,
        wealth=wlth, wear=wr * 0.85, uv_scale=0.75, triplanar=True,
        rough_bias=0.04, metallic_override=0.84, bump_strength=0.48,
    )
    mats["mk_concrete"] = pbr.get_layered_material(
        f"{pfx}_mk_conc", "concrete_brutalist",
        tint=(0.14, 0.14, 0.15) if not is_arid else (0.24, 0.20, 0.17),
        climate=clim, climate_amount=camt * 0.52, wealth=wlth * 0.82, wear=wr,
        uv_scale=0.34, triplanar=True, rough_bias=0.06, metallic_override=0.0, bump_strength=1.05,
    )
    mats["mk_ceramic_tile"] = pbr.get_layered_material(
        f"{pfx}_mk_deck", "brushed_titanium" if is_int else "asphalt_pad",
        tint=(0.065, 0.072, 0.084) if is_int else (0.075, 0.078, 0.085),
        climate=clim, climate_amount=camt * 0.22, wealth=wlth, wear=wr * 0.80,
        uv_scale=0.55 if is_int else 0.28, triplanar=True,
        rough_bias=-0.10 if is_int else -0.02, metallic_override=0.38 if is_int else 0.12, bump_strength=0.52,
    )
    mats["mk_hazard_yellow"] = pbr.get_layered_material(
        f"{pfx}_mk_hazyel", "painted_steel",
        tint=(0.95, 0.58, 0.03), climate=clim, climate_amount=camt * 0.18,
        wealth=0.68, wear=wr * 0.72, uv_scale=0.78, triplanar=True,
        rough_bias=-0.04, metallic_override=0.14, bump_strength=0.38,
    )
    mats["mk_grate"] = pbr.get_layered_material(
        f"{pfx}_mk_grate", "rusty_grate",
        tint=(0.14, 0.13, 0.13), climate=clim, climate_amount=camt * 0.25,
        wealth=0.52, wear=0.78, uv_scale=1.15, triplanar=True,
        rough_bias=0.02, metallic_override=0.84, bump_strength=1.10,
    )
    mats["mk_upholstery"] = pbr.get_layered_material(
        f"{pfx}_mk_upholstery", "canvas_tarp",
        tint=(0.11, 0.11, 0.12), climate="none", climate_amount=0.0,
        wealth=0.78, wear=0.32, uv_scale=1.6, triplanar=True,
        rough_bias=0.18, metallic_override=0.0, bump_strength=0.50,
    )
    mats["mkv_ind_cast"] = pbr.get_layered_material(
        f"{pfx}_ind_cast", "painted_steel",
        tint=(0.17, 0.18, 0.20), climate=clim, climate_amount=camt * 0.24,
        wealth=0.48, wear=0.64, uv_scale=0.64, triplanar=True,
        rough_bias=0.04, metallic_override=0.78, bump_strength=0.68,
    )
    mats["mkv_ind_pipe_orange"] = pbr.get_layered_material(
        f"{pfx}_ind_pipe_org", "painted_steel",
        tint=(0.76, 0.22, 0.04), climate=clim, climate_amount=camt * 0.18,
        wealth=0.54, wear=0.56, uv_scale=0.75, triplanar=True,
        rough_bias=-0.02, metallic_override=0.40, bump_strength=0.52,
    )
    mats["mk_glass"] = _make_clear_bridge_glass(
        f"{pfx}_mk_glass",
        tint=(0.88, 0.94, 0.98) if is_int else (0.72, 0.82, 0.88),
        fresnel_blend=0.015 if is_int else 0.12,
    )
    mats["mk_emissive_amber"] = pbr.get_emissive_material(f"{pfx}_emi_amber", (1.00, 0.42, 0.05), strength=7.5 if is_int else 9.5)
    mats["mk_emissive_warm"] = pbr.get_emissive_material(f"{pfx}_emi_warm", (1.00, 0.78, 0.42), strength=6.5 if is_int else 8.5)
    mats["mk_emissive_cyan"] = pbr.get_emissive_material(f"{pfx}_emi_cyan", (0.14, 0.86, 1.00), strength=7.5)
    mats["mk_emissive_red"] = pbr.get_emissive_material(f"{pfx}_emi_red", (1.00, 0.12, 0.04), strength=12.0)
    mats["mk_ui_screen"] = mk._make_atlas_material(
        f"{pfx}_ui", mk.UI_ATLAS_PATH, emission_strength=4.2 if is_int else 3.0, roughness=0.12, base_mult=0.18,
    )
    mats["mk_signage_plate"] = mk._make_atlas_material(
        f"{pfx}_sign", mk.SIGNAGE_ATLAS_PATH, emission_strength=2.2, roughness=0.26, base_mult=0.50,
    )

    # 15 Monumental Refinery v3 Extra Materials (deep dark brutalist PBR — ZERO pastel or bare gray!)
    extra: dict[str, bpy.types.Material] = {
        "rf3_concrete_monolith": pbr.get_layered_material(
            f"{pfx}_concrete_mono", "concrete_brutalist",
            tint=(0.14, 0.14, 0.15) if not is_arid else (0.24, 0.19, 0.15),
            climate=clim, climate_amount=camt * 0.56, wealth=wlth * 0.76, wear=min(0.88, wr * 1.12),
            uv_scale=0.36, triplanar=True, rough_bias=0.06, metallic_override=0.0, bump_strength=1.22,
        ),
        "rf3_gunmetal_plate": pbr.get_layered_material(
            f"{pfx}_gunmetal_plate", "brushed_titanium",
            tint=(0.10, 0.11, 0.135) if not is_arid else (0.15, 0.14, 0.14),
            climate=clim, climate_amount=camt * 0.34, wealth=wlth * 0.86, wear=wr * 0.92,
            uv_scale=0.48, triplanar=True, rough_bias=-0.04, metallic_override=0.84, bump_strength=0.64,
        ),
        "rf3_steel_weathered": pbr.get_layered_material(
            f"{pfx}_steel_weath", "painted_steel",
            tint=(0.17, 0.18, 0.20) if not is_arid else (0.24, 0.21, 0.19),
            climate=clim, climate_amount=camt * 0.40, wealth=wlth * 0.84, wear=wr * 1.02,
            uv_scale=0.55, triplanar=True, rough_bias=0.02, metallic_override=0.76, bump_strength=0.74,
        ),
        "rf3_iron_oxide": pbr.get_layered_material(
            f"{pfx}_iron_oxide", "corrugated_rust" if not is_int else "painted_steel",
            tint=(0.38, 0.14, 0.06), climate=clim, climate_amount=camt * 0.32,
            wealth=0.34, wear=0.74, uv_scale=0.45, triplanar=True,
            rough_bias=0.06, metallic_override=0.54, bump_strength=0.90,
        ),
        "rf3_crane_orange": pbr.get_layered_material(
            f"{pfx}_crane_orange", "painted_steel",
            tint=(0.76, 0.18, 0.03), climate=clim, climate_amount=camt * 0.18,
            wealth=0.62, wear=wr * 0.80, uv_scale=0.54, triplanar=True,
            rough_bias=-0.04, metallic_override=0.26, bump_strength=0.46,
        ),
        "rf3_hazard_yellow": pbr.get_layered_material(
            f"{pfx}_hazard_yel", "painted_steel",
            tint=(0.94, 0.56, 0.03), climate=clim, climate_amount=camt * 0.16,
            wealth=0.68, wear=wr * 0.72, uv_scale=0.72, triplanar=True,
            rough_bias=-0.04, metallic_override=0.14, bump_strength=0.38,
        ),
        "rf3_container_slate": pbr.get_layered_material(
            f"{pfx}_cont_slate", "painted_steel",
            tint=(0.11, 0.20, 0.28), climate=clim, climate_amount=camt * 0.22,
            wealth=0.56, wear=wr * 0.85, uv_scale=0.64, triplanar=True,
            rough_bias=0.00, metallic_override=0.44, bump_strength=0.54,
        ),
        "rf3_container_olive": pbr.get_layered_material(
            f"{pfx}_cont_olive", "painted_steel",
            tint=(0.16, 0.22, 0.14), climate=clim, climate_amount=camt * 0.22,
            wealth=0.54, wear=wr * 0.85, uv_scale=0.64, triplanar=True,
            rough_bias=0.00, metallic_override=0.42, bump_strength=0.54,
        ),
        "rf3_asphalt_apron": pbr.get_layered_material(
            f"{pfx}_asphalt", "asphalt_pad",
            tint=(0.068, 0.072, 0.078) if not is_arid else (0.16, 0.13, 0.10),
            climate=clim, climate_amount=camt * 0.34, wealth=wlth, wear=wr,
            uv_scale=0.26, triplanar=True, rough_bias=-0.08 if not is_arid else 0.02,
            metallic_override=0.10, bump_strength=0.78,
        ),
        "rf3_pad_deck": pbr.make_scifi_pad_material(
            f"{pfx}_scifi_pad", climate="arid" if is_arid else "volcanic", wealth=0.62 if not is_arid else 0.50,
        ),
        "rf3_molten_core": _make_molten_core_mat(f"{pfx}_molten", strength=16.5),
        "rf3_flare_flame": _make_flare_flame_mat(f"{pfx}_flare", strength=28.0),
        "rf3_plasma_beam": _make_plasma_beam_mat(f"{pfx}_plasma", rgb=(1.00, 0.48, 0.08), strength=22.0),
        "rf3_clear_glass": _make_clear_bridge_glass(
            f"{pfx}_clear_glass", tint=(0.90, 0.95, 0.98), fresnel_blend=0.014,
        ),
        "rf3_visor_glass": _make_visor_glass(
            f"{pfx}_visor_glass", tint=(0.03, 0.05, 0.07), emit_rgb=(1.00, 0.48, 0.10), emit_str=1.9,
        ),
        "rf3_armored_viewport": _make_visor_glass(
            f"{pfx}_armored_viewport", tint=(0.032, 0.048, 0.064), emit_rgb=(1.00, 0.50, 0.12), emit_str=0.38,
        ),
    }
    mats.update(extra)
    return mats


# ---------------------------------------------------------------------------
# `RefineryBuilder(mkv.VariantBuilder)`: 53-Slot Monumental Industrial CAD Engine
# ---------------------------------------------------------------------------
def _chamfer_rect(hw: float, hd: float, cut: float) -> list[tuple[float, float]]:
    c = min(cut, hw * 0.44, hd * 0.44)
    return [
        (-hw + c, -hd), (hw - c, -hd),
        (hw, -hd + c), (hw, hd - c),
        (hw - c, hd), (-hw + c, hd),
        (-hw, hd - c), (-hw, -hd + c),
    ]


def _hex_pts(rx: float, ry: float | None = None, rot_deg: float = 0.0) -> list[tuple[float, float]]:
    ry_v = rx if ry is None else ry
    r0 = math.radians(rot_deg)
    return [(math.cos(r0 + i * math.pi / 3.0) * rx, math.sin(r0 + i * math.pi / 3.0) * ry_v) for i in range(6)]


def _oct_pts(r: float) -> list[tuple[float, float]]:
    return [(math.cos(i * math.pi / 4.0 + math.pi / 8.0) * r, math.sin(i * math.pi / 4.0 + math.pi / 8.0) * r) for i in range(8)]


class RefineryBuilder(mkv.VariantBuilder):
    """Monumental + micro-detail industrial CAD builder supporting all 53 RF3_SLOTS."""

    def _tag(self, faces, mat: str) -> None:
        idx = RF3_SLOT_IDX[mat]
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
        tmp = RefineryBuilder(f"{self.name}_inc")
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
                allowed_idx = {RF3_SLOT_IDX[m] for m in allowed_mats if m in RF3_SLOT_IDX} if allowed_mats else None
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
            "mk_glass": "rf3_armored_viewport",
            "mkv_luxury_glass": "rf3_armored_viewport",
        }
        if mat_remap:
            effective_remap.update(mat_remap)

        idx_remap: dict[int, int] = {}
        for k, v in effective_remap.items():
            if k in RF3_SLOT_IDX and v in RF3_SLOT_IDX:
                idx_remap[RF3_SLOT_IDX[k]] = RF3_SLOT_IDX[v]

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
        mat: str = "rf3_pad_deck",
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

    def truss_span(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float,
        height: float,
        bays: int,
        chord_r: float = 0.14,
        brace_r: float = 0.09,
        mat: str = "rf3_steel_weathered",
    ) -> None:
        """True 3D triangulated heavy industrial box-truss span between p0 and p1."""
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 1e-3 or bays < 1:
            return
        fwd = d.normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(fwd.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        right = fwd.cross(up).normalized()
        up = right.cross(fwd).normalized()

        hw, hh = width * 0.5, height * 0.5
        corners = [(-hw, -hh), (+hw, -hh), (+hw, +hh), (-hw, +hh)]
        # 4 continuous longitudinal chords
        for cx, cz in corners:
            off = right * cx + up * cz
            self.beam(tuple(v0 + off), tuple(v1 + off), chord_r * 2.0, chord_r * 2.0, mat, bucket="struct")

        # Transverse bents & alternating Warren diagonal web braces
        for bi in range(bays + 1):
            t = bi / bays
            base = v0.lerp(v1, t)
            pts = [base + right * cx + up * cz for cx, cz in corners]
            for ci in range(4):
                self.beam(tuple(pts[ci]), tuple(pts[(ci + 1) % 4]), brace_r * 1.8, brace_r * 1.8, mat, bucket="mech")
            if bi < bays:
                nxt = v0.lerp(v1, (bi + 1) / bays)
                npts = [nxt + right * cx + up * cz for cx, cz in corners]
                # Side diagonals (alternating Warren pattern)
                for side_a, side_b in ((0, 3), (1, 2)):
                    if bi % 2 == 0:
                        self.beam(tuple(pts[side_a]), tuple(npts[side_b]), brace_r * 1.6, brace_r * 1.6, mat, bucket="mech")
                    else:
                        self.beam(tuple(pts[side_b]), tuple(npts[side_a]), brace_r * 1.6, brace_r * 1.6, mat, bucket="mech")
                # Top & bottom cross-diagonals
                self.beam(tuple(pts[3]), tuple(npts[2]), brace_r * 1.4, brace_r * 1.4, mat, bucket="mech")
                self.beam(tuple(pts[0]), tuple(npts[1]), brace_r * 1.4, brace_r * 1.4, mat, bucket="mech")

    def catwalk_ring(
        self,
        z: float,
        r_in: float,
        r_out: float,
        segs: int = 8,
        rail_h: float = 1.15,
        grate_mat: str = "mk_grate",
        rail_mat: str = "rf3_hazard_yellow",
        strut_mat: str = "rf3_gunmetal_plate",
    ) -> None:
        """Octagonal/polygonal wrap-around industrial maintenance catwalk collar with grate, rails & knee brackets."""
        self.ring((0.0, 0.0, z), r_out, r_in, 0.24, strut_mat, segs=segs, bucket="struct")
        self.ring((0.0, 0.0, z + 0.14), r_out - 0.12, r_in + 0.08, 0.08, grate_mat, segs=segs, bucket="fine")
        # Perimeter handrail stanchions + dual horizontal safety rails
        for i in range(segs):
            a0 = 2.0 * math.pi * i / segs
            a1 = 2.0 * math.pi * ((i + 1) % segs) / segs
            p0 = (math.cos(a0) * (r_out - 0.08), math.sin(a0) * (r_out - 0.08))
            p1 = (math.cos(a1) * (r_out - 0.08), math.sin(a1) * (r_out - 0.08))
            pi0 = (math.cos(a0) * (r_in - 0.4), math.sin(a0) * (r_in - 0.4))
            # Stanchion post + angled underside cantilever knee bracket
            self.tube((p0[0], p0[1], z + 0.12), (p0[0], p0[1], z + rail_h), 0.055, strut_mat, segs=8, bucket="smooth")
            self.beam((pi0[0], pi0[1], z - 1.9), (p0[0], p0[1], z - 0.12), 0.26, 0.34, strut_mat, bucket="struct")
            # Mid & top safety rails
            for rh, rm in ((rail_h * 0.52, strut_mat), (rail_h, rail_mat)):
                self.tube((p0[0], p0[1], z + rh), (p1[0], p1[1], z + rh), 0.048, rm, segs=8, bucket="smooth")

    def _build_bucket_obj(self, bucket: str, bm: bmesh.types.BMesh, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for slot_name in RF3_SLOTS:
            mesh.materials.append(theme_mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg = RF3_BUCKETS[bucket]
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
                f.material_index = RF3_SLOT_IDX[mat]
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_atlas")
        bm.to_mesh(mesh)
        bm.free()
        for slot_name in RF3_SLOTS:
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
            raise RuntimeError(f"RefineryBuilder '{self.name}' produced zero geometry")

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
        slot_keys = [RF3_SLOTS[i] for i in used_indices]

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
# MODULE 1: `rf3_cracker_monolith_150m`
# Colossal 150m tapered brutalist hydro-cracking monolith tower w/ flaring crown!
# ===========================================================================
def build_rf3_cracker_monolith_150m(b: RefineryBuilder) -> None:
    # 1. Colossal 3-stage sweeping tapered octagonal-hexagonal concrete & gunmetal monolith (80% clean planes!)
    p0 = _chamfer_rect(17.5, 17.5, 5.8)   # Z=0:  35m x 35m battered brutalist concrete root
    p1 = _chamfer_rect(13.2, 13.2, 4.4)   # Z=52: sweeping inward slope
    p2 = _chamfer_rect(10.6, 10.6, 3.6)   # Z=108: mid hydro-cracking shaft
    p3 = _chamfer_rect(8.6, 8.6, 2.8)     # Z=136: upper flare neck
    b.tapered_prism(p0, p1, 0.0, 52.0, mat="rf3_concrete_monolith", bucket="mega")
    b.tapered_prism(p1, p2, 52.0, 108.0, mat="rf3_gunmetal_plate", bucket="mega")
    b.tapered_prism(p2, p3, 108.0, 136.0, mat="rf3_gunmetal_plate", bucket="mega")
    # Crisp monumental horizontal expansion-joint belt bands (eliminates bare slab feel while keeping 80% bold planes!)
    for bz, br in ((18.0, 16.2), (52.0, 13.6), (92.0, 11.6), (124.0, 9.7)):
        b.tapered_prism(_chamfer_rect(br, br, br * 0.33), _chamfer_rect(br, br, br * 0.33),
                        bz - 0.85, bz + 0.85, mat="rf3_steel_weathered", bucket="monolith")

    # 2. Four monumental continuous sloped exoskeleton buttress fins sweeping 0..136m at diagonal corners!
    for i in range(4):
        ang = math.radians(45.0 + i * 90.0)
        b.push_xform(Matrix.Rotation(ang, 4, "Z"))
        # Massive unbroken battered concrete fin skirt (0..54m) + dark forged steel spine (54..136m)
        f0 = [(-2.2, -23.5), (2.2, -23.5), (1.6, -15.5), (-1.6, -15.5)]
        f1 = [(-1.8, -17.2), (1.8, -17.2), (1.4, -12.0), (-1.4, -12.0)]
        f2 = [(-1.3, -12.8), (1.3, -12.8), (1.0, -9.2), (-1.0, -9.2)]
        b.tapered_prism(f0, f1, 0.0, 54.0, mat="rf3_concrete_monolith", bucket="mega")
        b.tapered_prism(f1, f2, 54.0, 128.0, mat="rf3_steel_weathered", bucket="monolith")
        # Track M1: Riveted exoskeleton collar ribs, flange stiffeners & hydraulic/coolant conduits up all 4 buttress fins!
        gdl.dress_structural_beam_leg(
            b, (0.0, -22.2, 2.5), (0.0, -16.2, 53.0), 4.0, 3.2,
            n_collars=6, add_pipe=True, add_flange_ribs=True, pal=gdl.REFINERY_V3_PAL,
        )
        gdl.dress_structural_beam_leg(
            b, (0.0, -16.2, 55.0), (0.0, -12.0, 125.0), 3.1, 2.4,
            n_collars=6, add_pipe=True, add_flange_ribs=True, pal=gdl.REFINERY_V3_PAL,
        )
        # Heavy diagonal tie-back steel struts & twin hydraulic foundation stabilizers at fin root
        for sx_h in (-1.6, 1.6):
            gdl.add_hydraulic_stabilizer(
                b, (sx_h * 1.45, -24.4, 1.4), (sx_h * 1.05, -21.2, 14.5),
                barrel_r=0.46, pal=gdl.REFINERY_V3_PAL,
            )
            b.beam((sx_h * 1.2, -20.2, 26.0), (sx_h * 1.1, -15.4, 38.0), 0.55, 0.65, "rf3_gunmetal_plate", bucket="struct")
        # Diagonal steel tension brace + vertical red aviation warning beacon strip near top
        b.box((0.0, -13.0, 124.0), (0.55, 0.45, 7.5), "mk_emissive_red", bucket="raw")
        b.pop_xform()

    # 3. Deep Vertical Glowing Thermal Radiator Trenches on Front (-Y) & Rear (+Y) Faces!
    for sy in (-1.0, 1.0):
        b.push_xform(Matrix.Rotation(0.0 if sy < 0 else math.pi, 4, "Z"))
        # Recessed dark trench shroud + incandescent molten heat-pipe spine + 26 horizontal armored radiator fins!
        for zi in range(26):
            tz = zi / 25.0
            z = 16.0 + tz * 108.0
            # Interpolate face Y distance along the tapered monolith
            if z <= 52.0:
                fy = -(17.5 - (17.5 - 13.2) * (z / 52.0))
            elif z <= 108.0:
                fy = -(13.2 - (13.2 - 10.6) * ((z - 52.0) / 56.0))
            else:
                fy = -(10.6 - (10.6 - 8.6) * ((z - 108.0) / 28.0))
            w_fin = 5.4 - tz * 1.4
            b.chamfer_box((0.0, fy - 0.55, z), (w_fin, 1.45, 0.55), cut=0.14, mat="rf3_gunmetal_plate", bucket="struct")
            if zi % 2 == 0:
                b.box((0.0, fy - 0.10, z + 1.8), (w_fin * 0.72, 0.35, 2.2), "rf3_molten_core", bucket="raw")
        # Flanking heavy armored thermal trench cheek ribs
        for sx in (-1.0, 1.0):
            b.beam((sx * 3.1, -17.8, 12.0), (sx * 2.2, -9.2, 128.0), 1.05, 1.35, "rf3_steel_weathered", bucket="monolith")
        b.pop_xform()

    # 4. Twin Massive Vertical Flanged Catalyst Cracker Riser Columns on +/-X Flanks!
    for sx in (-1.0, 1.0):
        px = sx * 14.8
        # Heavy concrete pedestal -> massive vertical catalytic distillation drum (r=2.8m, Z=8..118m)
        b.chamfer_box((px, 0.0, 4.5), (6.8, 7.6, 9.0), cut=1.2, mat="rf3_concrete_monolith", bucket="monolith")
        b.cylinder((px, 0.0, 62.0), 2.85, 108.0, "rf3_iron_oxide", segs=24, bucket="smooth", r_top=2.35)
        b.sphere((px, 0.0, 116.0), (2.35, 2.35, 3.2), "rf3_iron_oxide", u_segs=24, v_segs=14, bucket="smooth")
        # Secondary high-pressure companion feed pipe + horizontal expansion tie-bridges every 18m!
        b.cylinder((px, -4.2, 54.0), 1.05, 96.0, "rf3_steel_weathered", segs=18, bucket="smooth")
        b.cylinder((px, +4.2, 54.0), 0.92, 96.0, "rf3_gunmetal_plate", segs=18, bucket="smooth")
        for tz in (18.0, 36.0, 54.0, 72.0, 90.0, 108.0):
            r_at = 2.85 - (tz - 8.0) / 108.0 * 0.50
            b.ring((px, 0.0, tz), r_at + 0.48, r_at - 0.05, 0.72, "rf3_gunmetal_plate", segs=24, bucket="struct")
            b.beam((sx * 10.5, 0.0, tz), (px, 0.0, tz), 1.4, 1.2, "rf3_steel_weathered", bucket="struct")
            b.flange_joint((px, -4.2, tz), (0.0, 0.0, 0.0), 1.05, mat="rf3_gunmetal_plate", bolt_count=8)
            b.flange_joint((px, +4.2, tz), (0.0, 0.0, 0.0), 0.92, mat="rf3_gunmetal_plate", bolt_count=8)
        # Sweeping overhead gooseneck crossover pipe looping into the upper monolith crown
        pts_go = [
            Vector((px, 0.0, 118.5)),
            Vector((px, 0.0, 125.0)),
            Vector((sx * 11.5, 0.0, 127.5)),
            Vector((sx * 8.2, 0.0, 125.0)),
        ]
        b.sweep_polyline(pts_go, radius=1.15, ring_segs=18, mat="rf3_steel_weathered", bucket="smooth")

    # 5. Three Elevated Service Gantry Collar Decks (Z = 34m, 76m, 114m) w/ Grating, Rails & Floods!
    for gz, r_in, r_out in ((34.0, 14.6, 18.2), (76.0, 11.8, 15.2), (114.0, 9.8, 13.0)):
        b.catwalk_ring(gz, r_in, r_out, segs=8, rail_h=1.25)
        # Glowing industrial work-beacon collar accent underneath gantry
        b.ring((0.0, 0.0, gz - 0.35), r_out - 0.25, r_out - 0.65, 0.34, "mk_emissive_amber", segs=8, bucket="raw")

    # Track M1: Caged vertical maintenance ladders & pressurized vertical conduit chases on +/-X shafts
    for sx in (-1.0, 1.0):
        # Lower concrete flank ladder + pipe chase (Z=4..34m) & mid steel flank ladder (Z=34..76m)
        for z0_l, z1_l, x0_l, x1_l in ((4.0, 34.0, 17.2, 14.7), (35.0, 76.0, 14.6, 12.1), (77.0, 114.0, 12.0, 10.4)):
            M_fl, wf, hf = gdl.wall_frame_from_quad(
                (sx * x0_l, -7.8, z0_l), (sx * x0_l, -4.6, z0_l),
                (sx * x1_l, -4.6, z1_l), (sx * x1_l, -7.8, z1_l),
                outward_hint=(sx, 0.0, 0.0),
            )
            b.push_xform(M_fl)
            gdl.add_caged_ladder_run(b, height=hf * 0.94, center=(-0.7, -0.42, 0.0), width=0.68, cage=True, pal=gdl.REFINERY_V3_PAL)
            gdl.add_pipe_manifold_run(b, length=hf * 0.90, vertical=True, center=(+0.75, -0.45, 0.0),
                                      n_pipes=2, pipe_r=0.22, spacing=0.62, add_valves=(z0_l < 10.0), pal=gdl.REFINERY_V3_PAL)
            b.pop_xform()

    # 6. Dramatic Flaring Ignition Crown (Z = 136..150m) + Layered Volumetric-Feel Plasma Flare Plume!
    c_bot = _oct_pts(9.6)
    c_top = _oct_pts(13.2)
    b.tapered_prism(c_bot, c_top, 134.0, 142.0, mat="rf3_gunmetal_plate", bucket="mega")
    b.ring((0.0, 0.0, 142.5), 12.6, 6.2, 2.2, "rf3_steel_weathered", segs=16, bucket="monolith")
    b.cylinder((0.0, 0.0, 142.2), 6.2, 1.4, "rf3_molten_core", segs=24, bucket="raw")
    # 8 Aggressive Outward-Canted Armored Ignition Blast-Petals rising to Z = 150.5m!
    for i in range(8):
        ang = i * math.pi / 4.0
        b.push_xform(Matrix.Rotation(ang, 4, "Z"))
        b.chamfer_box((0.0, -10.8, 146.5), (3.4, 1.35, 9.2), cut=0.35, mat="rf3_gunmetal_plate",
                      bucket="monolith", rot=(math.radians(-18.0), 0.0, 0.0))
        b.box((0.0, -9.8, 146.0), (1.1, 0.35, 6.4), "rf3_molten_core", bucket="raw",
              rot=(math.radians(-18.0), 0.0, 0.0))
        # High-altitude aviation strobe tips
        b.cylinder((0.0, -12.4, 151.0), 0.26, 0.85, "mk_emissive_red", segs=12, bucket="raw")
        b.pop_xform()
    # Sculpted multi-shell glowing gas-flare ignition plume leaping above the crown (Z = 143..168m!)
    flare_outer = [(5.2, 143.0), (6.4, 147.0), (4.8, 153.5), (3.2, 160.0), (1.4, 166.0), (0.2, 169.5)]
    flare_inner = [(3.4, 143.0), (4.2, 146.5), (2.8, 152.0), (1.5, 157.5), (0.3, 162.0)]
    b.lathe(flare_outer, segs=20, mat="rf3_flare_flame", bucket="raw", closed=False)
    b.lathe(flare_inner, segs=16, mat="rf3_molten_core", bucket="raw", closed=False)

    # 7. Ground-Level Heavy Base Apron & Concentrated `industrial_heavy` Micro-Detail (Z = 0..12m)
    b.chamfer_box((0.0, -18.5, 4.8), (14.0, 6.2, 9.6), cut=1.2, mat="rf3_gunmetal_plate", bucket="monolith")
    b.atlas_quad((0.0, -21.65, 8.2), 7.6, 2.4, atlas="signage", region="danger_high_voltage", facing="-Y")
    b.hazard_bumper((-6.6, -22.1, 1.1), (6.6, -22.1, 1.1), radius=0.22, segments=11)
    b.include_part(mkv.build_bulkhead_industrial_heavy, loc=(0.0, -21.35, 0.0), scale=1.55)
    b.include_part(mk.build_mk_radiator_fin_bank, loc=(10.6, -15.6, 12.0), scale=1.45)
    b.include_part(mk.build_mk_switchgear_box, loc=(-6.2, -21.5, 0.0), scale=1.35)

    # Wave 6B Tier-3 Volcanic-Industrial Cracker Base, Riser Manifolds, Blast Armor & Gantry Hardware
    # Preserves `-Y` airlock bulkhead opening (X in [-2.6, +2.6], Y=-21.35, Z in [0, 4.2]) 100% unobstructed!
    a = t3.Tier3Adapter(b, palette=RF3_TIER3_PALETTE)
    t3.add_sliding_door_track_and_seal(a, center=(0.0, -21.68, 4.45), length=4.8, track_w=0.24, track_h=0.14, is_overhead=True)
    t3.add_grated_trench_frame(a, center=(0.0, -21.95, 0.02), length=4.6, width=0.58, depth=0.05, bar_pitch=0.08)
    t3.add_keypad_access_terminal(a, center=(+3.45, -21.65, 1.55), width=0.26, height=0.38, depth=0.08)
    t3.add_recessed_mfd_bezel_screen(a, center=(+4.75, -21.65, 1.88), width=1.05, height=0.68, tile="ore_refinery")
    t3.add_industrial_toggle_breaker_panel(a, center=(-3.55, -21.65, 1.62), width=0.54, height=0.38, depth=0.065)
    t3.add_cable_gland_junction_box(a, center=(-3.55, -21.65, 0.96), width=0.42, height=0.30, depth=0.13)
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -21.35, 9.65), length=12.4, width=0.42, height=0.12, joints=4)
    for sx in (-1.0, 1.0):
        t3.add_fresnel_strobe_beacon(a, center=(sx * 4.4, -21.45, 5.35), radius=0.14, height=0.32, emitter_mat="emi_amber")
        t3.add_ballistic_reactive_armor_tile(a, center=(sx * 5.2, -21.62, 3.65), width=1.45, height=0.92, thick=0.10)
        t3.add_recessed_hex_bolt_plate(a, center=(sx * 5.2, -21.62, 5.85), width=0.82, height=0.54, thick=0.036, rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_gusset_bracket_rib(a, center=(sx * 6.4, -18.5, 9.2), length=1.1, height=0.9, thick=0.10, rot=(0.0, 0.0, 0.0 if sx < 0 else math.pi))
        t3.add_angled_louver_vent_grille(a, center=(sx * 7.05, -18.5, 5.4), width=3.4, height=1.8, depth=0.20, blade_count=7, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5))
        # Catalyst cracker riser pedestal manifolds, shutoff valve banks, cooling fins & braided pressure hoses
        px = sx * 14.8
        t3.add_machined_anchor_flange(a, center=(px, 0.0, 9.05), outer_r=3.35, inner_r=2.82, height=0.26, bolt_count=12)
        t3.add_flanged_pipe_elbow_manifold(a, center=(px, -4.45, 7.6), pipe_r=0.32, bend_r=0.68, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5))
        t3.add_rotary_handwheel_valve(a, center=(px, -5.25, 4.2), radius=0.34, rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_cooling_fin_heatsink_block(a, center=(px + sx * 3.45, 0.0, 4.6), width=2.4, depth=0.32, height=1.25, fin_count=16, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5))
        t3.add_braided_hose_loom(
            a,
            p0=(px, -3.9, 6.2), p1=(px + sx * 0.6, -4.4, 4.8),
            p2=(px + sx * 0.6, -4.4, 3.2), p3=(px, -3.9, 2.0),
            radius=0.065, strands=2, n_clamps=3,
        )
        t3.add_fresnel_strobe_beacon(a, center=(sx * 16.2, -6.2, 35.4), radius=0.18, height=0.38, emitter_mat="emi_red")
    t3.add_rivet_seam_strip(a, p0=(-11.5, +17.4, 1.2), p1=(+11.5, +17.4, 1.2), width=0.16, pitch=0.65, up=(0.0, 1.0, 0.0))
    t3.add_angled_louver_vent_grille(a, center=(0.0, +17.45, 6.4), width=5.6, height=2.2, depth=0.22, blade_count=8, rot=(0.0, 0.0, math.pi))


# ===========================================================================
# MODULE 2: `rf3_smelter_bastion_96m`
# Massive 96m x 48m x 36m brutalist monolithic sloped smelter furnace citadel!
# ===========================================================================
def _carve_boxes_from_bmesh(
    bm: bmesh.types.BMesh,
    boxes: list[tuple[tuple[float, float, float], tuple[float, float, float]]],
    cut_mat_idx: int,
) -> None:
    """Track M3: Exact-Boolean hollows interior cavities & doorway portals out of a structural BMesh
    while preserving 100% of exterior faces, slopes, and Track M1 greeble detail."""
    if not boxes or len(bm.verts) == 0:
        return
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    m_tgt = bpy.data.meshes.new("_tmp_rf3_carve_tgt")
    bm.to_mesh(m_tgt)
    o_tgt = bpy.data.objects.new("_tmp_rf3_carve_tgt", m_tgt)
    bpy.context.scene.collection.objects.link(o_tgt)

    max_mi = max([int(cut_mat_idx)] + [int(p.material_index) for p in m_tgt.polygons] + [0])
    dummy_mats = [bpy.data.materials.new(f"_tmp_rf3_cmat_{i}") for i in range(max_mi + 1)]
    for dm in dummy_mats:
        m_tgt.materials.append(dm)

    bm_cut = bmesh.new()
    for (x0, y0, z0), (x1, y1, z1) in boxes:
        cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
        sx, sy, sz = max(0.05, abs(x1 - x0)), max(0.05, abs(y1 - y0)), max(0.05, abs(z1 - z0))
        mat_m = Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        bmesh.ops.create_cube(bm_cut, size=1.0, matrix=mat_m)
    bmesh.ops.recalc_face_normals(bm_cut, faces=list(bm_cut.faces))
    for f in bm_cut.faces:
        f.material_index = int(cut_mat_idx)

    m_cut = bpy.data.meshes.new("_tmp_rf3_carve_cut")
    bm_cut.to_mesh(m_cut)
    bm_cut.free()
    for dm in dummy_mats:
        m_cut.materials.append(dm)
    o_cut = bpy.data.objects.new("_tmp_rf3_carve_cut", m_cut)
    bpy.context.scene.collection.objects.link(o_cut)

    mod = o_tgt.modifiers.new("M3CarveHollow", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.use_self = True
    mod.use_hole_tolerant = True
    mod.object = o_cut

    dg = bpy.context.evaluated_depsgraph_get()
    eval_obj = o_tgt.evaluated_get(dg)
    eval_mesh = bpy.data.meshes.new_from_object(eval_obj)

    bm.clear()
    bm.from_mesh(eval_mesh)

    bpy.data.objects.remove(o_tgt, do_unlink=True)
    bpy.data.objects.remove(o_cut, do_unlink=True)
    bpy.data.meshes.remove(m_tgt)
    bpy.data.meshes.remove(m_cut)
    bpy.data.meshes.remove(eval_mesh)
    for dm in dummy_mats:
        bpy.data.materials.remove(dm)


def build_rf3_smelter_bastion_96m(b: RefineryBuilder) -> None:
    # 1. Left & Right Monumental Sweeping Battered Concrete & Gunmetal Citadel Wings (80% huge unbroken planes!)
    # Carved cleanly around a colossal 26m-wide x 16m-tall central arched cargo drive-through bay!
    for sx in (-1.0, 1.0):
        w0 = [(sx * 13.0, -24.0), (sx * 48.0, -20.0), (sx * 48.0, 22.0), (sx * 42.0, 24.0), (sx * 13.0, 24.0)]
        w1 = [(sx * 13.5, -20.0), (sx * 44.0, -16.5), (sx * 44.0, 19.0), (sx * 39.0, 21.0), (sx * 13.5, 21.0)]
        w2 = [(sx * 14.0, -17.0), (sx * 41.0, -14.0), (sx * 41.0, 16.5), (sx * 36.0, 18.5), (sx * 14.0, 18.5)]
        if sx < 0:
            w0, w1, w2 = list(reversed(w0)), list(reversed(w1)), list(reversed(w2))
        b.tapered_prism(w0, w1, 0.0, 22.0, mat="rf3_concrete_monolith", bucket="mega")
        b.tapered_prism(w1, w2, 22.0, 34.0, mat="rf3_gunmetal_plate", bucket="mega")
        # Crisp horizontal concrete-to-steel structural belt course along the 96m smelter glacis!
        b.tapered_prism([(x * 1.01, y * 1.01) for x, y in w1], [(x * 1.01, y * 1.01) for x, y in w1],
                        21.2, 22.8, mat="rf3_steel_weathered", bucket="monolith")
        # Bold overhanging beveled armored roof parapet brow
        b.tapered_prism(w2, [(x * 1.02, y * 1.03) for x, y in w2], 32.5, 36.2, mat="rf3_steel_weathered", bucket="mega")

        # 3 Massive Spaced Sloped Buttress Pilasters along the front & rear glacis (grand monumental rhythm!)
        for bx in (18.0, 30.0, 42.0):
            b.beam((sx * bx, -24.2, 0.0), (sx * (bx - 1.5), -17.8, 35.5), 2.4, 3.2, "rf3_gunmetal_plate", bucket="monolith")
            b.beam((sx * bx, +24.2, 0.0), (sx * (bx - 1.5), +18.2, 35.5), 2.4, 3.2, "rf3_gunmetal_plate", bucket="monolith")

        # Deeply Recessed Glowing Molten Slag-Vent Louver Canyon along Upper Furnace Tier (Z = 21..29m)!
        b.chamfer_box((sx * 29.5, -19.2, 25.0), (24.0, 2.2, 7.6), cut=0.45, mat="mk_steel_dark", bucket="monolith")
        b.box((sx * 29.5, -18.8, 25.0), (22.0, 0.45, 6.2), "rf3_molten_core", bucket="raw")
        # 6 heavy angled steel thermal blast louvers across the glowing furnace throat!
        for li in range(6):
            lz = 22.2 + li * 1.12
            b.box((sx * 29.5, -19.65, lz), (22.6, 1.35, 0.24), "rf3_gunmetal_plate", bucket="struct",
                  rot=(math.radians(24.0), 0.0, 0.0))

        # Concentrated Heavy Flanged Slurry/Coolant Manifold Pipes running along Lower Base Plinth (Z = 3..9m)!
        for pz, pr, pm in ((4.2, 0.72, "rf3_iron_oxide"), (6.4, 0.58, "rf3_steel_weathered"), (8.2, 0.46, "rf3_crane_orange")):
            b.tube((sx * 16.0, -23.8, pz), (sx * 45.0, -20.6, pz), pr, pm, segs=18, bucket="smooth")
            for fx in (20.0, 28.0, 36.0, 43.0):
                ty = -23.8 + (fx - 16.0) / 29.0 * 3.2
                b.flange_joint((sx * fx, ty, pz), (0.0, math.pi * 0.5, 0.0), pr, mat="rf3_gunmetal_plate", bolt_count=8)

        # Twin Rooftop Heavy Smelter Exhaust Stacks + 12-Blade Turbine Cowls (Z = 36..48m)!
        for ex in (23.0, 35.0):
            b.tapered_prism(_chamfer_rect(4.2, 4.2, 1.2), _chamfer_rect(3.2, 3.2, 0.9), 35.5, 44.5,
                            mat="rf3_gunmetal_plate", bucket="monolith", center=(sx * ex, 2.0, 0.0))
            b.ring((sx * ex, 2.0, 45.2), 3.4, 2.4, 1.6, "rf3_steel_weathered", segs=16, bucket="struct")
            b.cylinder((sx * ex, 2.0, 44.2), 2.35, 0.45, "rf3_molten_core", segs=18, bucket="raw")
            # 12 angled exhaust turbine impeller vanes
            for vi in range(12):
                va = vi * (2.0 * math.pi / 12.0)
                b.push_xform(Matrix.Translation(Vector((sx * ex, 2.0, 45.0))) @ Matrix.Rotation(va, 4, "Z"))
                b.box((1.35, 0.0, 0.0), (1.9, 0.34, 0.14), "rf3_gunmetal_plate", bucket="mech", rot=(0.45, 0.0, 0.0))
                b.pop_xform()

        # Track M1: Dress blank sloped outer +/-X smelter flanks (lower concrete Z=0..22 & upper steel Z=22..33.5)!
        gdl.dress_blank_wall_quad(
            b,
            (sx * 48.0, -19.2, 0.4), (sx * 48.0, +21.2, 0.4),
            (sx * 44.0, +18.2, 21.6), (sx * 44.0, -15.8, 21.6),
            outward_hint=(sx, 0.0, 0.0),
            pal=gdl.REFINERY_V3_PAL,
            add_buttresses=True, add_louvers=True, add_pipes=True,
            add_catwalk=True, add_ladder=True, add_hatch=True, add_floods=True,
            glow_louvers=True, bay_width_target=12.5,
        )
        gdl.dress_blank_wall_quad(
            b,
            (sx * 44.0, -15.8, 22.8), (sx * 44.0, +18.2, 22.8),
            (sx * 41.0, +15.8, 33.4), (sx * 41.0, -13.4, 33.4),
            outward_hint=(sx, 0.0, 0.0),
            pal=gdl.REFINERY_V3_PAL,
            add_buttresses=True, add_louvers=True, add_pipes=False,
            add_catwalk=False, add_ladder=False, add_hatch=False, add_floods=True,
            glow_louvers=True, bay_width_target=11.0,
        )
        # Dress blank rear (+Y) wing bays between pilasters (X=19.8..28.4 and X=31.6..40.2)!
        for rx0, rx1, has_cat in ((19.8, 28.4, True), (31.6, 39.8, False)):
            gdl.dress_blank_wall_quad(
                b,
                (sx * rx0, +24.0, 0.5), (sx * rx1, +24.0, 0.5),
                (sx * (rx1 - 1.2), +21.0, 21.2), (sx * (rx0 - 0.8), +21.0, 21.2),
                outward_hint=(0.0, 1.0, 0.0),
                pal=gdl.REFINERY_V3_PAL,
                add_buttresses=False, add_louvers=True, add_pipes=True,
                add_catwalk=has_cat, add_ladder=has_cat, add_hatch=has_cat, add_floods=True,
                glow_louvers=True, bay_width_target=9.0,
            )
            gdl.dress_blank_wall_quad(
                b,
                (sx * (rx0 - 0.8), +21.0, 22.8), (sx * (rx1 - 1.2), +21.0, 22.8),
                (sx * (rx1 - 2.2), +18.5, 33.2), (sx * (rx0 - 1.5), +18.5, 33.2),
                outward_hint=(0.0, 1.0, 0.0),
                pal=gdl.REFINERY_V3_PAL,
                add_buttresses=False, add_louvers=True, add_pipes=False,
                add_catwalk=False, add_ladder=False, add_hatch=False, add_floods=True,
                glow_louvers=False, bay_width_target=8.0,
            )
        # Rooftop pressurized flue pipe bridge linking the twin exhaust stacks + mechanical cooling cluster
        for py_r in (-0.8, +4.8):
            b.tube((sx * 23.0, py_r, 38.4), (sx * 35.0, py_r, 38.4), 0.58, "rf3_iron_oxide", segs=12, bucket="smooth")
        gdl.add_rooftop_mechanical_cluster(
            b, center=(sx * 29.0, -8.5, 36.1), width=12.0, depth=6.2, height=3.2, pal=gdl.REFINERY_V3_PAL,
        )

    # Track M4: Carve the COLOSSAL 36x24x16m Monumental Smelter Hall Cavern right through the heart of
    # `rf3_smelter_bastion_96m` + flanking West Assay Wing, East Fabrication/Substation Wing & 3-Story
    # North Industrial Elevator Shaft! Carves ONLY `b.buckets["mega"]` so 100% of Track M1's outer flanks,
    # rear bays, glowing molten vent louvers, pipes, buttresses & twin rooftop stacks remain untouched!
    _carve_boxes_from_bmesh(
        b.buckets["mega"],
        [
            # Colossal 36x24x16m Monumental Smelter Hall Cavern (`X:-18.3..+18.3, Y:-8.3..+16.3, Z:0..16.3m`)!
            ((-18.30, -8.30, -0.05), (+18.30, +16.30, 16.30)),
            # North-East 3-Story Heavy Industrial Elevator Shaft (`X:+2.7..+9.3, Y:+15.8..+22.3, Z:0..12.4m`)!
            ((+2.70, +15.80, -0.05), (+9.30, +22.30, 12.40)),
            # West Bastion Wing interior Assay Lab & corridor cavity (`X:-34.4..-17.8, Y:-1.4..+9.4, Z:0..4.5m`)
            ((-34.40, -1.40, -0.05), (-17.80, +9.40, 4.50)),
            # East Bastion Wing interior Workshop & Substation cavity (`X:+17.8..+34.4, Y:-2.5..+16.4, Z:0..4.5m`)
            ((+17.80, -2.50, -0.05), (+34.40, +16.40, 4.50)),
        ],
        RF3_SLOT_IDX["rf3_gunmetal_plate"],
    )

    # 2. Colossal Overhead Arched Armored Bridge Spanning the 26m Central Cargo Drive-Through Bay (Z = 16..36m)!
    arch_prof = [
        (-14.5, 13.0), (-13.0, 16.4), (13.0, 16.4), (14.5, 13.0),
        (14.5, 35.5), (-14.5, 35.5),
    ]
    b.extrude_poly(arch_prof, 44.0, axis="Y", center=(0.0, -1.0, 0.0), mat="rf3_gunmetal_plate", bucket="mega")
    # Protruding chamfered armored blast cowl over both bay mouths (-Y and +Y)
    for sy in (-1.0, 1.0):
        b.chamfer_box((0.0, sy * 22.8, 21.5), (30.5, 5.2, 9.8), cut=1.2, mat="rf3_steel_weathered", bucket="monolith")
        b.box((0.0, sy * 25.5, 17.2), (25.0, 0.42, 0.46), "mk_emissive_amber", bucket="raw")
        b.atlas_quad((0.0, sy * 25.52, 21.4), 12.0, 3.6, atlas="signage",
                     region="hangar_bay_01" if sy < 0 else "deep_core_bore",
                     facing="-Y" if sy < 0 else "+Y")
        # Hazard-striped portal jamb bumpers on both sides of the drive-through arch!
        for sx in (-12.8, 12.8):
            b.hazard_bumper((sx, sy * 23.6, 0.5), (sx, sy * 23.6, 13.2), radius=0.34, segments=11)

    # Overhead exposed internal structural arch ribs ONLY in front of the Smelter Hall mouth (Y=-18,-11m)
    # so the colossal 36x24x16m Smelter Hall cavern (`Y=-8..+16`) has ZERO blocking columns!
    for ry in (-18.0, -11.5):
        b.beam((-13.2, ry, 0.0), (-13.2, ry, 14.5), 1.2, 1.4, "rf3_steel_weathered", bucket="struct")
        b.beam((+13.2, ry, 0.0), (+13.2, ry, 14.5), 1.2, 1.4, "rf3_steel_weathered", bucket="struct")
        b.truss_span((-13.0, ry, 15.2), (+13.0, ry, 15.2), 1.2, 1.6, bays=6, chord_r=0.14, brace_r=0.09, mat="rf3_gunmetal_plate")
        b.box((0.0, ry, 14.2), (16.0, 0.65, 0.25), "mk_emissive_warm", bucket="raw")

    # Central elevated armored Smelter Supervision Bridge Blister above the bay (Z = 27..35m — ZERO glass!)
    b.chamfer_box((0.0, -21.5, 30.8), (22.0, 6.2, 7.2), cut=0.95, mat="rf3_gunmetal_plate", bucket="monolith")
    b.box((0.0, -24.62, 30.8), (18.4, 0.35, 3.6), "rf3_armored_viewport", bucket="raw")
    b.box((0.0, -24.70, 32.35), (18.0, 0.24, 0.22), "mk_emissive_amber", bucket="raw")
    b.box((0.0, -24.70, 31.35), (18.6, 0.42, 0.22), "rf3_steel_weathered", bucket="struct")
    for mx in (-7.2, -3.6, 0.0, 3.6, 7.2):
        b.box((mx, -24.72, 30.8), (0.38, 0.55, 4.2), "mk_steel_dark", bucket="struct")
    # Concentrated `industrial_heavy` micro-detail at dock flanks & supervision roof!
    b.include_part(mkv.build_comms_industrial_heavy, loc=(9.0, -20.5, 35.4), rot_deg=(0.0, 0.0, -22.0), scale=1.55)
    b.include_part(mk.build_mk_turbine_exhaust_unit, loc=(-9.0, -20.5, 36.2), rot_deg=(-90.0, 0.0, 0.0), scale=1.45)
    b.include_part(mk.build_mk_radiator_fin_bank, loc=(28.0, -21.6, 10.5), scale=1.45)
    b.include_part(mk.build_mk_radiator_fin_bank, loc=(-28.0, -21.6, 10.5), scale=1.45)

    # Wave 5A Tier-3 Eye-Level Drive-Through Bay Surround, Slurry Valves, Control Terminals & Threshold Grates
    # Keeps central X∈[-12.5,+12.5] drive-through bay & carved Smelter Hall cavern 100% UNOBSTRUCTED!
    a = t3.Tier3Adapter(b, palette=RF3_TIER3_PALETTE)
    for sy_b in (-1.0, 1.0):
        rot_b = (0.0, 0.0, 0.0 if sy_b < 0 else math.pi)
        t3.add_sliding_door_track_and_seal(a, center=(0.0, sy_b * 23.0, 16.2), length=25.6, track_w=0.34, track_h=0.18, is_overhead=True, rot=rot_b)
        for gx in (-7.2, 0.0, +7.2):
            t3.add_grated_trench_frame(a, center=(gx, sy_b * 22.8, 0.02), length=5.4, width=0.68, depth=0.055, bar_pitch=0.09)
        for sx_b in (-1.0, 1.0):
            t3.add_fresnel_strobe_beacon(a, center=(sx_b * 13.4, sy_b * 23.8, 13.6), radius=0.16, height=0.36, emitter_mat="emi_amber")
            t3.add_gusset_bracket_rib(a, center=(sx_b * 13.2, sy_b * 22.8, 15.6), length=1.15, height=0.95, thick=0.10, rot=(0.0, 0.0, 0.0 if sx_b < 0 else math.pi))
    for sx_w in (-1.0, 1.0):
        # Eye-level smelter bay access terminals, telemetry MFDs & switchgear on flanking wings (X=±15.5..±24, Y=-23.4)
        t3.add_keypad_access_terminal(a, center=(sx_w * 15.2, -23.65, 1.52), width=0.26, height=0.38, depth=0.08)
        t3.add_recessed_mfd_bezel_screen(a, center=(sx_w * 16.8, -23.65, 1.85), width=1.05, height=0.68, tile="ore_refinery")
        t3.add_industrial_toggle_breaker_panel(a, center=(sx_w * 20.6, -23.45, 1.58), width=0.54, height=0.38, depth=0.065)
        t3.add_cable_gland_junction_box(a, center=(sx_w * 20.6, -23.45, 0.94), width=0.42, height=0.30, depth=0.13)
        t3.add_angled_louver_vent_grille(a, center=(sx_w * 24.4, -22.95, 2.35), width=2.8, height=1.45, depth=0.18, blade_count=7)
        t3.add_cooling_fin_heatsink_block(a, center=(sx_w * 34.0, -21.85, 2.25), width=1.85, depth=0.26, height=0.92, fin_count=16)
        t3.add_flanged_pipe_elbow_manifold(a, center=(sx_w * 16.5, -23.85, 4.2), pipe_r=0.22, bend_r=0.48)
        t3.add_rotary_handwheel_valve(a, center=(sx_w * 22.0, -23.75, 4.2), radius=0.32, rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_braided_hose_loom(
            a, p0=(sx_w * 18.8, -23.8, 3.8), p1=(sx_w * 20.0, -24.1, 3.2),
            p2=(sx_w * 21.4, -24.1, 2.4), p3=(sx_w * 22.6, -23.6, 1.8),
            radius=0.055, strands=2, n_clamps=3,
        )
        t3.add_recessed_hex_bolt_plate(a, center=(sx_w * 18.0, -24.35, 1.85), width=0.78, height=0.52, thick=0.036, rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_angled_louver_vent_grille(a, center=(sx_w * 7.2, -24.68, 33.4), width=3.4, height=0.95, depth=0.16, blade_count=5)


# ===========================================================================
# MODULE 3: `rf3_straddle_gantry_crane_42m`
# Towering 42m sweeping A-frame intermodal cargo straddle crane spanning 36m!
# ===========================================================================
def build_rf3_straddle_gantry_crane_42m(b: RefineryBuilder) -> None:
    # Span X = -18..+18m (clear inside width ~32.5m), Depth Y = -11..+11m, Height Z = 0..42m!
    # 1. Ground-Level Twin Heavy Articulated Rail Sill Bogies + 8 Forged Steel Rail Wheels + Hazard Bumpers!
    for sx in (-1.0, 1.0):
        lx = sx * 18.2
        # Heavy rail sill box girder (Y = -12..+12m, Z = 1.4..3.2m)
        b.chamfer_box((lx, 0.0, 2.4), (3.2, 24.4, 2.2), cut=0.35, mat="rf3_gunmetal_plate", bucket="monolith")
        # 4 Bogie Wheel Trucks (8 wheels total per side)
        for wy in (-9.6, -4.4, +4.4, +9.6):
            b.chamfer_box((lx, wy, 1.05), (2.2, 3.4, 1.4), cut=0.22, mat="rf3_steel_weathered", bucket="struct")
            for dw in (-0.88, +0.88):
                b.cylinder((lx, wy + dw, 0.62), 0.62, 0.68, "mk_steel_dark", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
                b.cylinder((lx, wy + dw, 0.62), 0.24, 1.05, "mk_chrome", segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        # Iconic yellow/black crash bumpers on both ends of each bogie sill!
        for sy in (-1.0, 1.0):
            b.hazard_bumper((lx - 1.45, sy * 12.6, 1.15), (lx + 1.45, sy * 12.6, 1.15), radius=0.18, segments=7)
            b.box((lx, sy * 12.3, 2.2), (1.4, 0.35, 0.45), "mk_emissive_amber", bucket="raw")

        # 2. Towering Sweeping Battered A-Frame Portal Legs climbing cleanly from Z=3m to Z=36.5m!
        for sy in (-1.0, 1.0):
            # Massive sloped vermilion-orange box-girder legs converging toward Y = +-3.6m at top!
            b.beam((lx, sy * 10.4, 3.2), (lx, sy * 3.8, 36.8), 2.1, 2.4, "rf3_crane_orange", bucket="monolith")
            # Exterior gunmetal reinforcing stiffener web plates along each leg
            b.beam((lx + sx * 1.08, sy * 10.4, 3.4), (lx + sx * 1.08, sy * 3.8, 36.6), 0.36, 1.4, "rf3_gunmetal_plate", bucket="struct")
            # Track M1: Bolted steel collar ribs, gusset fins, flange stiffeners & hydraulic conduit climbing each crane leg!
            gdl.dress_structural_beam_leg(
                b, (lx, sy * 10.4, 3.6), (lx, sy * 3.8, 36.2), 2.18, 2.48,
                n_collars=7, add_pipe=True, add_flange_ribs=True, pal=gdl.REFINERY_V3_PAL,
            )
            # Heavy hydraulic stabilizer jack bracing lower leg foot to bogie sill
            gdl.add_hydraulic_stabilizer(
                b, (lx, sy * 7.6, 3.2), (lx, sy * 9.0, 10.2),
                barrel_r=0.34, pal=gdl.REFINERY_V3_PAL,
            )
        # Mid-height portal A-frame tie-truss & bolted service platform (Z = 18.5m)
        b.truss_span((lx, -7.2, 18.5), (lx, +7.2, 18.5), 1.8, 2.2, bays=4, chord_r=0.18, brace_r=0.11, mat="rf3_gunmetal_plate")
        b.box((lx, 0.0, 19.75), (2.6, 13.5, 0.14), "mk_grate", bucket="fine")
        # Track M1: Diagonal steel K-bracing struts & safety handrails across lower & upper A-frame portal bays!
        for z_lo, z_hi, y_lo, y_hi in ((3.8, 17.8, 9.8, 7.2), (19.6, 35.4, 6.8, 4.0)):
            b.beam((lx, -y_lo, z_lo), (lx, 0.0, z_hi), 0.48, 0.56, "rf3_steel_weathered", bucket="struct")
            b.beam((lx, +y_lo, z_lo), (lx, 0.0, z_hi), 0.48, 0.56, "rf3_steel_weathered", bucket="struct")
            b.beam((lx, -y_hi, z_hi), (lx, 0.0, z_lo), 0.36, 0.42, "rf3_gunmetal_plate", bucket="mech")
            b.beam((lx, +y_hi, z_hi), (lx, 0.0, z_lo), 0.36, 0.42, "rf3_gunmetal_plate", bucket="mech")
        for s_rail in (-1.22, +1.22):
            b.tube((lx + s_rail, -6.5, 20.85), (lx + s_rail, +6.5, 20.85), 0.05, "rf3_hazard_yellow", segs=8, bucket="smooth")
            b.tube((lx + s_rail, -6.5, 20.30), (lx + s_rail, +6.5, 20.30), 0.036, "rf3_steel_weathered", segs=8, bucket="smooth")
        # Caged vertical steel access ladder + conduit spine climbing the right leg
        for lz in range(4, 35, 2):
            b.tube((lx + sx * 1.35, -7.8 + (lz - 4) * 0.12, lz), (lx + sx * 1.35, -7.8 + (lz - 4) * 0.12, lz + 1.8),
                   0.05, "rf3_hazard_yellow", segs=8, bucket="smooth")
            if lz % 4 == 0:
                b.ring((lx + sx * 1.65, -7.8 + (lz - 4) * 0.12, lz), 0.52, 0.46, 0.08, "rf3_steel_weathered", segs=12, bucket="fine")

        # Heavy diagonal upper knee haunch braces tying A-frame apex to the main overhead bridge!
        b.beam((lx, 0.0, 29.0), (lx - sx * 5.8, 0.0, 36.2), 1.35, 2.2, "rf3_gunmetal_plate", bucket="monolith")
        gdl.dress_structural_beam_leg(
            b, (lx, 0.0, 29.0), (lx - sx * 5.8, 0.0, 36.2), 1.4, 2.25,
            n_collars=3, add_pipe=False, add_flange_ribs=True, pal=gdl.REFINERY_V3_PAL,
        )

    # 3. Colossal 50m Cantilevered Twin Box-Girder Overhead Bridge (X = -25..+25m, Z = 35.8..41.8m)!
    for sy in (-3.6, +3.6):
        # Sweeping monumental main crane box girders with crisp beveled shoulders & vermilion livery
        b.chamfer_box((0.0, sy, 38.4), (50.0, 2.2, 4.2), cut=0.38, mat="rf3_crane_orange", bucket="monolith")
        b.chamfer_box((0.0, sy, 36.1), (50.4, 2.6, 0.65), cut=0.14, mat="rf3_gunmetal_plate", bucket="struct")
        b.chamfer_box((0.0, sy, 40.7), (49.6, 2.5, 0.55), cut=0.12, mat="rf3_gunmetal_plate", bucket="struct")
        # Crisp industrial girder stiffener ribs every 4m along the full 50m bridge!
        for rx in range(-22, 23, 4):
            b.box((rx, sy + (1.15 if sy > 0 else -1.15), 38.4), (0.34, 0.28, 3.8), "rf3_gunmetal_plate", bucket="struct")
        # Top bridge walkway grate + yellow safety handrail
        b.box((0.0, sy, 41.05), (48.0, 1.5, 0.10), "mk_grate", bucket="fine")
        b.tube((-24.0, sy + (0.85 if sy > 0 else -0.85), 42.1), (+24.0, sy + (0.85 if sy > 0 else -0.85), 42.1),
               0.06, "rf3_hazard_yellow", segs=8, bucket="smooth")

    # Upper transverse box-truss tie beams & rooftop cable festoon rail connecting the twin girders!
    for tx in (-22.0, -14.0, -6.0, 2.0, 10.0, 18.0, 22.0):
        b.truss_span((tx, -3.4, 40.8), (tx, +3.4, 40.8), 0.9, 1.2, bays=2, chord_r=0.11, brace_r=0.07, mat="rf3_steel_weathered")
    # Overhead machinery winch house perched on the eastern crown
    b.chamfer_box((15.5, 0.0, 42.4), (7.6, 6.4, 3.4), cut=0.45, mat="rf3_gunmetal_plate", bucket="monolith")
    b.atlas_quad((0.0, -4.74, 38.4), 10.5, 2.6, atlas="signage", region="mag_lock_deck", facing="-Y")
    b.atlas_quad((0.0, +4.74, 38.4), 10.5, 2.6, atlas="signage", region="mag_lock_deck", facing="+Y")

    # 4. Articulated Traveling Spreader Trolley Hoist + Glazed Operator Cab + Suspended Cargo Spreader!
    tx_trolley = -2.8
    # Rolling trolley chassis riding between the twin bridge girders (Z = 35.8..39.2m)
    b.chamfer_box((tx_trolley, 0.0, 37.8), (6.4, 6.8, 2.2), cut=0.32, mat="rf3_gunmetal_plate", bucket="struct")
    # Twin grooved cable hoist winch drums
    for dy in (-1.6, +1.6):
        b.cylinder((tx_trolley, dy, 38.4), 0.92, 3.6, "rf3_steel_weathered", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    # Suspended canted armored Operator Control Cab slung cleanly under the trolley (Z = 31.8..35.4m — ZERO glass!)
    b.chamfer_box((tx_trolley, -4.8, 33.8), (3.4, 4.4, 3.2), cut=0.35, mat="rf3_hazard_yellow", bucket="struct")
    b.box((tx_trolley, -6.4, 33.4), (2.7, 1.2, 2.0), "rf3_armored_viewport", bucket="raw", rot=(math.radians(16.0), 0.0, 0.0))
    for mx_c in (-0.95, 0.0, +0.95):
        b.box((tx_trolley + mx_c, -6.98, 33.4), (0.14, 0.22, 2.05), "rf3_gunmetal_plate", bucket="mech", rot=(math.radians(16.0), 0.0, 0.0))
    b.box((tx_trolley, -4.8, 32.15), (2.4, 2.4, 0.14), "rf3_armored_viewport", bucket="raw")
    # 8 taut steel hoist wire ropes dropping cleanly to the heavy intermodal spreader beam at Z = 22.5m!
    z_spread = 22.8
    for cx in (-2.4, +2.4):
        for cy in (-1.5, +1.5):
            b.tube((tx_trolley + cx, cy, 36.8), (tx_trolley + cx, cy, z_spread + 1.2), 0.055, "mk_chrome", segs=8, bucket="smooth")
    # Heavy articulated telescopic ISO container spreader frame w/ twist-lock corner flippers!
    b.chamfer_box((tx_trolley, 0.0, z_spread + 0.65), (9.6, 3.6, 1.25), cut=0.22, mat="rf3_hazard_yellow", bucket="struct")
    b.chamfer_box((tx_trolley, 0.0, z_spread + 1.45), (5.8, 2.8, 0.95), cut=0.18, mat="rf3_gunmetal_plate", bucket="struct")
    for cx in (-4.4, +4.4):
        for cy in (-1.6, +1.6):
            b.chamfer_box((tx_trolley + cx, cy, z_spread - 0.15), (0.65, 0.55, 0.95), cut=0.08, mat="rf3_gunmetal_plate", bucket="mech")
    # High-bay under-bridge work floodlights illuminating the container lanes below!
    for fx in (-14.0, -5.0, +5.0, +14.0):
        b.box((fx, -3.6, 35.65), (2.4, 0.75, 0.24), "mk_emissive_warm", bucket="raw")
        b.box((fx, +3.6, 35.65), (2.4, 0.75, 0.24), "mk_emissive_warm", bucket="raw")
    # Embedded `industrial_heavy` crane hardware: switchgear power boxes, Smelter Flood & trolley hoist!
    for sx in (-1.0, 1.0):
        b.include_part(mk.build_mk_switchgear_box, loc=(sx * 18.2, -2.0, 3.5), rot_deg=(0.0, 0.0, -90.0 * sx), scale=1.25)
    b.include_part(mk.build_mk_gantry_trolley_hoist, loc=(tx_trolley, 0.0, 36.2), scale=1.65)
    b.include_part(mkv.build_floodlight_industrial_heavy, loc=(16.8, -5.8, 19.8), rot_deg=(0.0, 0.0, -90.0), scale=1.25)

    # Wave 5A Tier-3 Eye-Level Bogie Hydraulic Pistons, Drive-Motor Cooling, Gussets & Safety Beacons
    a = t3.Tier3Adapter(b, palette=RF3_TIER3_PALETTE)
    for sx in (-1.0, 1.0):
        lx = sx * 18.2
        rot_out = (0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5)
        t3.add_cooling_fin_heatsink_block(a, center=(lx + sx * 1.62, 0.0, 2.35), width=2.1, depth=0.24, height=0.88, fin_count=16, rot=rot_out)
        t3.add_industrial_toggle_breaker_panel(a, center=(lx + sx * 1.62, -3.2, 2.25), width=0.56, height=0.40, depth=0.065, rot=rot_out)
        t3.add_cable_gland_junction_box(a, center=(lx + sx * 1.62, +3.2, 2.25), width=0.44, height=0.34, depth=0.14, rot=rot_out)
        t3.add_rivet_seam_strip(a, p0=(lx + sx * 1.62, -10.5, 3.15), p1=(lx + sx * 1.62, +10.5, 3.15), width=0.12, pitch=0.45, up=(sx, 0.0, 0.0))
        for sy_b in (-1.0, 1.0):
            t3.add_telescoping_hydraulic_piston(
                a, p0=(lx, sy_b * 7.0, 1.45), p1=(lx, sy_b * 8.4, 3.35),
                barrel_r=0.11, extend_frac=0.45, stages=2,
            )
            t3.add_recessed_hex_bolt_plate(a, center=(lx + sx * 1.62, sy_b * 8.8, 2.35), width=0.62, height=0.42, thick=0.03, rot=(math.pi * 0.5, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5))
            t3.add_gusset_bracket_rib(a, center=(lx, sy_b * 9.8, 3.55), length=0.85, height=0.75, thick=0.08, rot=(0.0, 0.0, math.pi * 0.5 if sy_b < 0 else -math.pi * 0.5))
            t3.add_fresnel_strobe_beacon(a, center=(lx, sy_b * 12.1, 3.55), radius=0.14, height=0.32, emitter_mat="emi_amber")
        t3.add_flanged_pipe_elbow_manifold(a, center=(lx - sx * 1.62, +4.2, 2.55), pipe_r=0.12, bend_r=0.28)
        t3.add_rotary_handwheel_valve(a, center=(lx - sx * 1.72, +4.8, 2.15), radius=0.20, rot=(0.0, -sx * math.pi * 0.5, 0.0))
        t3.add_braided_hose_loom(
            a, p0=(lx - sx * 1.60, +3.6, 2.5), p1=(lx - sx * 1.85, +4.2, 2.1),
            p2=(lx - sx * 1.85, +4.8, 1.7), p3=(lx - sx * 1.55, +5.2, 1.4),
            radius=0.042, strands=2, n_clamps=3,
        )
    t3.add_fresnel_strobe_beacon(a, center=(tx_trolley, -4.8, 35.42), radius=0.14, height=0.30, emitter_mat="emi_amber")


# ===========================================================================
# MODULE 4: `rf3_ore_conveyor_viaduct_48m`
# Monumental 48m enclosed armored ore-conveyor & triple-pipeline viaduct on Y-piers!
# ===========================================================================
def build_rf3_ore_conveyor_viaduct_48m(b: RefineryBuilder) -> None:
    # Span X = -24..+24m, Deck clearance Z = 18.0m, Enclosed armored gallery Z = 19.2..25.6m!
    # 1. Twin Monumental Sculpted Brutalist Concrete Y-Piers at X = -14.0m & +14.0m (Z = 0..18.5m)!
    for px in (-14.0, +14.0):
        # Tapered battered pier stem (Z = 0..11.0m)
        b.tapered_prism(_chamfer_rect(2.8, 4.4, 0.85), _chamfer_rect(2.2, 3.0, 0.65), 0.0, 11.2,
                        mat="rf3_concrete_monolith", bucket="mega", center=(px, 0.0, 0.0))
        # Sweeping Y-Pier forked haunch arms fanning outward in +/-Y from Z=10.5 to Z=18.2m!
        for sy in (-1.0, 1.0):
            arm_prof = [(0.0, 10.0), (sy * 2.2, 10.0), (sy * 5.6, 17.8), (sy * 5.6, 19.2), (sy * 2.8, 19.2), (0.0, 13.8)]
            b.extrude_poly(arm_prof, 3.4, axis="X", center=(px, 0.0, 0.0), mat="rf3_concrete_monolith", bucket="mega")
        # Heavy forged gunmetal saddle beam capping each Y-pier
        b.chamfer_box((px, 0.0, 18.6), (4.2, 11.8, 1.6), cut=0.32, mat="rf3_gunmetal_plate", bucket="monolith")
        # Vertical utility conduit riser + hazard bumper collar at pier foot
        b.hazard_bumper((px - 3.1, -4.6, 0.9), (px + 3.1, -4.6, 0.9), radius=0.16, segments=7)
        b.hazard_bumper((px - 3.1, +4.6, 0.9), (px + 3.1, +4.6, 0.9), radius=0.16, segments=7)

    # 2. Continuous 48m Deep Under-Deck Triangulated Steel Support Trusses (Z = 16.8..19.2m)!
    for sy in (-4.4, +4.4):
        b.truss_span((-24.0, sy, 18.2), (+24.0, sy, 18.2), 1.1, 2.2, bays=12, chord_r=0.15, brace_r=0.09, mat="rf3_steel_weathered")

    # 3. Sweeping 48m Enclosed Sloped Armored Hexagonal Ore-Conveyor Gallery Hood (80% bold planes!)
    hood_prof = [
        (-4.2, 19.3), (4.2, 19.3), (4.8, 21.0), (4.8, 23.8),
        (3.0, 25.8), (-3.0, 25.8), (-4.8, 23.8), (-4.8, 21.0),
    ]
    b.extrude_poly(hood_prof, 48.0, axis="X", center=(0.0, 0.0, 0.0), mat="rf3_gunmetal_plate", bucket="monolith")
    # Crisp armored structural expansion ribs every 6m wrapping cleanly around the conveyor carapace!
    rib_prof = [(x * 1.07, z + (0.28 if z > 22.0 else -0.15)) for x, z in hood_prof]
    for rx in (-21.0, -15.0, -9.0, -3.0, 3.0, 9.0, 15.0, 21.0):
        b.extrude_poly(rib_prof, 0.72, axis="X", center=(rx, 0.0, 0.0), mat="rf3_steel_weathered", bucket="struct")
    # Recessed horizontal armored inspection slit viewports & amber running guide lights along both flanks (ZERO glass!)
    for sy in (-1.0, 1.0):
        b.box((0.0, sy * 4.86, 22.4), (44.0, 0.18, 1.05), "rf3_armored_viewport", bucket="raw")
        for mx_v in range(-18, 19, 6):
            b.box((float(mx_v), sy * 4.92, 22.4), (0.28, 0.24, 1.12), "rf3_gunmetal_plate", bucket="mech")
        b.box((0.0, sy * 4.88, 20.6), (46.0, 0.16, 0.22), "mk_emissive_amber", bucket="raw")
    # Oxidized iron-red industrial rooftop ridge spine & dust-collector louver cowls
    b.chamfer_box((0.0, 0.0, 26.25), (47.4, 3.4, 0.95), cut=0.25, mat="rf3_iron_oxide", bucket="struct")

    # 4. Cantilevered Exterior Grate Inspection Catwalk + Yellow Handrail along -Y Flank (Z = 19.4m)!
    b.box((0.0, -5.65, 19.45), (47.6, 1.45, 0.12), "mk_grate", bucket="fine")
    b.tube((-23.8, -6.32, 20.55), (+23.8, -6.32, 20.55), 0.05, "rf3_hazard_yellow", segs=8, bucket="smooth")
    b.tube((-23.8, -6.32, 20.05), (+23.8, -6.32, 20.05), 0.04, "rf3_steel_weathered", segs=8, bucket="smooth")
    for sx in range(-22, 23, 4):
        b.tube((sx, -6.32, 19.45), (sx, -6.32, 20.58), 0.05, "rf3_gunmetal_plate", segs=8, bucket="smooth")
        b.beam((sx, -4.6, 18.0), (sx, -6.2, 19.4), 0.18, 0.22, "rf3_gunmetal_plate", bucket="mech")

    # 5. Triple Massive 1.1m-Diameter High-Pressure Slurry/Fuel Pipelines Slung Cleanly Beneath Deck!
    pipe_specs = [
        (-2.2, 16.4, 0.62, "rf3_iron_oxide"),
        ( 0.0, 16.2, 0.72, "rf3_steel_weathered"),
        (+2.2, 16.4, 0.56, "rf3_crane_orange"),
    ]
    for py, pz, pr, pm in pipe_specs:
        b.tube((-24.0, py, pz), (+24.0, py, pz), pr, pm, segs=20, bucket="smooth")
        for fx in (-20.0, -12.0, -4.0, 4.0, 12.0, 20.0):
            b.flange_joint((fx, py, pz), (0.0, math.pi * 0.5, 0.0), pr, mat="rf3_gunmetal_plate", bolt_count=8)
            # Steel suspension hanger saddle straps up to the deck girder
            b.beam((fx, py, pz + pr), (fx, py, 18.8), 0.20, 0.24, "rf3_gunmetal_plate", bucket="mech")
    # Valve inspection cluster near center span + embedded `industrial_heavy` Smelter Flood & switchgear!
    b.handwheel_valve((-4.0, -2.95, 16.4), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.38, mat="mk_accent_red")
    b.pressure_gauge((-3.2, -2.92, 16.6), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.18, glow_mat="mk_emissive_amber")
    b.include_part(mkv.build_floodlight_industrial_heavy, loc=(-14.0, -5.8, 17.6), rot_deg=(0.0, 180.0, 0.0), scale=1.15)
    b.include_part(mk.build_mk_switchgear_box, loc=(14.0, -4.4, 0.0), scale=1.25)
    b.include_part(mk.build_mk_pipe_bundle_4m, loc=(0.0, -5.2, 20.6), scale=1.25)

    # Wave 5A Tier-3 Eye-Level Y-Pier Substation Controls, Anchor Plates, Slurry Valves & Catwalk Hardware
    a = t3.Tier3Adapter(b, palette=RF3_TIER3_PALETTE)
    for px in (-14.0, +14.0):
        for sy_p in (-1.0, 1.0):
            rot_y = (0.0, 0.0, 0.0 if sy_p < 0 else math.pi)
            t3.add_recessed_hex_bolt_plate(a, center=(px, sy_p * 4.25, 2.2), width=0.66, height=0.46, thick=0.032, rot=(math.pi * 0.5, 0.0, 0.0 if sy_p < 0 else math.pi))
            t3.add_angled_louver_vent_grille(a, center=(px, sy_p * 3.85, 5.2), width=2.2, height=1.25, depth=0.16, blade_count=6, rot=rot_y)
            t3.add_gusset_bracket_rib(a, center=(px, sy_p * 4.6, 17.65), length=0.82, height=0.72, thick=0.08, rot=(0.0, 0.0, math.pi * 0.5 if sy_p > 0 else -math.pi * 0.5))
        t3.add_industrial_toggle_breaker_panel(a, center=(px - 2.65, 0.0, 1.62), width=0.52, height=0.38, depth=0.065, rot=(0.0, 0.0, -math.pi * 0.5))
        t3.add_cable_gland_junction_box(a, center=(px - 2.65, 0.0, 0.98), width=0.40, height=0.30, depth=0.13, rot=(0.0, 0.0, -math.pi * 0.5))
        t3.add_cooling_fin_heatsink_block(a, center=(px + 2.65, 0.0, 2.15), width=1.45, depth=0.24, height=0.78, fin_count=14, rot=(0.0, 0.0, math.pi * 0.5))
        t3.add_flanged_pipe_elbow_manifold(a, center=(px + 2.65, -2.4, 2.85), pipe_r=0.15, bend_r=0.34, rot=(0.0, 0.0, math.pi * 0.5))
        t3.add_rotary_handwheel_valve(a, center=(px + 2.82, -2.4, 2.15), radius=0.22, rot=(0.0, math.pi * 0.5, 0.0))
        t3.add_rivet_seam_strip(a, p0=(px + 2.65, -3.4, 0.5), p1=(px + 2.18, -2.5, 10.6), width=0.11, pitch=0.44, up=(1.0, 0.0, 0.0))
        t3.add_fresnel_strobe_beacon(a, center=(px, -6.32, 20.62), radius=0.12, height=0.26, emitter_mat="emi_amber")
    t3.add_keypad_access_terminal(a, center=(-14.0, -4.32, 1.52), width=0.24, height=0.36, depth=0.075)
    t3.add_braided_hose_loom(
        a, p0=(-14.0, -4.2, 3.2), p1=(-12.8, -4.4, 3.6), p2=(-11.6, -4.4, 2.6), p3=(-11.2, -3.6, 1.6),
        radius=0.045, strands=2, n_clamps=3,
    )


# ===========================================================================
# MODULE 5: `rf3_plasma_bore_headframe_56m`
# Dramatic 56m deep-core plasma-bore derrick straddling a glowing mining shaft!
# ===========================================================================
def build_rf3_plasma_bore_headframe_56m(b: RefineryBuilder) -> None:
    # 1. Massive Octagonal Brutalist Concrete Shaft Collar Ring (R = 13.5m, glowing shaft core R = 6.2m!)
    b.ring((0.0, 0.0, 2.2), 14.2, 6.2, 4.4, "rf3_concrete_monolith", segs=8, bucket="mega", rot=(0.0, 0.0, math.pi / 8.0))
    b.ring((0.0, 0.0, 4.55), 13.4, 6.0, 0.55, "rf3_gunmetal_plate", segs=8, bucket="monolith", rot=(0.0, 0.0, math.pi / 8.0))
    # Glowing molten deep-core bore pit mouth inside the collar!
    b.cylinder((0.0, 0.0, 0.35), 6.1, 0.55, "rf3_molten_core", segs=24, bucket="raw")
    b.ring((0.0, 0.0, 4.3), 6.45, 5.95, 0.45, "rf3_hazard_yellow", segs=16, bucket="struct")

    # 2. Four Colossal Inward-Swept Battered Monolith Anchor Legs converging from R=18m (Z=0) to R=7m (Z=34m)!
    for i in range(4):
        ang = math.radians(45.0 + i * 90.0)
        b.push_xform(Matrix.Rotation(ang, 4, "Z"))
        # Massive brutalist concrete foot shoe plunging cleanly into ground
        b.tapered_prism(_chamfer_rect(3.4, 4.2, 0.9), _chamfer_rect(2.6, 3.2, 0.7), 0.0, 7.5,
                        mat="rf3_concrete_monolith", bucket="mega", center=(0.0, -17.5, 0.0))
        # Sweeping forged-gunmetal + weathered-steel battered derrick leg rising to Z = 34.5m!
        b.beam((0.0, -17.0, 6.8), (0.0, -6.8, 34.8), 2.6, 3.0, "rf3_gunmetal_plate", bucket="monolith")
        b.beam((0.0, -18.2, 6.8), (0.0, -8.0, 34.8), 1.1, 0.85, "rf3_crane_orange", bucket="struct")
        # Track M1: Riveted exoskeleton collars, gussets & twin hydraulic base stabilizers on all 4 derrick legs!
        gdl.dress_structural_beam_leg(
            b, (0.0, -17.0, 7.2), (0.0, -6.8, 34.2), 2.68, 3.08,
            n_collars=7, add_pipe=True, add_flange_ribs=True, pal=gdl.REFINERY_V3_PAL,
        )
        for sx_h in (-1.55, +1.55):
            gdl.add_hydraulic_stabilizer(
                b, (sx_h, -19.8, 1.8), (sx_h * 0.85, -14.8, 12.6),
                barrel_r=0.38, pal=gdl.REFINERY_V3_PAL,
            )
        # Horizontal tie strut connecting leg to shaft collar + pressurized coolant pipe climbing the leg!
        b.beam((0.0, -15.5, 4.2), (0.0, -12.0, 4.2), 1.6, 1.4, "rf3_steel_weathered", bucket="struct")
        b.tube((1.65, -16.8, 4.0), (1.45, -7.2, 34.0), 0.44, "rf3_iron_oxide", segs=14, bucket="smooth")
        b.pop_xform()

    # 3. Elevated Crown Hoist Deck (Z = 33.5..38.5m) + Twin Heavy Hoist Drums + Wrap-Around Catwalk!
    b.tapered_prism(_oct_pts(9.6), _oct_pts(8.4), 33.2, 38.2, mat="rf3_gunmetal_plate", bucket="mega")
    b.catwalk_ring(34.2, 8.6, 11.6, segs=8, rail_h=1.2)
    b.catwalk_ring(19.5, 11.4, 14.2, segs=8, rail_h=1.2)
    # Perimeter horizontal truss ring + Track M1 diagonal steel X-bracing between the 4 derrick legs!
    for i in range(4):
        a0 = math.radians(45.0 + i * 90.0)
        a1 = math.radians(45.0 + (i + 1) * 90.0)
        r_mid = 12.2
        b.truss_span((math.cos(a0) * r_mid, math.sin(a0) * r_mid, 19.2),
                     (math.cos(a1) * r_mid, math.sin(a1) * r_mid, 19.2),
                     1.2, 1.8, bays=4, chord_r=0.14, brace_r=0.09, mat="rf3_steel_weathered")
        # Diagonal X-bracing connecting leg-to-leg above & below the mid catwalk!
        for r_lo, z_lo, r_hi, z_hi in ((16.2, 7.6, 12.2, 19.0), (12.0, 20.2, 7.6, 33.4)):
            p00 = (math.cos(a0) * r_lo, math.sin(a0) * r_lo, z_lo)
            p10 = (math.cos(a1) * r_lo, math.sin(a1) * r_lo, z_lo)
            p01 = (math.cos(a0) * r_hi, math.sin(a0) * r_hi, z_hi)
            p11 = (math.cos(a1) * r_hi, math.sin(a1) * r_hi, z_hi)
            b.beam(p00, p11, 0.42, 0.42, "rf3_steel_weathered", bucket="struct")
            b.beam(p10, p01, 0.42, 0.42, "rf3_steel_weathered", bucket="struct")
        # Crown drum recessed exhaust louvers on cardinal faces (Z=33.8..37.8m)
        ac = math.radians(i * 90.0)
        b.push_xform(Matrix.Rotation(ac, 4, "Z"))
        gdl.add_recessed_louver_bay(b, 4.6, 2.8, center=(0.0, -8.35, 35.8), depth=0.65, slats=4,
                                    glow_mat="mk_emissive_amber", pal=gdl.REFINERY_V3_PAL)
        b.pop_xform()
    # Vertical caged steel service ladders climbing collar (Z=4.6) -> mid deck (19.5) -> crown deck (34.2)
    b.push_xform(gdl.wall_frame_from_axis((0.0, -13.6, 12.2), facing="-Y", slope_deg=0.0))
    gdl.add_caged_ladder_run(b, height=15.0, center=(0.0, -0.35, 0.0), width=0.64, cage=True, pal=gdl.REFINERY_V3_PAL)
    b.pop_xform()
    b.push_xform(gdl.wall_frame_from_axis((0.0, -11.5, 27.0), facing="-Y", slope_deg=0.0))
    gdl.add_caged_ladder_run(b, height=14.6, center=(0.0, -0.35, 0.0), width=0.64, cage=True, pal=gdl.REFINERY_V3_PAL)
    b.pop_xform()

    # 4. Soaring Upper Plasma-Capacitor Mast & Radial Thermal Cooling Fin Banks (Z = 38..56.5m)!
    b.tapered_prism(_oct_pts(5.8), _oct_pts(3.4), 38.0, 52.0, mat="rf3_steel_weathered", bucket="monolith")
    b.tapered_prism(_oct_pts(3.8), _oct_pts(2.2), 52.0, 56.5, mat="rf3_gunmetal_plate", bucket="monolith")
    # 8 sweeping radial heat-rejection fin blades glowing with warm amber thermal cores!
    for i in range(8):
        ang = i * math.pi / 4.0
        b.push_xform(Matrix.Rotation(ang, 4, "Z"))
        b.chamfer_box((0.0, -5.6, 45.2), (0.62, 3.6, 11.4), cut=0.18, mat="rf3_gunmetal_plate", bucket="struct")
        b.box((0.0, -6.2, 45.2), (0.24, 1.8, 9.6), "rf3_molten_core", bucket="raw")
        b.pop_xform()
    # Twin rooftop telemetry/lightning spires + aviation red strobes at apex!
    for sx in (-1.4, +1.4):
        b.cylinder((sx, 0.0, 59.5), 0.16, 6.2, "rf3_steel_weathered", segs=10, bucket="smooth", r_top=0.06)
        b.sphere((sx, 0.0, 62.7), 0.24, "mk_emissive_red", u_segs=12, v_segs=8, bucket="raw")

    # 5. Suspended Central Multi-Ring Plasma-Emitter Column + Intense Vertical Bore Beam!
    # Armored emitter bell descending from crown (Z = 33.5 down to Z = 13.5m)
    b.cylinder((0.0, 0.0, 24.5), 2.4, 19.0, "rf3_gunmetal_plate", segs=20, bucket="smooth", r_top=3.2)
    for rz, rr in ((30.0, 4.4), (25.5, 4.0), (21.0, 3.6), (16.5, 3.3), (13.2, 2.9)):
        b.ring((0.0, 0.0, rz), rr, rr - 0.72, 1.05, "rf3_steel_weathered", segs=20, bucket="struct")
        b.ring((0.0, 0.0, rz), rr - 0.68, rr - 1.05, 0.55, "mk_emissive_amber", segs=20, bucket="raw")
    # Translucent glowing plasma-bore energy beam plunging cleanly into the glowing shaft pit!
    b.cylinder((0.0, 0.0, 7.2), 1.65, 13.8, "rf3_plasma_beam", segs=20, bucket="raw", r_top=1.95, cap_ends=False)
    b.cylinder((0.0, 0.0, 7.2), 0.72, 13.8, "rf3_molten_core", segs=16, bucket="raw", r_top=0.88, cap_ends=False)
    # Concentrated `industrial_heavy` bore-collar hardware: floodlight, switchgear & mid-deck valve balcony!
    b.include_part(mkv.build_floodlight_industrial_heavy, loc=(9.8, -5.2, 4.8), rot_deg=(0.0, 0.0, 60.0), scale=1.25)
    b.include_part(mk.build_mk_switchgear_box, loc=(-10.6, 2.2, 4.8), rot_deg=(0.0, 0.0, 90.0), scale=1.25)
    b.include_part(mk.build_mk_pipe_bundle_4m, loc=(0.0, -12.6, 5.8), scale=1.35)

    # Wave 6B Tier-3 Deep-Core Bore Collar Hardware, Coolant Valve Banks, Telemetry & Hydraulic Dampers
    # Keeps central glowing bore shaft (R < 6.0m) 100% open & stays strictly within baseline footprint (z >= 0.0)!
    a = t3.Tier3Adapter(b, palette=RF3_TIER3_PALETTE)
    for i in range(4):
        ang = math.radians(i * 90.0)
        ca, sa = math.cos(ang), math.sin(ang)
        t3.add_grated_trench_frame(a, center=(ca * 9.8, sa * 9.8, 4.84), length=3.4, width=0.62, depth=0.05, bar_pitch=0.085, rot=(0.0, 0.0, ang + math.pi * 0.5))
        t3.add_tie_down_d_ring_recess(a, center=(ca * 11.4, sa * 11.4, 4.84), size=0.42, depth=0.06, ring_r=0.14)
        t3.add_fresnel_strobe_beacon(a, center=(ca * 12.4, sa * 12.4, 4.92), radius=0.15, height=0.34, emitter_mat="emi_amber")
        t3.add_machined_anchor_flange(a, center=(ca * 7.8, sa * 7.8, 4.84), outer_r=0.82, inner_r=0.45, height=0.16, bolt_count=10)
        # Telescoping hydraulic stabilizer dampers bracing the suspended central plasma-emitter bell
        t3.add_telescoping_hydraulic_piston(
            a,
            p0=(ca * 6.8, sa * 6.8, 33.4), p1=(ca * 3.6, sa * 3.6, 26.8),
            barrel_r=0.22, extend_frac=0.58, stages=2,
        )
    for sx in (-1.0, 1.0):
        t3.add_flanged_pipe_elbow_manifold(a, center=(sx * 8.4, -7.8, 5.35), pipe_r=0.24, bend_r=0.52, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5))
        t3.add_rotary_handwheel_valve(a, center=(sx * 9.2, -8.2, 5.55), radius=0.28, rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_braided_hose_loom(
            a,
            p0=(sx * 8.2, -7.2, 5.4), p1=(sx * 7.6, -8.6, 5.2),
            p2=(sx * 6.8, -9.2, 5.0), p3=(sx * 5.8, -9.6, 4.9),
            radius=0.055, strands=2, n_clamps=3,
        )
        t3.add_cooling_fin_heatsink_block(a, center=(sx * 9.8, +6.6, 5.55), width=2.2, depth=0.30, height=1.1, fin_count=14)
        t3.add_recessed_hex_bolt_plate(a, center=(sx * 11.2, -11.2, 7.6), width=0.85, height=0.58, thick=0.036, rot=(math.pi * 0.5, 0.0, math.radians(45.0 * sx)))
        t3.add_fresnel_strobe_beacon(a, center=(sx * 10.6, -4.4, 20.75), radius=0.16, height=0.36, emitter_mat="emi_red")
    # Bore collar telemetry & safety cutoff control bay on -Y deck edge
    t3.add_recessed_mfd_bezel_screen(a, center=(-3.2, -12.6, 5.85), width=1.15, height=0.72, tile="ore_refinery")
    t3.add_industrial_toggle_breaker_panel(a, center=(-1.6, -12.6, 5.65), width=0.54, height=0.38, depth=0.065)
    t3.add_cable_gland_junction_box(a, center=(+1.8, -12.6, 5.45), width=0.42, height=0.30, depth=0.13)
    t3.add_keypad_access_terminal(a, center=(+3.1, -12.6, 5.65), width=0.24, height=0.36, depth=0.08)
    t3.add_angled_louver_vent_grille(a, center=(0.0, -8.55, 35.8), width=3.8, height=1.65, depth=0.18, blade_count=6)
    t3.add_gusset_bracket_rib(a, center=(0.0, -12.8, 3.8), length=1.1, height=0.85, thick=0.10, rot=(0.0, 0.0, math.pi * 0.5))


# ===========================================================================
# MODULE 6: `rf3_cryo_tank_monolith_32m`
# Twin 14m-diameter armored ribbed cryo-fuel spheres cradled in brutalist bastion!
# ===========================================================================
def build_rf3_cryo_tank_monolith_32m(b: RefineryBuilder) -> None:
    # Footprint ~36m x 22m, Peak Height ~28m (32m class refinery fuel farm!)
    # 1. Monumental Battered Concrete Containment Bund Wall & Saddle Plinth (Z = 0..7.2m)
    b.tapered_prism(_chamfer_rect(18.5, 11.2, 3.2), _chamfer_rect(16.8, 9.8, 2.8), 0.0, 5.2,
                    mat="rf3_concrete_monolith", bucket="mega")
    # Recessed dark steel bund basin top + perimeter hazard safety curb
    b.tapered_prism(_chamfer_rect(15.6, 8.6, 2.4), _chamfer_rect(15.6, 8.6, 2.4), 5.0, 5.4,
                    mat="rf3_asphalt_apron", bucket="struct")
    b.hazard_bumper((-14.5, -11.6, 1.2), (14.5, -11.6, 1.2), radius=0.22, segments=15)
    # Track M1: Dress all 4 battered concrete containment plinth walls with buttresses, louvers, drainage pipes & access ladder!
    for x0_f, x1_f in ((-14.8, -4.0), (+4.0, +14.8)):
        gdl.dress_blank_wall_quad(
            b,
            (x0_f, -11.2, 0.2), (x1_f, -11.2, 0.2),
            (x1_f * 0.92, -9.8, 5.0), (x0_f * 0.92, -9.8, 5.0),
            outward_hint=(0.0, -1.0, 0.0),
            pal=gdl.REFINERY_V3_PAL,
            add_buttresses=True, add_louvers=True, add_pipes=False,
            add_catwalk=False, add_ladder=False, add_hatch=False, add_floods=False,
            bay_width_target=5.5,
        )
    gdl.dress_blank_wall_quad(
        b,
        (-14.6, +11.2, 0.2), (+14.6, +11.2, 0.2),
        (+13.4, +9.8, 5.0), (-13.4, +9.8, 5.0),
        outward_hint=(0.0, 1.0, 0.0),
        pal=gdl.REFINERY_V3_PAL,
        add_buttresses=True, add_louvers=True, add_pipes=False,
        add_catwalk=False, add_ladder=False, add_hatch=True, add_floods=False,
        bay_width_target=7.5,
    )
    for sx_b in (-1.0, 1.0):
        gdl.dress_blank_wall_quad(
            b,
            (sx_b * 18.5, -7.6, 0.2), (sx_b * 18.5, +7.6, 0.2),
            (sx_b * 16.8, +6.6, 5.0), (sx_b * 16.8, -6.6, 5.0),
            outward_hint=(sx_b, 0.0, 0.0),
            pal=gdl.REFINERY_V3_PAL,
            add_buttresses=True, add_louvers=True, add_pipes=False,
            add_catwalk=False, add_ladder=False, add_hatch=False, add_floods=False,
            bay_width_target=7.5,
        )
        # Horizontal cryo-bund manifold pipe & valve along +/-X plinth skirts + caged ladder on -X
        M_ex, wx, _ = gdl.wall_frame_from_quad(
            (sx_b * 18.5, -7.2, 0.4), (sx_b * 18.5, +7.2, 0.4),
            (sx_b * 16.8, +6.2, 4.8), (sx_b * 16.8, -6.2, 4.8),
            outward_hint=(sx_b, 0.0, 0.0),
        )
        b.push_xform(M_ex)
        gdl.add_pipe_manifold_run(b, length=wx * 0.86, vertical=False, center=(0.0, -0.42, -0.7),
                                  n_pipes=2, pipe_r=0.18, spacing=0.52, add_valves=True, pal=gdl.REFINERY_V3_PAL)
        if sx_b < 0:
            gdl.add_caged_ladder_run(b, height=4.8, center=(-4.2, -0.45, 0.2), width=0.58, cage=False, pal=gdl.REFINERY_V3_PAL)
        b.pop_xform()

    # 2. Twin Massive 14m-Diameter Armored Ribbed Cryo-Fuel Spheres at X = -8.6m & +8.6m, Z = 13.4m!
    for sx in (-8.6, +8.6):
        R = 6.9
        cz = 13.4
        # Smooth high-resolution pressurized cryo sphere hull
        b.sphere((sx, 0.0, cz), R, "rf3_steel_weathered", u_segs=32, v_segs=20, bucket="smooth")
        # Heavy equatorial structural armor girdle + upper/lower polar pressure caps!
        b.ring((sx, 0.0, cz), R + 0.58, R - 0.12, 1.45, "rf3_gunmetal_plate", segs=28, bucket="monolith")
        b.ring((sx, 0.0, cz), R + 0.64, R + 0.44, 0.28, "rf3_hazard_yellow", segs=28, bucket="struct")
        b.cylinder((sx, 0.0, cz + R + 0.2), 2.4, 1.2, "rf3_gunmetal_plate", segs=20, bucket="struct", r_top=1.8)
        # 6 sculpted meridian exoskeleton stiffening ribs + 6 battered steel support columns plunging into bastion!
        for i in range(6):
            ang = i * math.pi / 3.0
            ca, sa = math.cos(ang), math.sin(ang)
            # Support leg column from Z=4.8 to equatorial girdle (Z=13.4)
            b.beam((sx + ca * (R + 0.55), sa * (R + 0.55), 4.6),
                   (sx + ca * (R + 0.22), sa * (R + 0.22), cz), 0.72, 0.72, "rf3_gunmetal_plate", bucket="struct")
            # Cross-bracing strut between legs
            ang2 = (i + 1) * math.pi / 3.0
            b.beam((sx + ca * (R + 0.45), sa * (R + 0.45), 6.2),
                   (sx + math.cos(ang2) * (R + 0.45), math.sin(ang2) * (R + 0.45), 11.4),
                   0.28, 0.28, "rf3_steel_weathered", bucket="mech")
            # Upper meridian rib curving over sphere shoulder
            pts_rib = [
                Vector((sx + ca * (R + 0.24) * math.cos(el), sa * (R + 0.24) * math.cos(el), cz + (R + 0.24) * math.sin(el)))
                for el in [math.radians(a) for a in (-20, 0, 20, 40, 60, 76)]
            ]
            b.sweep_polyline(pts_rib, radius=0.22, ring_segs=8, mat="rf3_gunmetal_plate", bucket="smooth")

    # 3. Elevated Overhead Inspection Catwalk Bridge Spanning Between Both Sphere Crowns (Z = 21.0m)!
    b.truss_span((-8.6, 0.0, 20.6), (+8.6, 0.0, 20.6), 2.2, 1.1, bays=6, chord_r=0.10, brace_r=0.06, mat="rf3_gunmetal_plate")
    b.box((0.0, 0.0, 21.25), (17.6, 2.1, 0.12), "mk_grate", bucket="fine")
    for sy in (-1.02, +1.02):
        b.tube((-8.6, sy, 22.35), (+8.6, sy, 22.35), 0.05, "rf3_hazard_yellow", segs=8, bucket="smooth")

    # 4. Heavy Manifold Piping, Twin Relief Flare Stacks (Z = 28m) & Shutoff Valve Tree on Front Apron!
    for sy in (-8.2, +8.2):
        b.tube((-14.0, sy, 6.8), (+14.0, sy, 6.8), 0.56, "rf3_crane_orange", segs=18, bucket="smooth")
        b.tube((-14.0, sy, 8.2), (+14.0, sy, 8.2), 0.44, "rf3_iron_oxide", segs=16, bucket="smooth")
        for fx in (-12.0, -6.0, 0.0, 6.0, 12.0):
            b.flange_joint((fx, sy, 6.8), (0.0, math.pi * 0.5, 0.0), 0.56, mat="rf3_gunmetal_plate", bolt_count=8)
            b.flange_joint((fx, sy, 8.2), (0.0, math.pi * 0.5, 0.0), 0.44, mat="rf3_gunmetal_plate", bolt_count=8)
    # Twin vertical pressure-relief vent stacks rising cleanly behind center to Z = 28.5m!
    for sx in (-1.8, +1.8):
        b.cylinder((sx, 7.6, 16.5), 0.68, 22.5, "rf3_gunmetal_plate", segs=18, bucket="smooth", r_top=0.52)
        b.ring((sx, 7.6, 27.6), 0.95, 0.50, 0.65, "rf3_steel_weathered", segs=16, bucket="struct")
        b.cylinder((sx, 7.6, 27.9), 0.48, 0.45, "mk_emissive_amber", segs=14, bucket="raw")
    # Front valve control cluster + industrial signage plate + embedded `industrial_heavy` manifold hardware!
    for vx in (-2.4, 0.0, +2.4):
        b.handwheel_valve((vx, -8.85, 6.8), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.42, mat="mk_accent_red")
        b.pressure_gauge((vx, -8.72, 8.2), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.18, glow_mat="mk_emissive_cyan")
    b.atlas_quad((0.0, -10.85, 2.8), 6.4, 2.0, atlas="signage", region="danger_high_voltage", facing="-Y")
    b.include_part(mk.build_mk_cryo_sphere_cluster, loc=(0.0, -7.0, 5.4), scale=1.35)
    b.include_part(mk.build_mk_pipe_bundle_4m, loc=(-8.6, -9.2, 6.4), scale=1.35)
    b.include_part(mk.build_mk_switchgear_box, loc=(14.8, 0.0, 5.4), rot_deg=(0.0, 0.0, -90.0), scale=1.20)

    # Wave 5A Tier-3 Eye-Level Bund Control Station, Cryo Valve Manifold, Sphere Anchor Flanges & Beacons
    a = t3.Tier3Adapter(b, palette=RF3_TIER3_PALETTE)
    t3.add_recessed_mfd_bezel_screen(a, center=(-4.2, -10.95, 1.72), width=1.02, height=0.64, tile="reactor_core")
    t3.add_industrial_toggle_breaker_panel(a, center=(-5.5, -10.95, 1.56), width=0.52, height=0.38, depth=0.065)
    t3.add_cable_gland_junction_box(a, center=(-5.5, -10.95, 0.94), width=0.40, height=0.30, depth=0.13)
    t3.add_keypad_access_terminal(a, center=(+4.2, -10.95, 1.48), width=0.24, height=0.36, depth=0.075)
    for sx_b in (-1.0, 1.0):
        t3.add_cooling_fin_heatsink_block(a, center=(sx_b * 10.2, -10.95, 2.15), width=1.75, depth=0.24, height=0.82, fin_count=14)
        t3.add_angled_louver_vent_grille(a, center=(sx_b * 13.6, -10.85, 2.85), width=2.2, height=1.25, depth=0.16, blade_count=6)
        t3.add_recessed_hex_bolt_plate(a, center=(sx_b * 7.2, -10.95, 1.15), width=0.62, height=0.42, thick=0.03, rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_rivet_seam_strip(a, p0=(sx_b * 14.8, -10.95, 0.4), p1=(sx_b * 13.6, -9.85, 4.9), width=0.11, pitch=0.38, up=(0.0, -1.0, 0.0))
        t3.add_fresnel_strobe_beacon(a, center=(sx_b * 15.2, -9.2, 5.42), radius=0.14, height=0.30, emitter_mat="emi_amber")
        t3.add_fresnel_strobe_beacon(a, center=(sx_b * 8.6, 0.0, 22.42), radius=0.14, height=0.30, emitter_mat="emi_cyan")
        # Sphere column base anchor flanges at bund deck Z=5.2m
        for ci in range(3):
            ca_f = math.cos(ci * 2.0 * math.pi / 3.0)
            sa_f = math.sin(ci * 2.0 * math.pi / 3.0)
            t3.add_machined_anchor_flange(a, center=(sx_b * 8.6 + ca_f * 7.4, sa_f * 7.4, 5.22), outer_r=0.58, inner_r=0.34, height=0.12, bolt_count=8)
    for vx in (-3.6, 0.0, +3.6):
        t3.add_flanged_pipe_elbow_manifold(a, center=(vx, -8.35, 6.8), pipe_r=0.18, bend_r=0.42)
        t3.add_rotary_handwheel_valve(a, center=(vx, -8.88, 5.95), radius=0.26, rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_braided_hose_loom(
        a, p0=(-2.4, -8.5, 6.6), p1=(-1.2, -9.2, 6.2), p2=(+1.2, -9.2, 6.2), p3=(+2.4, -8.5, 6.6),
        radius=0.055, strands=2, n_clamps=4,
    )


# ===========================================================================
# MODULE 7: `rf3_cargo_pad_apron_36m`
# Heavy-lift 36m cantilevered octagonal freighter landing deck (ZERO 'H'!)
# ===========================================================================
def _add_jet_deflector(b: RefineryBuilder) -> None:
    """One raked jet deflector, 5.4 x 3.3 m: a framed bank of vanes that throws the exhaust upwards.
    A single smooth plate here mirrored the sky and read as a blank white board beside every parked ship."""
    b.push_xform(Matrix.Translation(Vector((0.0, 0.6, 1.55))) @ Matrix.Rotation(math.radians(-26.0), 4, "X"))
    # Backing plate with stiffeners behind it, set deep so that the gaps between the vanes stay dark.
    b.box((0.0, 0.20, 0.0), (5.05, 0.07, 3.0), "mk_steel_dark", bucket="fine")
    for x in (-1.72, 0.0, 1.72):
        b.box((x, 0.29, 0.0), (0.12, 0.14, 2.9), "rf3_steel_weathered", bucket="fine")
    for z in (-0.85, 0.75):
        b.box((0.0, 0.28, z), (5.0, 0.12, 0.14), "rf3_steel_weathered", bucket="fine")
    # Frame: cheeks, a heavy hinge beam at the foot, a lighter cap.
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 2.575, 0.0, 0.0), (0.25, 0.58, 3.3), cut=0.07, mat="rf3_container_slate", bucket="mech")
        b.box((sx * 2.575, -0.30, -1.02), (0.19, 0.03, 0.66), "rf3_hazard_yellow", bucket="fine")
        b.box((sx * 2.575, -0.30, 1.16), (0.13, 0.03, 0.42), "mk_steel_dark", bucket="fine")
        b.box((sx * 2.575, -0.02, 1.685), (0.15, 0.22, 0.07), "mk_emissive_amber", bucket="raw")
        b.cylinder((sx * 2.05, 0.02, 1.72), 0.075, 0.16, "mk_chrome", segs=14, bucket="smooth")
    b.box((0.0, -0.02, 1.53), (4.92, 0.44, 0.22), "rf3_container_slate", bucket="mech")
    b.box((0.0, -0.255, 1.53), (1.30, 0.03, 0.11), "rf3_hazard_yellow", bucket="fine")
    b.box((0.0, 0.0, -1.48), (4.92, 0.54, 0.32), "rf3_container_slate", bucket="mech")
    for x in (-1.9, -0.65, 0.65, 1.9):
        b.box((x, -0.02, -1.62), (0.34, 0.66, 0.24), "rf3_steel_weathered", bucket="mech")
    # Three bays of vanes. The lowest ones take the blast and are burnt dark. (The importer turns oxide into accent red.)
    for x in (-0.82, 0.82):
        b.box((x, -0.03, 0.05), (0.13, 0.46, 2.76), "rf3_container_slate", bucket="mech")
    for x, w in ((-1.665, 1.56), (0.0, 1.51), (1.665, 1.56)):
        for i in range(9):
            z = -1.17 + i * 0.305
            b.box((x, -0.02, z), (w, 0.40, 0.05), "mk_steel_dark" if i < 3 else "rf3_steel_weathered",
                  bucket="fine", rot=(math.radians(-38.0), 0.0, 0.0))
            for sx in (-1.0, 1.0):
                b.box((x + sx * (w * 0.5 - 0.05), -0.05, z), (0.05, 0.30, 0.12), "rf3_container_slate", bucket="fine")
    b.pop_xform()


def build_rf3_cargo_pad_apron_36m(b: RefineryBuilder) -> None:
    # Top surface cleanly at Z = 0.0m, deep under-deck structure Z = -4.2..0.0m!
    # 1. Monumental Cantilevered Octagonal Steel Rim Carapace (36m x 36m!)
    p_top = _chamfer_rect(18.0, 18.0, 6.2)
    p_bot = _chamfer_rect(15.6, 15.6, 5.2)
    b.tapered_prism(p_bot, p_top, -2.4, -0.04, mat="rf3_gunmetal_plate", bucket="mega")
    # Crisp beveled outer bumper lip around the octagonal deck perimeter
    b.ring((0.0, 0.0, -0.25), 18.6, 16.8, 0.52, "rf3_steel_weathered", segs=8, bucket="monolith", rot=(0.0, 0.0, math.pi / 8.0))
    # Dark asphalt rim border + central 28m x 28m `make_scifi_pad_material()` reticle deck (ZERO helicopter H!)
    b.tapered_prism(_chamfer_rect(16.6, 16.6, 5.6), _chamfer_rect(16.6, 16.6, 5.6), -0.05, 0.005,
                    mat="rf3_asphalt_apron", bucket="struct")
    b.pad_quad((0.0, 0.0, 0.014), 25.5, 25.5, mat="rf3_pad_deck")

    # 2. Deep Exposed Under-Deck Triangulated Warren Support Trusses (Z = -4.4..-2.2m)!
    for sy in (-12.0, 0.0, +12.0):
        b.truss_span((-14.5, sy, -3.4), (+14.5, sy, -3.4), 1.4, 2.0, bays=7, chord_r=0.16, brace_r=0.10, mat="rf3_steel_weathered")
    for sx in (-12.0, 0.0, +12.0):
        b.truss_span((sx, -14.5, -3.4), (sx, +14.5, -3.4), 1.4, 2.0, bays=7, chord_r=0.16, brace_r=0.10, mat="rf3_gunmetal_plate")

    # 3. 4 Heavy Angled Thruster Exhaust Blast Deflector Louver Shields along Rear Flank (+Y = +16.4m)!
    for bx in (-9.6, -3.2, +3.2, +9.6):
        b.push_xform(Matrix.Translation(Vector((bx, 15.8, 0.0))))
        _add_jet_deflector(b)
        # Twin hydraulic elevation rams propping the blast deflector from behind!
        for rx in (-1.8, +1.8):
            b.tube((rx, 1.75, 0.25), (rx, 1.20, 2.30), 0.14, "rf3_steel_weathered", segs=12, bucket="smooth")
            b.tube((rx, 1.48, 1.25), (rx, 1.16, 2.45), 0.085, "mk_chrome", segs=12, bucket="smooth")
        b.hazard_bumper((-2.4, -0.35, 0.28), (+2.4, -0.35, 0.28), radius=0.11, segments=7)
        b.pop_xform()

    # 4. Corner Heavy Deck Tie-Down Bollards, Approach Strobe Bars & Recessed Grate Drainage Channels!
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            # Heavy chamfered corner deck mooring bollard + glowing amber edge marker!
            b.chamfer_box((sx * 14.2, sy * 14.2, 0.55), (1.8, 1.8, 1.1), cut=0.28, mat="rf3_gunmetal_plate", bucket="struct")
            b.cylinder((sx * 14.2, sy * 14.2, 1.28), 0.42, 0.55, "rf3_hazard_yellow", segs=14, bucket="smooth")
            b.box((sx * 13.8, sy * 13.8, 0.95), (0.55, 0.55, 0.28), "mk_emissive_amber", bucket="raw")
    # Recessed front approach threshold amber light bars + crisp edge grate trenches
    for gx in (-8.0, -4.0, 0.0, 4.0, 8.0):
        b.box((gx, -16.8, 0.04), (2.4, 0.45, 0.08), "mk_emissive_amber", bucket="raw")
    for sx in (-15.4, +15.4):
        b.box((sx, 0.0, 0.03), (1.4, 20.0, 0.08), "mk_grate", bucket="fine")
        b.box((sx + (0.85 if sx > 0 else -0.85), 0.0, 0.08), (0.28, 20.0, 0.14), "mk_emissive_cyan", bucket="raw")
    # Front fascia cargo pad plate + embedded mag-lock pit & rear Smelter Flood Bank!
    b.atlas_quad((0.0, -18.08, -1.15), 7.2, 1.8, atlas="signage", region="mag_lock_deck", facing="-Y")
    b.include_part(mk.build_mk_maglock_deck_pit, loc=(0.0, 0.0, 0.02), scale=1.55)
    b.include_part(mkv.build_floodlight_industrial_heavy, loc=(-13.8, 14.4, 1.10), rot_deg=(0.0, 0.0, 28.0), scale=1.15)
    b.include_part(mk.build_mk_pipe_bundle_4m, loc=(0.0, -16.8, -2.55), scale=1.55)

    # Wave 5A Tier-3 Landing Pad Perimeter Hardware: Hydraulic Blast-Deflector Rams, Deck Tie-Downs,
    # Fresnel Strobe Beacons, Fueling Valve Station & Grated Drainage Trenches (keeps 25.5m pad deck clear!)
    a = t3.Tier3Adapter(b, palette=RF3_TIER3_PALETTE)
    for bx in (-9.6, -3.2, +3.2, +9.6):
        for rx in (-1.8, +1.8):
            t3.add_telescoping_hydraulic_piston(
                a, p0=(bx + rx, 17.42, 0.25), p1=(bx + rx, 17.04, 2.36),   # (short of the backing plate: the vanes do not hide a clevis)
                barrel_r=0.11, extend_frac=0.44, stages=2,
            )
            t3.add_gusset_bracket_rib(a, center=(bx + rx, 17.45, 0.02), length=0.52, height=0.45, thick=0.05, rot=(0.0, 0.0, math.pi * 0.5))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            t3.add_fresnel_strobe_beacon(a, center=(sx * 14.2, sy * 14.2, 1.56), radius=0.13, height=0.28, emitter_mat="emi_amber")
            t3.add_machined_anchor_flange(a, center=(sx * 14.2, sy * 14.2, 1.08), outer_r=0.58, inner_r=0.38, height=0.09, bolt_count=8)
            t3.add_cable_gland_junction_box(a, center=(sx * 14.2, sy * 13.28, 0.62), width=0.34, height=0.26, depth=0.11, rot=(0.0, 0.0, 0.0 if sy > 0 else math.pi))
        for ty in (-9.5, -3.2, +3.2, +9.5):
            t3.add_tie_down_d_ring_recess(a, center=(sx * 14.1, ty, 0.02), size=0.36, depth=0.045, ring_r=0.10)
        t3.add_grated_trench_frame(a, center=(sx * 15.4, 0.0, 0.025), length=7.5, width=0.72, depth=0.05, bar_pitch=0.095, rot=(0.0, 0.0, math.pi * 0.5))
    # Rear-right pad refueling switchgear, handwheel valve & cooling fins
    t3.add_industrial_toggle_breaker_panel(a, center=(13.8, 13.25, 0.72), width=0.48, height=0.34, depth=0.06)
    t3.add_rotary_handwheel_valve(a, center=(12.6, 14.2, 0.65), radius=0.20, rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_flanged_pipe_elbow_manifold(a, center=(12.6, 14.6, 0.55), pipe_r=0.12, bend_r=0.28)
    t3.add_cooling_fin_heatsink_block(a, center=(14.95, 14.2, 0.62), width=0.95, depth=0.20, height=0.52, fin_count=10, rot=(0.0, 0.0, math.pi * 0.5))


# ===========================================================================
# MODULE 8: `rf3_container_stack_block_16m`
# Multi-tier chamfered sci-fi intermodal ISO cargo containers + tie-down skids!
# ===========================================================================
def _add_iso_container(
    b: RefineryBuilder,
    center: tuple[float, float, float],
    length: float = 9.2,
    width: float = 3.2,
    height: float = 3.1,
    mat: str = "rf3_container_slate",
    yaw_deg: float = 0.0,
) -> None:
    """Single crisp chamfered sci-fi intermodal cargo pod w/ corner twist-locks, ribs & hazard bands."""
    b.push_xform(Matrix.Translation(Vector(center)) @ Matrix.Rotation(math.radians(yaw_deg), 4, "Z"))
    # Chamfered main cargo shell
    b.chamfer_box((0.0, 0.0, height * 0.5), (length, width, height), cut=0.22, mat=mat, bucket="struct", axis="X")
    # Heavy dark-gunmetal perimeter ISO corner frames & twist-lock castings
    for sx in (-length * 0.49, +length * 0.49):
        b.chamfer_box((sx, 0.0, height * 0.5), (0.34, width + 0.08, height + 0.08), cut=0.24,
                      mat="rf3_gunmetal_plate", bucket="mech", axis="X")
        for sy in (-width * 0.46, +width * 0.46):
            for sz in (0.18, height - 0.18):
                b.box((sx, sy, sz), (0.42, 0.36, 0.34), "rf3_hazard_yellow", bucket="fine")
    # Crisp vertical corrugated armor stiffening ribs along both long flanks!
    n_ribs = max(4, int(length / 0.85))
    for i in range(n_ribs):
        rx = -length * 0.42 + i * (length * 0.84 / max(1, n_ribs - 1))
        for sy in (-1.0, 1.0):
            b.box((rx, sy * (width * 0.5 + 0.025), height * 0.5), (0.14, 0.07, height * 0.78), mat, bucket="mech")
    # Longitudinal hazard stripe accent + lifting pad-eyes + forklift pockets at bottom!
    for sy in (-1.0, 1.0):
        b.box((0.0, sy * (width * 0.5 + 0.04), 0.36), (length * 0.82, 0.04, 0.22), "rf3_hazard_yellow", bucket="fine")
        for fx in (-length * 0.22, +length * 0.22):
            b.box((fx, sy * (width * 0.5 + 0.03), 0.16), (0.72, 0.12, 0.24), "mk_steel_dark", bucket="fine")
    # Recessed double-door locking bars on +X end bulkhead
    for dy in (-0.36, +0.36):
        b.tube((length * 0.505, dy, 0.28), (length * 0.505, dy, height - 0.28), 0.036, "mk_chrome", segs=8, bucket="smooth")
    b.pop_xform()


def build_rf3_container_stack_block_16m(b: RefineryBuilder) -> None:
    # Heavy recessed steel tie-down cargo skid base (16m x 10.6m x 0.24m)
    b.chamfer_box((0.0, 0.0, 0.12), (16.2, 10.6, 0.24), cut=0.35, mat="rf3_gunmetal_plate", bucket="struct")
    for sy in (-4.8, +4.8):
        b.hazard_bumper((-7.6, sy, 0.34), (+7.6, sy, 0.34), radius=0.09, segments=13)

    # Tier 1 (Ground Z = 0.24m): 3 heavy 9.2m & 5.2m ISO containers in cohesive industrial liveries
    _add_iso_container(b, (-2.8, -2.5, 0.24), 9.4, 3.3, 3.15, mat="rf3_container_slate", yaw_deg=0.0)
    _add_iso_container(b, (-2.8, +2.4, 0.24), 9.4, 3.3, 3.15, mat="rf3_iron_oxide", yaw_deg=0.0)
    _add_iso_container(b, (+5.0, -0.2, 0.24), 5.0, 3.3, 3.15, mat="rf3_container_olive", yaw_deg=90.0)

    # Tier 2 (Z = 3.42m): 2 stacked intermodal containers (offset slightly for authentic busy port feel!)
    _add_iso_container(b, (-2.6, -2.45, 3.42), 9.4, 3.3, 3.15, mat="rf3_crane_orange", yaw_deg=1.2)
    _add_iso_container(b, (-2.9, +2.45, 3.42), 9.4, 3.3, 3.15, mat="rf3_gunmetal_plate", yaw_deg=-0.8)

    # Tier 3 (Z = 6.60m): Single upper cryo-cargo tanktainer frame perched cleanly on rear lane!
    _add_iso_container(b, (-2.8, +2.45, 6.60), 9.2, 3.2, 3.05, mat="rf3_container_slate", yaw_deg=0.0)
    # Pressurized cylindrical tanktainer mounted on Tier 2 front bay (+5.0, -0.2, Z = 3.42)
    b.chamfer_box((5.0, -0.2, 4.92), (3.2, 4.8, 2.9), cut=0.14, mat="rf3_steel_weathered", bucket="mech")
    b.cylinder((5.0, -0.2, 4.92), 1.18, 4.4, "rf3_iron_oxide", segs=20, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    for dy in (-1.4, 0.0, +1.4):
        b.ring((5.0, -0.2 + dy, 4.92), 1.32, 1.15, 0.24, "rf3_hazard_yellow", segs=20, bucket="struct", rot=(math.pi * 0.5, 0.0, 0.0))

    # Ground-level strapped industrial cryo-drum pallet + reefer cryo-skid & power cabinet!
    b.chamfer_box((5.0, 3.55, 0.34), (2.6, 2.2, 0.20), cut=0.08, mat="rf3_gunmetal_plate", bucket="mech")
    for dx in (-0.65, +0.65):
        for dy in (-0.52, +0.52):
            b.cylinder((5.0 + dx, 3.55 + dy, 1.12), 0.42, 1.36, "rf3_crane_orange" if dx < 0 else "rf3_steel_weathered",
                       segs=16, bucket="smooth")
            b.ring((5.0 + dx, 3.55 + dy, 1.12), 0.45, 0.41, 0.09, "rf3_hazard_yellow", segs=16, bucket="fine")
    b.include_part(mk.build_mk_cryo_sphere_cluster, loc=(-2.8, -2.4, 6.60), scale=1.12)
    b.include_part(mk.build_mk_switchgear_box, loc=(5.0, -3.45, 0.24), scale=0.95)
    b.include_part(mk.build_mk_pipe_bundle_4m, loc=(-2.8, -4.45, 0.72), scale=0.95)

    # Wave 6B Tier-3 Working Freight Stack: Tie-Down D-Rings, Corrugated Panels, Door Latches & Tanktainer Manifold
    a = t3.Tier3Adapter(b, palette=RF3_TIER3_PALETTE)
    for lx in (-6.8, -2.8, +1.2, +5.2):
        for sy in (-1.0, 1.0):
            t3.add_tie_down_d_ring_recess(a, center=(lx, sy * 4.82, 0.25), size=0.34, depth=0.045, ring_r=0.11)
    t3.add_grated_trench_frame(a, center=(-2.8, -4.82, 0.25), length=4.8, width=0.42, depth=0.04, bar_pitch=0.075)
    for cx_p in (-5.2, -0.4):
        t3.add_corrugated_ribbed_sheet_panel(a, center=(cx_p, -4.16, 1.82), width=3.6, height=2.25, depth=0.08, ribs=8, sheet_mat="ceramic")
        t3.add_corrugated_ribbed_sheet_panel(a, center=(cx_p, +4.08, 1.82), width=3.6, height=2.25, depth=0.08, ribs=8, rot=(0.0, 0.0, math.pi), sheet_mat="copper")
    # Container bulkhead latches, hinge pins & bolted corner splice plates on +X container doors
    for dz_t in (1.75, 4.92):
        t3.add_compression_latch_handle(a, center=(+1.95, -2.5, dz_t), width=0.18, height=0.28, depth=0.06, rot=(0.0, 0.0, math.pi * 0.5))
        t3.add_hinge_knuckle_pin(a, center=(+1.95, -3.95, dz_t + 0.55), length=0.34, rot=(0.0, 0.0, math.pi * 0.5))
        t3.add_recessed_hex_bolt_plate(a, center=(-7.45, -2.5, dz_t), width=0.52, height=0.38, thick=0.028, rot=(math.pi * 0.5, 0.0, -math.pi * 0.5))
    # Pressurized Tier-2 tanktainer discharge manifold, valve, heatsink & braided cryo hose
    t3.add_flanged_pipe_elbow_manifold(a, center=(+5.0, -2.42, 4.65), pipe_r=0.14, bend_r=0.32)
    t3.add_rotary_handwheel_valve(a, center=(+5.45, -2.62, 4.65), radius=0.22, rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_braided_hose_loom(
        a,
        p0=(+5.0, -2.55, 4.35), p1=(+5.4, -2.85, 3.35),
        p2=(+5.5, -3.15, 2.20), p3=(+5.2, -3.35, 1.35),
        radius=0.042, strands=2, n_clamps=3,
    )
    t3.add_cooling_fin_heatsink_block(a, center=(+6.55, -0.2, 4.92), width=1.45, depth=0.22, height=0.82, fin_count=12, rot=(0.0, 0.0, math.pi * 0.5))
    # Reefer power switchgear, telemetry terminal & corner hazard strobes
    t3.add_industrial_toggle_breaker_panel(a, center=(+6.62, -0.2, 1.55), width=0.46, height=0.34, depth=0.06, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_cable_gland_junction_box(a, center=(+6.62, -0.2, 0.96), width=0.36, height=0.26, depth=0.11, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_keypad_access_terminal(a, center=(+5.0, -4.12, 1.38), width=0.22, height=0.32, depth=0.07)
    t3.add_fresnel_strobe_beacon(a, center=(-7.3, -4.1, 6.72), radius=0.11, height=0.24, emitter_mat="emi_amber")
    t3.add_fresnel_strobe_beacon(a, center=(+6.4, -2.4, 6.45), radius=0.11, height=0.24, emitter_mat="emi_amber")


# ===========================================================================
# MODULE 9: `rf3_ore_hopper_silo_24m`
# Sweeping 24m battered conical-trapezoidal ore hopper on heavy braced legs!
# ===========================================================================
def build_rf3_ore_hopper_silo_24m(b: RefineryBuilder) -> None:
    # Footprint 14.5m x 14.5m, Height 24.4m, 7.6m drive-through clearance under discharge chutes!
    # 1. Four Heavy Concrete Footing Pedestals + Braced Steel H-Column Support Legs (Z = 0..14.5m)
    leg_r = 6.2
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            lx, ly = sx * leg_r, sy * leg_r
            b.tapered_prism(_chamfer_rect(1.55, 1.55, 0.38), _chamfer_rect(1.25, 1.25, 0.32), 0.0, 2.4,
                            mat="rf3_concrete_monolith", bucket="monolith", center=(lx, ly, 0.0))
            b.ibeam((lx, ly, 2.2), (lx * 0.94, ly * 0.94, 15.2), 1.05, 0.95, 0.16, 0.18,
                    mat="rf3_gunmetal_plate", bucket="struct", roll_deg=45.0 if sx * sy > 0 else -45.0)
            b.hazard_bumper((lx - sx * 0.2, ly - 1.35, 0.75), (lx - sx * 0.2, ly + 1.35, 0.75), radius=0.11, segments=5)
    # Perimeter X-bracing diagonals on left (-X) and right (+X) bays (keeping Y drive-through lane open!)
    for sx in (-1.0, 1.0):
        lx = sx * leg_r
        b.beam((lx, -leg_r, 2.8), (lx, +leg_r, 11.8), 0.38, 0.38, "rf3_steel_weathered", bucket="struct")
        b.beam((lx, +leg_r, 2.8), (lx, -leg_r, 11.8), 0.38, 0.38, "rf3_steel_weathered", bucket="struct")
        b.beam((lx, -leg_r, 11.8), (lx, +leg_r, 11.8), 0.65, 0.75, "rf3_gunmetal_plate", bucket="struct")

    # 2. Monumental Battered Octagonal-Trapezoidal Ore Hopper Vessel (Z = 7.4..21.8m)!
    # Lower inverted discharge cone (Z = 7.4..13.2m) -> heavy structural belt -> upper battered silo (13.2..21.8m)
    b.tapered_prism(_oct_pts(2.4), _oct_pts(7.2), 7.6, 13.4, mat="rf3_iron_oxide", bucket="monolith")
    b.tapered_prism(_oct_pts(7.6), _oct_pts(7.6), 13.2, 15.4, mat="rf3_gunmetal_plate", bucket="mega")
    b.tapered_prism(_oct_pts(7.2), _oct_pts(5.8), 15.4, 21.8, mat="rf3_steel_weathered", bucket="mega")
    # 8 sweeping vertical external stiffening ribs climbing the hopper flanks!
    for i in range(8):
        ang = i * math.pi / 4.0 + math.pi / 8.0
        ca, sa = math.cos(ang), math.sin(ang)
        b.beam((ca * 7.4, sa * 7.4, 13.4), (ca * 6.0, sa * 6.0, 21.8), 0.52, 0.68, "rf3_gunmetal_plate", bucket="struct")
        b.beam((ca * 2.5, sa * 2.5, 7.6), (ca * 7.3, sa * 7.3, 13.4), 0.44, 0.58, "rf3_gunmetal_plate", bucket="struct")

    # 3. Heavy Hydraulic Clamshell Ore Discharge Chute Gates beneath Cone (Z = 5.8..7.8m)!
    b.chamfer_box((0.0, 0.0, 6.8), (3.8, 3.8, 1.8), cut=0.42, mat="rf3_gunmetal_plate", bucket="struct")
    for sy in (-1.0, 1.0):
        b.chamfer_box((0.0, sy * 1.15, 5.85), (3.2, 1.4, 0.75), cut=0.14, mat="rf3_hazard_yellow",
                      bucket="mech", rot=(math.radians(sy * 22.0), 0.0, 0.0))
        b.tube((0.0, sy * 2.4, 7.5), (0.0, sy * 1.55, 6.1), 0.14, "mk_chrome", segs=12, bucket="smooth")

    # 4. Elevated Wrap-Around Grate Catwalk Collar (Z = 15.4m) + Top Crushed-Ore Intake Shroud (Z = 21.8..24.4m)!
    b.catwalk_ring(15.4, 7.3, 9.4, segs=8, rail_h=1.18)
    b.tapered_prism(_chamfer_rect(4.6, 4.6, 1.2), _chamfer_rect(3.4, 3.4, 0.9), 21.8, 24.4,
                    mat="rf3_gunmetal_plate", bucket="monolith")
    b.box((0.0, -4.65, 14.3), (5.2, 0.16, 0.24), "mk_emissive_amber", bucket="raw")
    b.atlas_quad((0.0, -7.25, 14.3), 4.6, 1.35, atlas="signage", region="deep_core_bore", facing="-Y")
    # Embedded `industrial_heavy` hopper telemetry & valve hardware!
    b.include_part(mkv.build_balcony_industrial_heavy, loc=(0.0, -7.2, 15.4), scale=1.12)
    b.include_part(mk.build_mk_switchgear_box, loc=(6.2, -4.6, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=1.15)
    b.include_part(mk.build_mk_pipe_bundle_4m, loc=(-6.4, 0.0, 4.2), rot_deg=(0.0, 0.0, 90.0), scale=1.25)
    b.include_part(mkv.build_floodlight_industrial_heavy, loc=(0.0, -8.8, 16.5), scale=1.15)

    # Wave 6B Tier-3 Ore Hopper: Hydraulic Chute Actuators, Anchor Flanges, Pneumatic Valves & Drive-Lane Safety
    # Keeps central Y drive-through lane (X in [-4.8, +4.8], Z in [0.0, 5.4m]) 100% UNOBSTRUCTED!
    a = t3.Tier3Adapter(b, palette=RF3_TIER3_PALETTE)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            lx, ly = sx * leg_r, sy * leg_r
            t3.add_machined_anchor_flange(a, center=(lx, ly, 2.42), outer_r=1.05, inner_r=0.58, height=0.18, bolt_count=10)
            t3.add_recessed_hex_bolt_plate(a, center=(lx, ly + sy * 1.32, 1.35), width=0.68, height=0.46, thick=0.032, rot=(math.pi * 0.5, 0.0, 0.0 if sy < 0 else math.pi))
            t3.add_gusset_bracket_rib(a, center=(lx - sx * 0.55, ly, 11.4), length=0.88, height=0.72, thick=0.085, rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi))
            t3.add_fresnel_strobe_beacon(a, center=(sx * 5.25, sy * 6.45, 4.95), radius=0.12, height=0.26, emitter_mat="emi_amber")
        # Telescoping hydraulic pistons actuating the discharge clamshell gates (Z=6.0..7.7m, above 5.5m clearance)
        t3.add_telescoping_hydraulic_piston(
            a, p0=(sx * 1.35, -2.35, 7.65), p1=(sx * 1.15, -1.35, 6.05),
            barrel_r=0.14, extend_frac=0.55, stages=2,
        )
        t3.add_telescoping_hydraulic_piston(
            a, p0=(sx * 1.35, +2.35, 7.65), p1=(sx * 1.15, +1.35, 6.05),
            barrel_r=0.14, extend_frac=0.55, stages=2,
        )
        # Side-bay pneumatic shaker manifolds, shutoff valves & braided feed looms (outside drive lane at X=±6.45m)
        t3.add_flanged_pipe_elbow_manifold(a, center=(sx * 6.45, -2.4, 3.85), pipe_r=0.16, bend_r=0.38, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5))
        t3.add_rotary_handwheel_valve(a, center=(sx * 6.82, -1.2, 3.85), radius=0.24, rot=(0.0, math.pi * 0.5 * sx, 0.0))
        t3.add_braided_hose_loom(
            a,
            p0=(sx * 6.35, -2.1, 3.5), p1=(sx * 6.65, -0.6, 3.1),
            p2=(sx * 6.65, +0.9, 2.7), p3=(sx * 6.35, +2.2, 2.3),
            radius=0.046, strands=2, n_clamps=3,
        )
        t3.add_angled_louver_vent_grille(a, center=(sx * 7.45, 0.0, 14.3), width=2.8, height=1.15, depth=0.18, blade_count=5, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5))
    # Flush drive-lane sump grates (Z=0.02, walkable/drivable!) & dispatch control panel on +X/-Y pier
    for gy in (-5.6, +5.6):
        t3.add_grated_trench_frame(a, center=(0.0, gy, 0.02), length=6.8, width=0.56, depth=0.045, bar_pitch=0.085)
    t3.add_keypad_access_terminal(a, center=(+6.2, -7.65, 1.48), width=0.24, height=0.36, depth=0.075)
    t3.add_recessed_mfd_bezel_screen(a, center=(+7.55, -6.2, 1.68), width=0.95, height=0.62, tile="ore_refinery", rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_industrial_toggle_breaker_panel(a, center=(-6.2, -7.65, 1.52), width=0.48, height=0.34, depth=0.06)
    t3.add_cable_gland_junction_box(a, center=(-6.2, -7.65, 0.92), width=0.36, height=0.26, depth=0.12)
    t3.add_cooling_fin_heatsink_block(a, center=(0.0, +7.45, 14.3), width=2.2, depth=0.26, height=0.95, fin_count=14, rot=(0.0, 0.0, math.pi))
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -4.45, 24.32), length=6.2, width=0.34, height=0.09, joints=3)


# ===========================================================================
# MODULE 10: `rf3_smelter_hall_interior_40m`
# Soaring 40m x 24m x 18m navigable Mega-Smelter & Cargo Loading Hall Interior!
# ===========================================================================
def build_rf3_smelter_hall_interior_40m(b: RefineryBuilder) -> None:
    # Watertight navigable hall: X = -12..+12m, Y = -20..+20m, Z = 0..18.2m!
    # Open colossal 18m x 12.6m freighter loading bay mouth at Y = +20m!
    # 1. Heavy Dark Industrial Floor Deck Flanking a Central Glowing Molten Crucible & Slag Trough!
    for sx in (-1.0, 1.0):
        # Solid walkable side deck slabs (X = +-2.8..+-12.5m)
        b.box((sx * 7.65, 0.0, -0.45), (9.7, 41.0, 0.90), "mk_ceramic_tile", bucket="struct")
        # Curb lip framing the central recessed molten slag channel
        b.chamfer_box((sx * 2.95, 0.0, 0.08), (0.45, 39.0, 0.24), cut=0.06, mat="rf3_hazard_yellow", bucket="mech")
    # Deep recessed molten crucible channel along centerline (X = -2.8..+2.8m, Y = -18..+17m, Z = -1.65m)!
    b.box((0.0, -0.5, -1.75), (6.0, 38.0, 0.35), "rf3_molten_core", bucket="raw")
    for sx in (-2.85, +2.85):
        b.box((sx, -0.5, -0.85), (0.35, 38.0, 1.75), "rf3_gunmetal_plate", bucket="struct")
    # Walkable 3D Open-Bar Steel Grating Sections bridging cleanly over the glowing molten trough!
    for gy in (-14.0, -10.0, -6.0, -2.0, 2.0, 6.0, 10.0, 14.0):
        b.perforated_grate((0.0, gy, -0.02), 5.4, 3.85, thick=0.08, cell_x=0.32, cell_y=0.26, bar_t=0.032,
                           mat="mk_grate", frame_mat="rf3_gunmetal_plate")

    # 2. Outer Sealed Structural Envelope (Walls, Ceiling & Rear Bulkhead — zero light leaks!)
    b.box((0.0, 0.0, 18.45), (25.4, 41.4, 0.90), "mk_steel_dark", bucket="monolith")
    b.box((0.0, -20.4, 9.0), (25.0, 0.85, 18.6), "rf3_concrete_monolith", bucket="monolith")
    for sx in (-1.0, 1.0):
        b.box((sx * 12.4, 0.0, 9.0), (0.85, 41.4, 18.6), "rf3_concrete_monolith", bucket="monolith")
        # Giant chamfered freighter bay mouth jambs at Y = +20.0m (leaving X = -9.0..+9.0, Z = 0..12.6m OPEN!)
        b.chamfer_box((sx * 10.6, 20.0, 6.4), (3.4, 2.2, 13.0), cut=0.45, mat="rf3_gunmetal_plate", bucket="monolith")
        b.hazard_bumper((sx * 8.92, 18.8, 0.5), (sx * 8.92, 18.8, 12.0), radius=0.16, segments=11)
    # Massive armored freighter bay overhead lintel bulkhead (Z = 12.6..18.4m)
    b.chamfer_box((0.0, 20.0, 15.5), (24.8, 2.2, 5.8), cut=0.55, mat="rf3_gunmetal_plate", bucket="monolith")
    b.box((0.0, 18.82, 12.75), (17.6, 0.25, 0.34), "mk_emissive_amber", bucket="raw")
    b.atlas_quad((0.0, 18.80, 15.2), 9.6, 2.6, atlas="signage", region="hangar_bay_01", facing="-Y")

    # 3. Six Towering Inclined Brutalist Forged-Gunmetal Arch Ribs every 7.2m (Y = -18..+18m)!
    for ry in (-18.0, -10.8, -3.6, 3.6, 10.8, 18.0):
        for sx in (-1.0, 1.0):
            # Inclined monumental arch knee profile hugging wall & canting inward to vault roof
            rib_p = [
                (sx * 12.0, 0.0), (sx * 10.3, 0.0), (sx * 10.5, 5.2), (sx * 10.8, 11.6),
                (sx * 7.6, 16.2), (sx * 6.2, 18.0), (sx * 12.0, 18.0),
            ]
            b.extrude_poly(rib_p, 1.35, axis="Y", center=(0.0, ry, 0.0), mat="rf3_gunmetal_plate", bucket="monolith")
            # Warm industrial amber vertical light strip recessed into inner arch haunch!
            b.box((sx * 10.22, ry, 2.8), (0.14, 0.36, 4.4), "mk_emissive_amber", bucket="raw")
        # Deep spanning ceiling box-truss linking left & right inclined arch crowns at Z = 16.8m!
        b.truss_span((-7.2, ry, 16.8), (+7.2, ry, 16.8), 1.1, 1.5, bays=6, chord_r=0.11, brace_r=0.07, mat="rf3_steel_weathered")
        # High-bay luminous ceiling trough
        b.box((0.0, ry, 15.85), (10.6, 0.65, 0.22), "mk_emissive_warm", bucket="raw")

    # 4. High-Bay Overhead Traveling Bridge Crane Riding Longitudinal Crane Rails (Z = 13.6..15.2m)!
    for sx in (-9.6, +9.6):
        b.ibeam((sx, -19.5, 13.2), (sx, +19.0, 13.2), 1.1, 0.85, 0.14, 0.16, mat="rf3_crane_orange", bucket="struct", roll_deg=90.0)
    # Twin spanning yellow/orange crane bridge girders at Y = +4.8m + articulated trolley hoist!
    cy_crane = 5.2
    for dy in (-1.2, +1.2):
        b.chamfer_box((0.0, cy_crane + dy, 14.3), (19.6, 0.82, 1.35), cut=0.14, mat="rf3_hazard_yellow", bucket="struct")
    b.chamfer_box((1.8, cy_crane, 14.4), (3.4, 3.2, 1.45), cut=0.20, mat="rf3_gunmetal_plate", bucket="struct")
    for hx in (1.1, 2.5):
        b.tube((hx, cy_crane, 13.6), (hx, cy_crane, 9.4), 0.045, "mk_chrome", segs=8, bucket="smooth")
    b.chamfer_box((1.8, cy_crane, 9.1), (2.2, 1.1, 0.85), cut=0.14, mat="rf3_hazard_yellow", bucket="mech")

    # 5. Elevated Cantilevered Catwalk Gallery Decks at Z = 5.2m along Both Flanks!
    for sx in (-1.0, 1.0):
        cx = sx * 9.55
        b.box((cx, -1.0, 5.15), (2.2, 36.0, 0.14), "mk_grate", bucket="fine")
        b.box((cx - sx * 1.08, -1.0, 5.22), (0.16, 36.0, 0.34), "rf3_hazard_yellow", bucket="mech")
        b.tube((cx - sx * 1.08, -18.5, 6.32), (cx - sx * 1.08, +16.5, 6.32), 0.045, "rf3_hazard_yellow", segs=8, bucket="smooth")
        b.tube((cx - sx * 1.08, -18.5, 5.78), (cx - sx * 1.08, +16.5, 5.78), 0.036, "rf3_steel_weathered", segs=8, bucket="smooth")
        for py in range(-16, 17, 4):
            b.tube((cx - sx * 1.08, py, 5.15), (cx - sx * 1.08, py, 6.34), 0.042, "rf3_gunmetal_plate", segs=8, bucket="smooth")
            b.beam((sx * 11.8, py, 3.6), (cx - sx * 0.9, py, 5.05), 0.22, 0.26, "rf3_gunmetal_plate", bucket="struct")

        # Continuous overhead pressurized furnace coolant pipes hugging upper walls (Z = 8.8..10.4m)!
        for pz, pr, pm in ((8.8, 0.36, "rf3_iron_oxide"), (9.8, 0.30, "rf3_crane_orange"), (10.7, 0.24, "rf3_steel_weathered")):
            b.tube((sx * 11.4, -19.0, pz), (sx * 11.4, +18.2, pz), pr, pm, segs=14, bucket="smooth")
            for fy in (-14.0, -7.0, 0.0, 7.0, 14.0):
                b.flange_joint((sx * 11.4, fy, pz), (math.pi * 0.5, 0.0, 0.0), pr, mat="rf3_gunmetal_plate", bolt_count=6)

    # 6. Embedded `industrial_heavy` Navigable Hall Hardware: Bridge Crane Hoist & Catwalk Staircase!
    #    (Additional Pipe-Manifold Walls, Hazard Airlocks & Valve Decks are instanced cleanly via MicroAssembler!)
    b.include_part(mk.build_mk_gantry_trolley_hoist, loc=(1.8, cy_crane, 13.75), scale=1.35)
    b.include_part(mk.build_mk_stair_flight_4m, loc=(7.6, -9.8, 0.0), scale=(1.05, 1.12, 1.15))
    b.include_part(mkv.build_bulkhead_industrial_heavy, loc=(-11.55, 0.0, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=1.12)

    # Wave 6B Tier-3 Navigable Smelter Hall: Bay Track/Strobes, Flush Deck Tie-Downs, Wall Valve Banks & Controls
    # 100% preserves Y=+20m bay mouth (X in [-9,+9], Z in [0,12.6]), walkable decks, catwalks, stair & -X bulkhead!
    a = t3.Tier3Adapter(b, palette=RF3_TIER3_PALETTE)
    t3.add_sliding_door_track_and_seal(a, center=(0.0, 18.85, 12.68), length=17.8, track_w=0.30, track_h=0.16, is_overhead=True, rot=(0.0, 0.0, math.pi))
    for sx in (-1.0, 1.0):
        # Freighter bay jamb clearance strobes, structural gussets & flush drainage grates
        t3.add_fresnel_strobe_beacon(a, center=(sx * 9.08, 18.75, 5.2), radius=0.14, height=0.30, emitter_mat="emi_amber")
        t3.add_fresnel_strobe_beacon(a, center=(sx * 9.08, 18.75, 11.8), radius=0.14, height=0.30, emitter_mat="emi_amber")
        t3.add_gusset_bracket_rib(a, center=(sx * 8.95, 18.85, 12.2), length=0.95, height=0.85, thick=0.09, rot=(0.0, 0.0, 0.0 if sx < 0 else math.pi))
        t3.add_grated_trench_frame(a, center=(sx * 5.8, 17.6, 0.015), length=4.2, width=0.52, depth=0.04, bar_pitch=0.08)
        # Flush cargo tie-down D-rings along both walkable side decks (X = ±4.8m, flush at Z=0.015)
        for ty in (-12.0, -4.0, +4.0, +12.0):
            t3.add_tie_down_d_ring_recess(a, center=(sx * 4.8, ty, 0.015), size=0.38, depth=0.045, ring_r=0.12)
        # Wall-mounted furnace coolant elbows, handwheel valves, braided looms & heatsinks (flush at X=±11.4..11.8m)
        t3.add_flanged_pipe_elbow_manifold(a, center=(sx * 11.35, +12.5, 8.8), pipe_r=0.28, bend_r=0.58, rot=(0.0, 0.0, math.pi * 0.5 if sx < 0 else -math.pi * 0.5))
        t3.add_rotary_handwheel_valve(a, center=(sx * 11.15, +7.0, 6.25), radius=0.26, rot=(0.0, math.pi * 0.5 * (-sx), 0.0))
        t3.add_braided_hose_loom(
            a,
            p0=(sx * 11.4, +6.2, 8.6), p1=(sx * 11.1, +6.8, 7.6),
            p2=(sx * 11.1, +7.2, 6.8), p3=(sx * 11.4, +7.6, 6.0),
            radius=0.052, strands=2, n_clamps=3,
        )
        t3.add_cooling_fin_heatsink_block(a, center=(sx * 11.72, -14.4, 2.4), width=2.2, depth=0.28, height=1.15, fin_count=14, rot=(0.0, 0.0, -math.pi * 0.5 if sx > 0 else math.pi * 0.5))
        t3.add_ballistic_reactive_armor_tile(a, center=(sx * 11.75, +14.2, 2.2), width=1.4, height=0.88, thick=0.09, rot=(0.0, 0.0, -math.pi * 0.5 if sx > 0 else math.pi * 0.5))
        t3.add_recessed_hex_bolt_plate(a, center=(sx * 10.35, -3.6, 2.6), width=0.68, height=0.48, thick=0.03, rot=(math.pi * 0.5, 0.0, -math.pi * 0.5 if sx > 0 else math.pi * 0.5))
        # Overhead traveling crane warning strobes
        t3.add_fresnel_strobe_beacon(a, center=(sx * 8.4, cy_crane, 15.1), radius=0.14, height=0.28, emitter_mat="emi_amber")
    # Wall-mounted smelting controls flush against side walls (clear of stair at (7.6,-9.8) & airlock at (-11.55,0))
    t3.add_keypad_access_terminal(a, center=(-11.78, -2.55, 1.50), width=0.24, height=0.36, depth=0.075, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_recessed_mfd_bezel_screen(a, center=(-11.78, +4.4, 1.82), width=1.25, height=0.78, tile="ore_refinery", rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_recessed_mfd_bezel_screen(a, center=(+11.78, +4.4, 1.82), width=1.25, height=0.78, tile="cargo_manifest", rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_industrial_toggle_breaker_panel(a, center=(-11.78, +6.6, 1.56), width=0.54, height=0.38, depth=0.065, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_cable_gland_junction_box(a, center=(-11.78, +6.6, 0.94), width=0.42, height=0.30, depth=0.12, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_industrial_toggle_breaker_panel(a, center=(+11.78, +6.6, 1.56), width=0.54, height=0.38, depth=0.065, rot=(0.0, 0.0, math.pi * 0.5))
    # Rear bulkhead exhaust louvers & riveted pressure seam
    for lx_r in (-6.4, 0.0, +6.4):
        t3.add_angled_louver_vent_grille(a, center=(lx_r, -19.85, 8.6), width=4.2, height=2.2, depth=0.22, blade_count=7, rot=(0.0, 0.0, math.pi))
    t3.add_rivet_seam_strip(a, p0=(-10.8, -19.85, 4.4), p1=(+10.8, -19.85, 4.4), width=0.14, pitch=0.55, up=(0.0, -1.0, 0.0))


# ===========================================================================
# MODULE 11: `rf3_refinery_control_bridge_20m`
# Navigable 20m x 12m x 6.2m cantilevered Refinery Operations Control Bridge!
# ===========================================================================
def build_rf3_refinery_control_bridge_20m(b: RefineryBuilder) -> None:
    # Watertight navigable control bridge: X = -10..+10m, Y = -6..+6m, Z = 0..6.2m!
    # Front panoramic canted window wall at Y = +5.6..+6.8m looking cleanly out onto the refinery!
    # 1. Floor Deck + Recessed Grate Cable Trenches + Raised Command Dais
    b.box((0.0, 0.0, -0.35), (20.8, 13.6, 0.70), "mk_ceramic_tile", bucket="struct")
    # Recessed grated sub-floor cable troughs running toward the panoramic window
    for gx in (-5.6, +5.6):
        b.perforated_grate((gx, 0.8, 0.02), 1.15, 8.8, thick=0.05, cell_x=0.18, cell_y=0.16, bar_t=0.022,
                           mat="mk_grate", frame_mat="rf3_gunmetal_plate")
    # Subtle stepped rear operations dais platform (Y = -4.2..-1.2m so front chairs at Y >= 1.2m NEVER intersect!)
    b.tapered_prism(_chamfer_rect(3.6, 1.5, 0.5), _chamfer_rect(3.3, 1.35, 0.45), 0.0, 0.22,
                    mat="rf3_gunmetal_plate", bucket="struct", center=(0.0, -2.7, 0.0))
    b.box((0.0, -1.18, 0.08), (5.6, 0.08, 0.06), "mk_emissive_amber", bucket="raw")

    # 2. Sealed Side Walls, Rear Bulkhead & Deep Coffered Industrial Ceiling Deck (Z = 5.6..6.6m)!
    b.box((0.0, 0.2, 6.35), (21.0, 14.4, 0.80), "rf3_gunmetal_plate", bucket="monolith")
    b.box((0.0, -6.3, 3.1), (20.8, 0.70, 6.6), "rf3_concrete_monolith", bucket="monolith")
    for sx in (-1.0, 1.0):
        b.box((sx * 10.2, 0.0, 3.1), (0.70, 13.6, 6.6), "rf3_concrete_monolith", bucket="monolith")
        # Heavy angled structural corner haunch piers framing the panoramic view
        b.beam((sx * 9.8, 5.4, 0.0), (sx * 9.8, 6.75, 6.1), 0.85, 0.95, "rf3_gunmetal_plate", bucket="monolith")

    # Coffered ceiling structural steel I-beams + overhead cable trays + recessed linear light troughs!
    for rx in (-7.5, -3.75, 0.0, 3.75, 7.5):
        b.ibeam((rx, -5.8, 5.72), (rx, +6.4, 5.72), 0.56, 0.42, 0.08, 0.09, mat="rf3_gunmetal_plate", bucket="struct", roll_deg=90.0)
    for ry in (-3.2, 0.2, 3.6):
        b.ibeam((-9.6, ry, 5.68), (+9.6, ry, 5.68), 0.48, 0.36, 0.07, 0.08, mat="rf3_steel_weathered", bucket="struct")
        b.box((0.0, ry + 1.4, 5.88), (15.6, 0.38, 0.08), "mk_emissive_warm", bucket="raw")
    # Overhead industrial cable tray + pipe chase running across upper rear ceiling
    b.tube((-9.4, -4.4, 5.15), (+9.4, -4.4, 5.15), 0.16, "rf3_iron_oxide", segs=14, bucket="smooth")
    b.tube((-9.4, -4.0, 5.15), (+9.4, -4.0, 5.15), 0.12, "rf3_crane_orange", segs=14, bucket="smooth")

    # 3. Bold Outward-Canted (14 deg) Open-Mullion Armored Observation Frame (Y = +5.6..+6.8m — ZERO glass!)
    #    Uses solid closed-manifold mullions, armored sill console, upper blast louvers & warm cove (100% Nanite opaque!)
    # Low armored sill parapet console bench (Z = 0..1.05m) with glowing amber edge accent
    b.chamfer_box((0.0, 5.55, 0.52), (19.6, 0.95, 1.04), cut=0.14, mat="rf3_gunmetal_plate", bucket="struct")
    b.box((0.0, 5.04, 0.96), (18.4, 0.08, 0.08), "mk_emissive_amber", bucket="raw")
    # Upper armored window brow header (Z = 5.15..6.2m)
    b.chamfer_box((0.0, 6.65, 5.65), (20.2, 1.15, 1.05), cut=0.18, mat="rf3_gunmetal_plate", bucket="monolith")
    # 5 slender outward-canted structural mullions framing 4 massive open panoramic observation bays!
    for mx in (-9.6, -4.8, 0.0, 4.8, 9.6):
        b.beam((mx, 5.62, 0.96), (mx, 6.64, 5.25), 0.32, 0.46, "rf3_gunmetal_plate", bucket="struct")
    # Armored upper sun-baffle transom bar & ventilated defroster sill grating (replaces translucent rf3_clear_glass!)
    b.chamfer_box((0.0, 6.42, 4.92), (19.2, 0.28, 0.22), cut=0.05, mat="rf3_steel_weathered", bucket="struct")
    b.box((0.0, 5.58, 1.06), (18.8, 0.34, 0.04), "mk_grate", bucket="fine")

    # 4. Crisp Wall-Mounted Refinery Telemetry Status Board (`REF-15`, `LOG-09`, `ENG-02`) on Left Wall!
    b.push_xform(Matrix.Translation(Vector((-9.72, 1.4, 2.55))) @ Matrix.Rotation(math.radians(90.0), 4, "Z"))
    b.chamfer_box((0.0, 0.12, 0.0), (5.2, 0.24, 1.85), cut=0.12, mat="rf3_gunmetal_plate", bucket="struct", axis="Y")
    b.atlas_quad((-1.58, -0.02, 0.0), 1.48, 1.44, atlas="ui", region="ore_refinery", facing="-Y")
    b.atlas_quad(( 0.00, -0.02, 0.0), 1.48, 1.44, atlas="ui", region="cargo_manifest", facing="-Y")
    b.atlas_quad((+1.58, -0.02, 0.0), 1.48, 1.44, atlas="ui", region="hull_diag", facing="-Y")
    b.box((0.0, -0.01, 0.96), (5.0, 0.08, 0.08), "mk_emissive_amber", bucket="raw")
    b.pop_xform()

    # Right wall industrial signage + embedded `industrial_heavy` Control Bridge Hardware!
    b.atlas_quad((9.78, 2.0, 4.1), 3.6, 1.15, atlas="signage", region="deep_core_bore", facing="-X")
    b.include_part(mkv.build_bulkhead_industrial_heavy, loc=(9.65, -2.4, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=1.0)
    b.include_part(mk.build_mk_int_pipe_chase_bay, loc=(-6.8, -5.65, 0.0), rot_deg=(0.0, 0.0, 180.0), scale=1.05)
    b.include_part(mk.build_mk_switchgear_box, loc=(6.8, -5.65, 0.0), rot_deg=(0.0, 0.0, 180.0), scale=1.05)

    # Wave 6B Tier-3 Control Bridge: Zero-Glass Brow Louvers, Sill Telemetry MFDs, Airlock Track & Rear Avionics
    # Preserves walkable bridge floor, dais, open panoramic view & +X airlock bulkhead at (9.65, -2.4, 0.0)!
    a = t3.Tier3Adapter(b, palette=RF3_TIER3_PALETTE)
    t3.add_sliding_door_track_and_seal(a, center=(9.68, -2.4, 3.25), length=3.2, track_w=0.20, track_h=0.10, is_overhead=True, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_keypad_access_terminal(a, center=(9.76, -0.45, 1.48), width=0.22, height=0.34, depth=0.07, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_fresnel_strobe_beacon(a, center=(9.55, -2.4, 3.68), radius=0.10, height=0.22, emitter_mat="emi_amber")
    # Upper brow blast-louver sun-baffles across all 4 panoramic observation bays (staying above Z=4.85m!)
    for bx_w in (-7.2, -2.4, +2.4, +7.2):
        t3.add_angled_louver_vent_grille(a, center=(bx_w, 6.46, 5.18), width=4.1, height=0.58, depth=0.18, blade_count=4, angle_deg=28.0, rot=(0.0, 0.0, math.pi))
    # Front sill parapet operator telemetry displays & breaker panels (facing interior -Y at Y=+5.04)
    for ox_s, tile_s in ((-7.0, "ore_refinery"), (-2.4, "cargo_manifest"), (+2.4, "hull_diag"), (+7.0, "power_grid")):
        t3.add_recessed_mfd_bezel_screen(a, center=(ox_s, 5.04, 0.62), width=0.92, height=0.48, tile=tile_s)
    for ox_b in (-4.8, 0.0, +4.8):
        t3.add_industrial_toggle_breaker_panel(a, center=(ox_b, 5.04, 0.62), width=0.46, height=0.30, depth=0.055)
    # Flush grated floor cable trenches & rear wall avionics/coolant hardware
    for gx in (-5.6, +5.6):
        t3.add_grated_trench_frame(a, center=(gx, 0.8, 0.025), length=7.8, width=1.08, depth=0.04, bar_pitch=0.085, rot=(0.0, 0.0, math.pi * 0.5))
    for sx in (-1.0, 1.0):
        t3.add_recessed_hex_bolt_plate(a, center=(sx * 9.52, 5.45, 2.8), width=0.56, height=0.42, thick=0.028, rot=(math.pi * 0.5, 0.0, -math.pi * 0.5 if sx > 0 else math.pi * 0.5))
        t3.add_gusset_bracket_rib(a, center=(sx * 9.45, 5.8, 5.15), length=0.65, height=0.55, thick=0.07, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0))
        t3.add_cooling_fin_heatsink_block(a, center=(sx * 3.4, -5.82, 3.65), width=1.65, depth=0.22, height=0.78, fin_count=12, rot=(0.0, 0.0, math.pi))
        t3.add_cable_gland_junction_box(a, center=(sx * 3.4, -5.82, 1.42), width=0.38, height=0.28, depth=0.11, rot=(0.0, 0.0, math.pi))
    # Rear bulkhead coolant loop, handwheel valve, braided telemetry loom & dais operator bench frame
    t3.add_flanged_pipe_elbow_manifold(a, center=(-8.6, -4.4, 5.15), pipe_r=0.16, bend_r=0.34, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_rotary_handwheel_valve(a, center=(-8.2, -5.75, 2.25), radius=0.20, rot=(math.pi * 0.5, 0.0, math.pi))
    t3.add_braided_hose_loom(
        a,
        p0=(-2.2, -5.85, 3.8), p1=(-0.8, -5.72, 3.4),
        p2=(+0.8, -5.72, 3.4), p3=(+2.2, -5.85, 3.8),
        radius=0.036, strands=2, n_clamps=3,
    )
    t3.add_recessed_mfd_bezel_screen(a, center=(0.0, -5.84, 2.15), width=1.45, height=0.86, tile="ore_refinery", rot=(0.0, 0.0, math.pi))
    t3.add_bullnose_slat_bench_deck(a, center=(0.0, -3.55, 0.66), length=2.4, depth=0.46, thick=0.06, slat_count=4)
    for bx_l in (-0.95, +0.95):
        t3.add_cantilever_desk_leg_frame(a, center=(bx_l, -3.55, 0.22), depth=0.42, height=0.44, width=0.06, foot_len=0.38)


# ===========================================================================
# MODULE 12: `rf3_frontier_drill_outpost_core_28m`
# Compact 28m monolithic frontier drilling & ore-processing core (small-scale outpost!)
# ===========================================================================
def build_rf3_frontier_drill_outpost_core_28m(b: RefineryBuilder) -> None:
    # Compact footprint 18m x 16m, Peak Height 28.4m — EXACT same brutalist-industrial grammar!
    # 1. Sweeping Battered Concrete & Forged-Gunmetal Ore-Processing Bunker Base (Z = 0..10.4m)
    b0 = _chamfer_rect(9.2, 8.2, 2.4)
    b1 = _chamfer_rect(7.8, 7.0, 2.0)
    b2 = _chamfer_rect(7.2, 6.4, 1.8)
    b.tapered_prism(b0, b1, 0.0, 6.2, mat="rf3_concrete_monolith", bucket="mega")
    b.tapered_prism(b1, b2, 6.2, 10.2, mat="rf3_gunmetal_plate", bucket="mega")
    # Heavy overhanging beveled roof parapet collar
    b.tapered_prism(_chamfer_rect(7.5, 6.7, 1.9), _chamfer_rect(7.8, 7.0, 2.0), 9.6, 10.8,
                    mat="rf3_steel_weathered", bucket="monolith")

    # 2. Integrated Cantilevered Sloped Control Blister on Front (-Y) Upper Tier (Z = 5.4..9.4m — ZERO glass!)
    b.chamfer_box((0.0, -7.8, 7.4), (8.6, 3.4, 3.6), cut=0.55, mat="rf3_gunmetal_plate", bucket="monolith")
    b.box((0.0, -9.45, 7.5), (7.0, 0.25, 1.75), "rf3_armored_viewport", bucket="raw", rot=(math.radians(-12.0), 0.0, 0.0))
    for mx in (-2.4, 0.0, +2.4):
        b.box((mx, -9.52, 7.5), (0.26, 0.36, 2.05), "mk_steel_dark", bucket="struct", rot=(math.radians(-12.0), 0.0, 0.0))
    b.box((0.0, -9.54, 6.25), (7.2, 0.14, 0.18), "mk_emissive_amber", bucket="raw")

    # 3. Ground-Level Pressurized Airlock Vestibule Porch & Hazard Bumper Apron (-Y = -8.6m)
    b.chamfer_box((0.0, -8.6, 2.4), (5.8, 2.8, 4.8), cut=0.45, mat="rf3_steel_weathered", bucket="monolith")
    b.atlas_quad((0.0, -10.05, 4.15), 4.2, 1.2, atlas="signage", region="airlock_pressurized", facing="-Y")
    b.hazard_bumper((-3.1, -10.35, 0.85), (+3.1, -10.35, 0.85), radius=0.14, segments=9)

    # 4. Integrated Side Ore-Crusher Chute Hopper & Pressurized Slurry Manifold (+X Flank!)
    b.tapered_prism(_chamfer_rect(2.2, 2.6, 0.5), _chamfer_rect(3.4, 3.8, 0.8), 3.6, 8.8,
                    mat="rf3_iron_oxide", bucket="monolith", center=(9.2, 0.8, 0.0))
    for sx_l in (7.4, 11.0):
        for sy_l in (-1.2, +2.8):
            b.beam((sx_l, sy_l, 0.0), (sx_l * 0.98, sy_l, 8.2), 0.45, 0.45, "rf3_gunmetal_plate", bucket="struct")
    # Slurry manifold pipes & red shutoff valves along -X flank
    for pz, pr, pm in ((2.4, 0.34, "rf3_crane_orange"), (3.5, 0.28, "rf3_iron_oxide")):
        b.tube((-8.6, -5.6, pz), (-8.6, +5.6, pz), pr, pm, segs=16, bucket="smooth")
        for fy in (-3.2, 0.0, +3.2):
            b.flange_joint((-8.6, fy, pz), (math.pi * 0.5, 0.0, 0.0), pr, mat="rf3_gunmetal_plate", bolt_count=6)
    b.handwheel_valve((-9.05, -2.0, 2.4), rot=(0.0, -math.pi * 0.5, 0.0), radius=0.28, mat="mk_accent_red")

    # 5. Soaring Integrated 28m Deep-Core Plasma-Bore Derrick Mast & Glowing Thermal Exhaust Stack!
    # 4 tapered steel lattice derrick legs rising cleanly from the bunker roof (Z = 10.6..25.8m)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.beam((sx * 4.4, sy * 3.8 + 1.2, 10.4), (sx * 1.9, sy * 1.7 + 1.2, 26.2),
                   0.62, 0.62, "rf3_crane_orange", bucket="struct")
    # Cross-bracing tiers on the bore derrick mast
    for tz0, tz1, r0, r1 in ((11.2, 16.0, 4.1, 3.3), (16.0, 20.8, 3.3, 2.5), (20.8, 25.6, 2.5, 1.8)):
        for i in range(4):
            a0 = math.radians(45.0 + i * 90.0)
            a1 = math.radians(45.0 + (i + 1) * 90.0)
            p00 = (math.cos(a0) * r0, math.sin(a0) * r0 + 1.2, tz0)
            p10 = (math.cos(a1) * r0, math.sin(a1) * r0 + 1.2, tz0)
            p01 = (math.cos(a0) * r1, math.sin(a0) * r1 + 1.2, tz1)
            p11 = (math.cos(a1) * r1, math.sin(a1) * r1 + 1.2, tz1)
            b.beam(p00, p11, 0.24, 0.24, "rf3_gunmetal_plate", bucket="mech")
            b.beam(p10, p01, 0.24, 0.24, "rf3_gunmetal_plate", bucket="mech")
            b.beam(p01, p11, 0.30, 0.30, "rf3_steel_weathered", bucket="struct")

    # Central vertical rotary bore drill column + glowing plasma radiator rings + crown sheave cap (Z = 28.4m)!
    b.cylinder((0.0, 1.2, 18.2), 1.15, 15.8, "rf3_gunmetal_plate", segs=18, bucket="smooth", r_top=0.82)
    for rz in (13.6, 17.2, 20.8, 24.2):
        b.ring((0.0, 1.2, rz), 1.75, 1.12, 0.55, "rf3_steel_weathered", segs=16, bucket="struct")
        b.ring((0.0, 1.2, rz), 1.45, 1.10, 0.28, "mk_emissive_amber", segs=16, bucket="raw")
    b.chamfer_box((0.0, 1.2, 26.8), (4.4, 4.0, 1.6), cut=0.35, mat="rf3_gunmetal_plate", bucket="monolith")
    b.cylinder((0.0, 1.2, 28.2), 0.22, 1.4, "mk_emissive_red", segs=12, bucket="raw")
    # Companion glowing thermal exhaust flare chimney rising on rear-left roof corner (Z = 10.6..21.5m)
    b.cylinder((-4.8, 4.2, 16.0), 1.05, 11.0, "rf3_iron_oxide", segs=18, bucket="smooth", r_top=0.82)
    b.ring((-4.8, 4.2, 21.6), 1.25, 0.78, 0.55, "rf3_gunmetal_plate", segs=16, bucket="struct")
    b.cylinder((-4.8, 4.2, 21.75), 0.76, 0.35, "rf3_molten_core", segs=16, bucket="raw")
    # Embedded `industrial_heavy` Frontier Core Hardware: Hazard Airlock, Telemetry Tower & Radiator!
    b.include_part(mkv.build_bulkhead_industrial_heavy, loc=(0.0, -9.85, 0.0), scale=1.08)
    b.include_part(mkv.build_comms_industrial_heavy, loc=(5.0, 4.6, 10.8), rot_deg=(0.0, 0.0, -24.0), scale=1.18)
    b.include_part(mk.build_mk_radiator_fin_bank, loc=(5.4, -7.8, 0.0), scale=1.12)

    # Wave 5A Tier-3 Frontier Outpost Airlock Surround, Bunker ERA Armor, Slurry Manifold & Blister Detail
    a = t3.Tier3Adapter(b, palette=RF3_TIER3_PALETTE)
    t3.add_sliding_door_track_and_seal(a, center=(0.0, -10.02, 3.45), length=3.4, track_w=0.20, track_h=0.10, is_overhead=True)
    t3.add_grated_trench_frame(a, center=(0.0, -10.22, 0.02), length=3.2, width=0.48, depth=0.04, bar_pitch=0.075)
    t3.add_keypad_access_terminal(a, center=(+2.05, -10.02, 1.46), width=0.22, height=0.34, depth=0.07)
    t3.add_industrial_toggle_breaker_panel(a, center=(-2.15, -10.02, 1.52), width=0.44, height=0.32, depth=0.06)
    t3.add_cable_gland_junction_box(a, center=(-2.15, -10.02, 0.92), width=0.36, height=0.26, depth=0.12)
    for sx in (-1.0, 1.0):
        t3.add_fresnel_strobe_beacon(a, center=(sx * 2.55, -9.85, 4.82), radius=0.11, height=0.24, emitter_mat="emi_amber")
        t3.add_gusset_bracket_rib(a, center=(sx * 3.6, -7.85, 5.45), length=0.68, height=0.58, thick=0.065, rot=(0.0, 0.0, -math.pi * 0.5))
        t3.add_ballistic_reactive_armor_tile(a, center=(sx * 5.4, -8.15, 2.2), width=1.15, height=0.72, thick=0.085)
        t3.add_recessed_hex_bolt_plate(a, center=(sx * 5.4, -8.05, 4.2), width=0.56, height=0.38, thick=0.028, rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_angled_louver_vent_grille(a, center=(sx * 2.6, -9.45, 8.85), width=2.2, height=0.62, depth=0.14, blade_count=4)
        for sy_d in (-1.0, 1.0):
            t3.add_machined_anchor_flange(a, center=(sx * 4.4, sy_d * 3.8 + 1.2, 10.62), outer_r=0.55, inner_r=0.30, height=0.11, bolt_count=8)
    # -X Slurry Manifold Tier-3 elbows, valves, cooling fins & braided hoses + +X crusher frame detail
    t3.add_flanged_pipe_elbow_manifold(a, center=(-8.6, +3.6, 2.4), pipe_r=0.16, bend_r=0.36, rot=(0.0, 0.0, math.pi))
    t3.add_rotary_handwheel_valve(a, center=(-9.02, +1.2, 3.5), radius=0.24, rot=(0.0, -math.pi * 0.5, 0.0))
    t3.add_cooling_fin_heatsink_block(a, center=(-8.55, +1.8, 1.45), width=1.35, depth=0.22, height=0.68, fin_count=12, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_braided_hose_loom(
        a, p0=(-8.6, -2.0, 3.5), p1=(-9.1, -0.8, 3.2), p2=(-9.1, +0.4, 2.8), p3=(-8.6, +1.6, 2.4),
        radius=0.048, strands=2, n_clamps=3,
    )
    t3.add_angled_louver_vent_grille(a, center=(+7.85, -3.6, 3.2), width=2.2, height=1.25, depth=0.16, blade_count=6, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -6.95, 10.82), length=10.8, width=0.36, height=0.10, joints=3)
    t3.add_rivet_seam_strip(a, p0=(-7.2, +7.6, 0.6), p1=(+7.2, +7.6, 0.6), width=0.11, pitch=0.45, up=(0.0, 1.0, 0.0))


# ===========================================================================
# COMPLETE 12-MODULE REFINERY V3 REGISTRY
# ===========================================================================
RF3_CATALOG: list[dict[str, Any]] = [
    {"id": "rf3_cracker_monolith_150m",        "builder": build_rf3_cracker_monolith_150m,        "desc": "150m tapered brutalist hydro-cracking monolith tower w/ flaring ignition crown"},
    {"id": "rf3_smelter_bastion_96m",          "builder": build_rf3_smelter_bastion_96m,          "desc": "96m x 48m x 36m monolithic sloped smelter citadel w/ glowing slag louvers & cargo bay"},
    {"id": "rf3_straddle_gantry_crane_42m",    "builder": build_rf3_straddle_gantry_crane_42m,    "desc": "42m A-frame intermodal cargo straddle crane spanning 36m w/ spreader & cab"},
    {"id": "rf3_ore_conveyor_viaduct_48m",     "builder": build_rf3_ore_conveyor_viaduct_48m,     "desc": "48m enclosed armored ore-conveyor & triple-pipeline viaduct on concrete Y-piers"},
    {"id": "rf3_plasma_bore_headframe_56m",    "builder": build_rf3_plasma_bore_headframe_56m,    "desc": "56m deep-core plasma-bore derrick straddling glowing vertical mining shaft"},
    {"id": "rf3_cryo_tank_monolith_32m",       "builder": build_rf3_cryo_tank_monolith_32m,       "desc": "Twin 14m armored ribbed cryo-fuel spheres in brutalist containment bastion"},
    {"id": "rf3_cargo_pad_apron_36m",          "builder": build_rf3_cargo_pad_apron_36m,          "desc": "36m cantilevered octagonal freighter landing deck w/ trusses & sci-fi reticle"},
    {"id": "rf3_container_stack_block_16m",    "builder": build_rf3_container_stack_block_16m,    "desc": "Multi-tier chamfered sci-fi intermodal ISO cargo container cluster & pallet"},
    {"id": "rf3_ore_hopper_silo_24m",          "builder": build_rf3_ore_hopper_silo_24m,          "desc": "24m battered conical-trapezoidal ore storage hopper on braced H-legs w/ gates"},
    {"id": "rf3_smelter_hall_interior_40m",    "builder": build_rf3_smelter_hall_interior_40m,    "desc": "40m x 24m x 18m navigable Mega-Smelter & Cargo Loading Hall w/ crucible trough"},
    {"id": "rf3_refinery_control_bridge_20m",  "builder": build_rf3_refinery_control_bridge_20m,  "desc": "20m x 12m x 6.2m cantilevered Refinery Control Bridge w/ canted panoramic glass"},
    {"id": "rf3_frontier_drill_outpost_core_28m", "builder": build_rf3_frontier_drill_outpost_core_28m, "desc": "28m compact monolithic frontier deep-core drilling & ore-processing core"},
]
RF3_BY_ID: dict[str, dict[str, Any]] = {spec["id"]: spec for spec in RF3_CATALOG}


def build_refinery_v3_kit_cache(
    theme_mats: dict[str, bpy.types.Material] | None = None,
    *,
    part_ids: list[str] | None = None,
    export_dir: str | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, Any]]:
    """Builds, caches, and optionally exports Refinery v3 monumental modules (+ manifest)."""
    mats = theme_mats if theme_mats is not None else build_refinery_v3_materials("megarefinery")
    wanted = set(part_ids) if part_ids is not None else None
    specs = [s for s in RF3_CATALOG if wanted is None or s["id"] in wanted]
    cache: dict[str, bpy.types.Mesh] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    for idx, spec in enumerate(specs, 1):
        pid = spec["id"]
        t0 = time.time()
        rb = RefineryBuilder(pid)
        spec["builder"](rb)
        mesh = rb.finish(mats)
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
                f"[refinery_v3_kit] ({idx:02d}/{len(RF3_CATALOG):02d}) {pid:36s} | "
                f"{tris:7,d} tris | {size[0]:6.1f}x{size[1]:6.1f}x{size[2]:6.1f}m ({dt:.2f}s)",
                flush=True,
            )

    manifest = {
        "library": "SpaceGame_Refinery_V3_MonumentalKit",
        "version": "3.0",
        "module_count": len(manifest_parts),
        "total_unique_tris": total_tris,
        "avg_tris_per_module": round(total_tris / max(1, len(manifest_parts)), 1),
        "modules": manifest_parts,
    }

    if export_dir:
        mpath = os.path.join(export_dir, "refinery_v3_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[refinery_v3_kit] Manifest written: {mpath} "
                f"({len(manifest_parts)} modules, {total_tris:,d} total unique tris)",
                flush=True,
            )

    return cache, manifest


def build_industrial_heavy_variants_cache(
    mats: dict[str, bpy.types.Material],
    *,
    verbose: bool = True,
) -> dict[str, bpy.types.Mesh]:
    """Builds ONLY the 8 `industrial_heavy` `micro_kit_variants` Mesh datablocks using RefineryBuilder
    (ensures 100% solid donor geometry with zero dropped BMVert faces!)."""
    cache: dict[str, bpy.types.Mesh] = {}
    specs = [s for s in mkv.VARIANT_CATALOG if s["culture"] == "industrial_heavy"]
    for spec in specs:
        vid = spec["id"]
        vb = RefineryBuilder(vid)
        spec["builder"](vb)
        mesh = vb.finish(mats)
        cache[vid] = mesh
        if verbose:
            tris = mk._mesh_tri_count(mesh)
            print(f"[refinery_v3_kit] Variant {vid:44s} | {tris:6,d} tris", flush=True)
    return cache


def main() -> None:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = build_refinery_v3_materials("megarefinery")
    _, manifest = build_refinery_v3_kit_cache(mats, export_dir=RF3_OUT_DIR, verbose=True)
    print(
        f"[refinery_v3_kit] DONE in {time.time() - t0:.2f}s | "
        f"{manifest['module_count']} GLBs | {manifest['total_unique_tris']:,d} unique tris",
        flush=True,
    )


if __name__ == "__main__":
    main()

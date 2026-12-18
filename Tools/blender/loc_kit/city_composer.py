"""Data-Driven Multi-Planet Modular City Building & District Composer.

Every single building, tower, dome, skywalk, spaceport hangar, walkable concourse,
and multi-block city district in this module is assembled **100% by instancing Tier-1
components** from `city_components.py` (30 parts) and `atomic.py` (Pillar 2A parts).
ZERO monolithic hardcoded buildings exist here.

Features:
  1. `CITY_THEMES` — 4 planet/biome material palettes + procedural world-space weathering:
       - `vesper_highspire`  : Neo-arctic white composite, slate-titanium, cyan LEDs, warm gold
                               windows, world-up snow accumulation on ledges/roofs/plazas.
       - `kharis_sunreach`   : Sun-baked sandstone/ochre composite, weathered bronze-iron fins,
                               amber/teal louvers, windblown red-terracotta desert dust in crevices.
       - `arden_meridian`    : Temperate platinum-limestone, charcoal-slate, emerald glass, tungsten glow.
       - `pelagos_tidewatch` : Bright coastal ivory, marine-slate frames, turquoise coastal glass.
  2. `ComponentLibrary` — Builds each Tier-1 prototype mesh ONCE and spawns lightweight linked
     instances with per-theme object-level material overrides (satin-matte PBR + Wear + weathering).
  3. `BUILDING_RECIPES` + `assemble_building(...)` — 7 declarative recipes proving radically
     different skyscrapers & civic hubs emerge from recombining the exact same Tier-1 components:
       - `sovereign_hero_spire`    (iconic stepped microTech-bar hero spire, ~180+ instances)
       - `stepped_corporate_tower` (mechanical belts, sky balconies & starship landing pad)
       - `louvered_blade_tower`    (horizontal brise-soleil louvers, glass lift & slanted blade crown)
       - `needle_obs_tower`        (slender spire with 360-deg cantilevered observation ring)
       - `civic_dome_transit_hub`  (12x dome sectors + apex oculus + colonnade + viaduct dock)
       - `terraced_plaza_block`    (twin mid-rise blocks bridged mid-air by a glazed skywalk!)
       - `spaceport_hangar_complex`(monumental hangar portal + ribbed walls + starship pad apron)
  4. `assemble_district(...)` — Composes entire multi-block planet districts + maglev viaducts +
     mid-air skywalks + terraced plazas in seconds!
  5. `assemble_concourse_interior(...)` — Builds a grand walkable civic concourse hall purely
     from modular interior vault/column/mezzanine/monolith/bench + `atomic.py` components.
"""

from __future__ import annotations

import math
import os
import sys
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
for _p in (_THIS_DIR, _PARENT_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bpy  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from loc_kit.atomic import ATOMIC_PARTS, build_part as build_atomic_part  # noqa: E402
from loc_kit.city_components import (  # noqa: E402
    BAY_W,
    CITY_COMPONENTS,
    DOME_H,
    HANGAR_H,
    PIER_W,
    STORY_H,
    TIER_H,
    build_city_component,
)
from loc_kit.geom import MATERIAL_SPECS, TEX_DIR, _load_image_cached  # noqa: E402


# ==============================================================================================
# 1. BIOME / PLANET THEME SYSTEM (`CITY_THEMES`)
# ==============================================================================================

CITY_THEMES: Dict[str, dict] = {
    "vesper_highspire": {
        "display_name": "Highspire (Vesper — Neo-Arctic)",
        "weather_mode": "snow",
        "weather_color": (0.89, 0.93, 0.98),
        "weather_rough": 0.84,
        "weather_strength": 0.88,
        "tints": {
            "loc_white_cladding":   (0.92, 0.94, 0.98),
            "loc_dark_metal":       (0.13, 0.17, 0.23),
            "loc_industrial_steel": (0.50, 0.56, 0.64),
            "loc_concrete_deck":    (0.64, 0.68, 0.74),
            "loc_interior_finish":  (0.90, 0.89, 0.86),
            "loc_curtain_glass":    (0.24, 0.36, 0.48),
            "loc_glass_clear":      (0.22, 0.40, 0.52),
            "loc_trim_arch":        (0.92, 0.95, 1.00),
            "loc_emissive_cyan":    (0.16, 0.88, 1.00),
            "loc_emissive_warm":    (1.00, 0.84, 0.56),
            "loc_emissive_amber":   (1.00, 0.52, 0.10),
            "loc_emissive_beacon":  (1.00, 0.14, 0.06),
        },
        "window_emi_color": (1.00, 0.82, 0.52),
        "window_emi_strength": 3.4,
        "default_pier": "cc_pier_fin_white",
        "default_facade": "cc_facade_curtain_fin",
    },
    "kharis_sunreach": {
        "display_name": "Sunreach (Kharis — Terracotta Desert)",
        "weather_mode": "desert_dust",
        "weather_color": (0.62, 0.29, 0.16),
        "weather_rough": 0.92,
        "weather_strength": 0.78,
        "tints": {
            "loc_white_cladding":   (0.84, 0.67, 0.50),  # Sun-baked warm sandstone/ochre composite!
            "loc_dark_metal":       (0.28, 0.19, 0.14),  # Weathered dark bronze-iron!
            "loc_industrial_steel": (0.58, 0.42, 0.30),  # Burnished desert bronze!
            "loc_concrete_deck":    (0.72, 0.49, 0.35),  # Red-ochre desert stone!
            "loc_interior_finish":  (0.86, 0.76, 0.64),  # Warm travertine interior
            "loc_curtain_glass":    (0.20, 0.36, 0.38),  # Shaded desert teal-amber glass!
            "loc_glass_clear":      (0.22, 0.42, 0.40),
            "loc_trim_arch":        (0.92, 0.78, 0.62),
            "loc_emissive_cyan":    (0.16, 0.78, 0.72),  # Desert turquoise accent!
            "loc_emissive_warm":    (1.00, 0.74, 0.36),  # Warm solar-amber glow!
            "loc_emissive_amber":   (1.00, 0.42, 0.06),
            "loc_emissive_beacon":  (1.00, 0.16, 0.05),
        },
        "window_emi_color": (1.00, 0.74, 0.40),
        "window_emi_strength": 2.9,
        "default_pier": "cc_pier_buttress_dark",
        "default_facade": "cc_facade_louver_horiz",
    },
    "arden_meridian": {
        "display_name": "Meridian (Arden — Temperate)",
        "weather_mode": "temperate_moss",
        "weather_color": (0.24, 0.32, 0.22),
        "weather_rough": 0.86,
        "weather_strength": 0.42,
        "tints": {
            "loc_white_cladding":   (0.87, 0.86, 0.82),  # Warm platinum-limestone
            "loc_dark_metal":       (0.22, 0.25, 0.26),  # Charcoal architectural slate
            "loc_industrial_steel": (0.58, 0.60, 0.60),
            "loc_concrete_deck":    (0.68, 0.67, 0.63),
            "loc_interior_finish":  (0.90, 0.88, 0.84),
            "loc_curtain_glass":    (0.18, 0.38, 0.32),  # Emerald-tinted glass
            "loc_glass_clear":      (0.18, 0.40, 0.34),
            "loc_trim_arch":        (0.92, 0.91, 0.88),
            "loc_emissive_cyan":    (0.28, 0.90, 0.70),
            "loc_emissive_warm":    (1.00, 0.82, 0.50),
            "loc_emissive_amber":   (1.00, 0.54, 0.12),
            "loc_emissive_beacon":  (1.00, 0.16, 0.06),
        },
        "window_emi_color": (1.00, 0.84, 0.56),
        "window_emi_strength": 3.0,
        "default_pier": "cc_pier_fin_white",
        "default_facade": "cc_facade_curtain_fin",
    },
    "pelagos_tidewatch": {
        "display_name": "Tidewatch (Pelagos — Tropical Coastal)",
        "weather_mode": "coastal_salt",
        "weather_color": (0.86, 0.88, 0.86),
        "weather_rough": 0.78,
        "weather_strength": 0.35,
        "tints": {
            "loc_white_cladding":   (0.95, 0.94, 0.90),  # Bright sunlit coastal ivory
            "loc_dark_metal":       (0.18, 0.27, 0.35),  # Marine-slate aluminum
            "loc_industrial_steel": (0.54, 0.66, 0.74),
            "loc_concrete_deck":    (0.80, 0.79, 0.74),  # Warm coral-limestone plaza
            "loc_interior_finish":  (0.94, 0.93, 0.89),
            "loc_curtain_glass":    (0.14, 0.48, 0.54),  # Turquoise-teal coastal glass
            "loc_glass_clear":      (0.16, 0.56, 0.62),
            "loc_trim_arch":        (0.94, 0.96, 0.96),
            "loc_emissive_cyan":    (0.12, 0.86, 0.96),
            "loc_emissive_warm":    (1.00, 0.90, 0.68),
            "loc_emissive_amber":   (1.00, 0.58, 0.14),
            "loc_emissive_beacon":  (1.00, 0.18, 0.08),
        },
        "window_emi_color": (1.00, 0.90, 0.66),
        "window_emi_strength": 2.6,
        "default_pier": "cc_pier_fin_white",
        "default_facade": "cc_facade_balcony_bay",
    },
}

# Satin-matte realistic PBR roughness & metallic overrides (eliminates glossy plastic look!)
SATIN_ROUGH_RANGES: Dict[str, Tuple[float, float, Optional[float]]] = {
    # slot_name: (rough_min, rough_max, metallic_override_or_None)
    "loc_white_cladding":   (0.44, 0.64, 0.08),
    "loc_dark_metal":       (0.36, 0.54, 0.80),
    "loc_industrial_steel": (0.40, 0.60, 0.74),
    "loc_concrete_deck":    (0.80, 0.94, 0.00),
    "loc_interior_finish":  (0.44, 0.62, 0.04),
    "loc_trim_arch":        (0.42, 0.60, 0.52),
    "loc_curtain_glass":    (0.06, 0.14, 0.18),
    "loc_glass_clear":      (0.05, 0.08, 0.08),
}

WEATHERABLE_SLOTS = {
    "loc_white_cladding",
    "loc_dark_metal",
    "loc_industrial_steel",
    "loc_concrete_deck",
}


def build_themed_materials(theme_name: str = "vesper_highspire", load_textures: bool = True) -> Dict[str, bpy.types.Material]:
    """Creates or returns upgraded Cycles PBR materials for the requested planet/biome theme.

    Enhances Tier-0 2K PBR maps with:
      - Realistic satin-matte roughness clamping (zero glossy plastic!)
      - Vertex-color 'Wear' (R=edge highlight, G=crevice grime)
      - Procedural world-space biome weathering (snow on up-facing ledges for Vesper,
        windblown red-terracotta dust in crevices & ledges for Kharis, etc.)
      - Crisp DirectX-flipped 2K normal maps + subtle fine micro-bump detail.
    """
    theme = CITY_THEMES[theme_name]
    tints = theme["tints"]
    w_mode = theme["weather_mode"]
    w_col = theme["weather_color"]
    w_rough = theme["weather_rough"]
    w_str = theme["weather_strength"]

    mats: Dict[str, bpy.types.Material] = {}

    for slot_name, spec in MATERIAL_SPECS.items():
        mat_key = f"{slot_name}__{theme_name}"
        existing = bpy.data.materials.get(mat_key)
        if existing is not None:
            mats[slot_name] = existing
            continue

        mat = bpy.data.materials.new(mat_key)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        tint = tints.get(slot_name, spec["tint"])
        r_min, r_max, metal_ovr = SATIN_ROUGH_RANGES.get(slot_name, (spec["rough"], spec["rough"], spec["metal"]))
        metal_val = spec["metal"] if metal_ovr is None else metal_ovr

        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (920, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (620, 0)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        bsdf.inputs["Base Color"].default_value = (*tint, 1.0)
        bsdf.inputs["Metallic"].default_value = metal_val
        bsdf.inputs["Roughness"].default_value = 0.5 * (r_min + r_max)
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.42 if slot_name != "loc_curtain_glass" else 0.72
        if "Alpha" in bsdf.inputs and spec["alpha"] < 0.99:
            bsdf.inputs["Alpha"].default_value = 0.36 if slot_name == "loc_glass_clear" else spec["alpha"]
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.35
                bsdf.inputs["Coat Roughness"].default_value = 0.04

        tex_set = spec["tex_set"]
        base_color_sock = None
        rough_sock = None
        metal_sock = None
        normal_sock = None

        if load_textures and tex_set is not None:
            col_path = os.path.join(TEX_DIR, f"{tex_set}_col.png")
            nor_path = os.path.join(TEX_DIR, f"{tex_set}_nor.png")
            orm_path = os.path.join(TEX_DIR, f"{tex_set}_orm.png")
            emi_path = os.path.join(TEX_DIR, f"{tex_set}_emi.png")

            tc = nt.nodes.new("ShaderNodeTexCoord")
            tc.location = (-1200, 0)
            mp = nt.nodes.new("ShaderNodeMapping")
            mp.location = (-1000, 0)
            sc = spec["uv_scale"]
            mp.inputs["Scale"].default_value = (sc, sc, 1.0)
            nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

            if os.path.exists(col_path):
                n_col = nt.nodes.new("ShaderNodeTexImage")
                n_col.location = (-740, 320)
                n_col.image = _load_image_cached(col_path, "sRGB")
                nt.links.new(mp.outputs["Vector"], n_col.inputs["Vector"])

                mix_t = nt.nodes.new("ShaderNodeMix")
                mix_t.data_type = "RGBA"
                mix_t.blend_type = "MULTIPLY"
                mix_t.location = (-460, 320)
                mix_t.inputs["Factor"].default_value = 1.0
                mix_t.inputs[7].default_value = (*tint, 1.0)
                nt.links.new(n_col.outputs["Color"], mix_t.inputs[6])
                base_color_sock = mix_t.outputs[2]

            if os.path.exists(orm_path):
                n_orm = nt.nodes.new("ShaderNodeTexImage")
                n_orm.location = (-740, 20)
                n_orm.image = _load_image_cached(orm_path, "Non-Color")
                nt.links.new(mp.outputs["Vector"], n_orm.inputs["Vector"])
                sep = nt.nodes.new("ShaderNodeSeparateColor")
                sep.location = (-480, 20)
                nt.links.new(n_orm.outputs["Color"], sep.inputs["Color"])

                # Remap green roughness cleanly into satin-matte realistic window
                mr_r = nt.nodes.new("ShaderNodeMapRange")
                mr_r.clamp = True
                mr_r.location = (-240, 60)
                mr_r.inputs["From Min"].default_value = 0.0
                mr_r.inputs["From Max"].default_value = 1.0
                mr_r.inputs["To Min"].default_value = r_min
                mr_r.inputs["To Max"].default_value = r_max
                nt.links.new(sep.outputs["Green"], mr_r.inputs["Value"])
                rough_sock = mr_r.outputs["Result"]

                if metal_ovr is None:
                    metal_sock = sep.outputs["Blue"]
                else:
                    # Multiply texture metal channel by theme/slot metal ceiling
                    m_mul = nt.nodes.new("ShaderNodeMath")
                    m_mul.operation = "MULTIPLY"
                    m_mul.location = (-240, -100)
                    m_mul.inputs[1].default_value = metal_val
                    nt.links.new(sep.outputs["Blue"], m_mul.inputs[0])
                    metal_sock = m_mul.outputs["Value"]

            if os.path.exists(nor_path):
                n_nor = nt.nodes.new("ShaderNodeTexImage")
                n_nor.location = (-740, -340)
                n_nor.image = _load_image_cached(nor_path, "Non-Color")
                nt.links.new(mp.outputs["Vector"], n_nor.inputs["Vector"])
                sep_n = nt.nodes.new("ShaderNodeSeparateColor")
                sep_n.location = (-500, -340)
                nt.links.new(n_nor.outputs["Color"], sep_n.inputs["Color"])
                inv_g = nt.nodes.new("ShaderNodeMath")
                inv_g.operation = "SUBTRACT"
                inv_g.location = (-340, -360)
                inv_g.inputs[0].default_value = 1.0
                nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])
                comb_n = nt.nodes.new("ShaderNodeCombineColor")
                comb_n.location = (-180, -340)
                nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
                nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
                nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])
                nmap = nt.nodes.new("ShaderNodeNormalMap")
                nmap.location = (20, -340)
                nmap.inputs["Strength"].default_value = 0.92 if slot_name != "loc_curtain_glass" else 0.45
                nt.links.new(comb_n.outputs["Color"], nmap.inputs["Color"])
                normal_sock = nmap.outputs["Normal"]

            if spec["emissive"] is not None and os.path.exists(emi_path):
                n_emi = nt.nodes.new("ShaderNodeTexImage")
                n_emi.location = (-740, -640)
                n_emi.image = _load_image_cached(emi_path, "sRGB")
                nt.links.new(mp.outputs["Vector"], n_emi.inputs["Vector"])
                if slot_name == "loc_curtain_glass":
                    mix_e = nt.nodes.new("ShaderNodeMix")
                    mix_e.data_type = "RGBA"
                    mix_e.blend_type = "MULTIPLY"
                    mix_e.location = (-200, -640)
                    mix_e.inputs["Factor"].default_value = 1.0
                    mix_e.inputs[7].default_value = (*theme["window_emi_color"], 1.0)
                    nt.links.new(n_emi.outputs["Color"], mix_e.inputs[6])
                    nt.links.new(mix_e.outputs[2], bsdf.inputs["Emission Color"])
                    bsdf.inputs["Emission Strength"].default_value = theme["window_emi_strength"]
                else:
                    nt.links.new(n_emi.outputs["Color"], bsdf.inputs["Emission Color"])
                    bsdf.inputs["Emission Strength"].default_value = spec["emi_strength"]
        elif spec["emissive"] is not None:
            bsdf.inputs["Emission Color"].default_value = (*tint, 1.0)
            bsdf.inputs["Emission Strength"].default_value = spec["emi_strength"]

        # -- Vertex-Color 'Wear' (Edge highlight + Crevice Grime) + World-Space Biome Weathering --
        if slot_name in WEATHERABLE_SLOTS and base_color_sock is not None:
            vcol = nt.nodes.new("ShaderNodeVertexColor")
            vcol.layer_name = "Wear"
            vcol.location = (-460, 560)
            sep_w = nt.nodes.new("ShaderNodeSeparateColor")
            sep_w.location = (-260, 560)
            nt.links.new(vcol.outputs["Color"], sep_w.inputs["Color"])

            # Crevice grime darkening from Wear.G
            grime_fac = nt.nodes.new("ShaderNodeMath")
            grime_fac.operation = "MULTIPLY"
            grime_fac.location = (-80, 520)
            grime_fac.inputs[1].default_value = 0.28
            nt.links.new(sep_w.outputs["Green"], grime_fac.inputs[0])

            mix_grime = nt.nodes.new("ShaderNodeMix")
            mix_grime.data_type = "RGBA"
            mix_grime.blend_type = "MIX"
            mix_grime.location = (80, 360)
            mix_grime.inputs[7].default_value = (0.14, 0.13, 0.12, 1.0) if w_mode != "desert_dust" else (0.34, 0.16, 0.10, 1.0)
            nt.links.new(grime_fac.outputs["Value"], mix_grime.inputs["Factor"])
            nt.links.new(base_color_sock, mix_grime.inputs[6])
            base_color_sock = mix_grime.outputs[2]

            # Subtle edge wear lift from Wear.R
            edge_fac = nt.nodes.new("ShaderNodeMath")
            edge_fac.operation = "MULTIPLY"
            edge_fac.location = (-80, 640)
            edge_fac.inputs[1].default_value = 0.12
            nt.links.new(sep_w.outputs["Red"], edge_fac.inputs[0])

            mix_edge = nt.nodes.new("ShaderNodeMix")
            mix_edge.data_type = "RGBA"
            mix_edge.blend_type = "ADD"
            mix_edge.location = (220, 420)
            mix_edge.inputs[7].default_value = (0.14, 0.14, 0.15, 1.0)
            nt.links.new(edge_fac.outputs["Value"], mix_edge.inputs["Factor"])
            nt.links.new(base_color_sock, mix_edge.inputs[6])
            base_color_sock = mix_edge.outputs[2]

            # World-Space Biome Weathering Mask (Snow on upward ledges OR Desert terracotta dust!)
            geom = nt.nodes.new("ShaderNodeNewGeometry")
            geom.location = (-460, 820)
            sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
            sep_n.location = (-260, 860)
            nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

            sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
            sep_p.location = (-260, 740)
            nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

            noise_w = nt.nodes.new("ShaderNodeTexNoise")
            noise_w.location = (-260, 980)
            noise_w.inputs["Scale"].default_value = 0.16
            noise_w.inputs["Detail"].default_value = 6.0
            noise_w.inputs["Roughness"].default_value = 0.62
            nt.links.new(geom.outputs["Position"], noise_w.inputs["Vector"])

            # Fine micro-grain bump for crisp close-up architectural realism
            noise_micro = nt.nodes.new("ShaderNodeTexNoise")
            noise_micro.location = (-180, -540)
            noise_micro.inputs["Scale"].default_value = 2.8
            noise_micro.inputs["Detail"].default_value = 5.0
            nt.links.new(geom.outputs["Position"], noise_micro.inputs["Vector"])
            if normal_sock is not None:
                bump_m = nt.nodes.new("ShaderNodeBump")
                bump_m.location = (260, -340)
                bump_m.inputs["Strength"].default_value = 0.08 if slot_name != "loc_concrete_deck" else 0.18
                bump_m.inputs["Distance"].default_value = 0.02
                nt.links.new(noise_micro.outputs["Fac"], bump_m.inputs["Height"])
                nt.links.new(normal_sock, bump_m.inputs["Normal"])
                normal_sock = bump_m.outputs["Normal"]

            # Perturbed Normal.Z upward mask
            n_pert = nt.nodes.new("ShaderNodeMath")
            n_pert.operation = "MULTIPLY_ADD"
            n_pert.location = (-60, 880)
            n_pert.inputs[1].default_value = 0.24
            nt.links.new(noise_w.outputs["Fac"], n_pert.inputs[0])
            nt.links.new(sep_n.outputs["Z"], n_pert.inputs[2])

            mr_up = nt.nodes.new("ShaderNodeMapRange")
            mr_up.clamp = True
            mr_up.location = (100, 880)
            mr_up.inputs["From Min"].default_value = 0.82 if w_mode == "snow" else 0.66
            mr_up.inputs["From Max"].default_value = 0.96
            mr_up.inputs["To Min"].default_value = 0.0
            mr_up.inputs["To Max"].default_value = w_str
            nt.links.new(n_pert.outputs["Value"], mr_up.inputs["Value"])
            weather_mask_sock = mr_up.outputs["Result"]

            if w_mode == "desert_dust":
                # Also accumulate windblown red-terracotta dust near lower heights (Z < 24 m) & crevices!
                mr_low = nt.nodes.new("ShaderNodeMapRange")
                mr_low.clamp = True
                mr_low.location = (100, 720)
                mr_low.inputs["From Min"].default_value = 0.0
                mr_low.inputs["From Max"].default_value = 26.0
                mr_low.inputs["To Min"].default_value = 0.44
                mr_low.inputs["To Max"].default_value = 0.05
                nt.links.new(sep_p.outputs["Z"], mr_low.inputs["Value"])

                mul_low = nt.nodes.new("ShaderNodeMath")
                mul_low.operation = "MULTIPLY"
                mul_low.location = (240, 740)
                nt.links.new(mr_low.outputs["Result"], mul_low.inputs[0])
                nt.links.new(noise_w.outputs["Fac"], mul_low.inputs[1])

                max_w = nt.nodes.new("ShaderNodeMath")
                max_w.operation = "MAXIMUM"
                max_w.location = (360, 820)
                nt.links.new(weather_mask_sock, max_w.inputs[0])
                nt.links.new(mul_low.outputs["Value"], max_w.inputs[1])
                weather_mask_sock = max_w.outputs["Value"]

            # Blend weather tint into Base Color, Roughness & reduce Metallic under snow/dust
            mix_wcol = nt.nodes.new("ShaderNodeMix")
            mix_wcol.data_type = "RGBA"
            mix_wcol.location = (400, 340)
            mix_wcol.inputs[7].default_value = (*w_col, 1.0)
            nt.links.new(weather_mask_sock, mix_wcol.inputs["Factor"])
            nt.links.new(base_color_sock, mix_wcol.inputs[6])
            base_color_sock = mix_wcol.outputs[2]

            if rough_sock is not None:
                mix_wr = nt.nodes.new("ShaderNodeMix")
                mix_wr.data_type = "FLOAT"
                mix_wr.location = (400, 80)
                mix_wr.inputs[3].default_value = w_rough
                nt.links.new(weather_mask_sock, mix_wr.inputs["Factor"])
                nt.links.new(rough_sock, mix_wr.inputs[2])
                rough_sock = mix_wr.outputs[0]

            if metal_sock is not None:
                mix_wm = nt.nodes.new("ShaderNodeMix")
                mix_wm.data_type = "FLOAT"
                mix_wm.location = (400, -100)
                mix_wm.inputs[3].default_value = 0.0
                nt.links.new(weather_mask_sock, mix_wm.inputs["Factor"])
                nt.links.new(metal_sock, mix_wm.inputs[2])
                metal_sock = mix_wm.outputs[0]

        if base_color_sock is not None:
            nt.links.new(base_color_sock, bsdf.inputs["Base Color"])
        if rough_sock is not None:
            nt.links.new(rough_sock, bsdf.inputs["Roughness"])
        if metal_sock is not None:
            nt.links.new(metal_sock, bsdf.inputs["Metallic"])
        if normal_sock is not None:
            nt.links.new(normal_sock, bsdf.inputs["Normal"])

        mats[slot_name] = mat

    return mats


# ==============================================================================================
# 2. COMPONENT PROTOTYPE LIBRARY & INSTANCER (ZERO DUPLICATE MESHES!)
# ==============================================================================================

# Pillar 2A `atomic.py` parts integrated into rooftops, plazas, spaceports & interiors
ATOMIC_USED_PARTS = (
    "int_concourse_floor",
    "int_ceiling_truss",
    "int_glass_partition",
    "int_modular_stairs",
    "int_elevator_frame",
    "int_ops_console_bank",
    "found_landing_pad_tile",
    "found_plaza_curb_edge",
    "roof_parapet_coping",
    "roof_skylight_atrium",
    "roof_exhaust_turbine",
    "roof_radar_mast",
    "roof_solar_radiator",
    "flair_hvac_chiller",
    "flair_wall_lightbox",
)


class ComponentLibrary:
    """Builds and caches prototype Tier-1 meshes (30 City + Pillar 2A Atomic) for rapid instancing."""

    def __init__(self, load_textures: bool = True) -> None:
        self.load_textures = load_textures
        self.meshes: Dict[str, bpy.types.Mesh] = {}
        self.tris: Dict[str, int] = {}
        self.theme_mats: Dict[str, Dict[str, bpy.types.Material]] = {}

    def get_theme_mats(self, theme_name: str) -> Dict[str, bpy.types.Material]:
        if theme_name not in self.theme_mats:
            self.theme_mats[theme_name] = build_themed_materials(theme_name, load_textures=self.load_textures)
        return self.theme_mats[theme_name]

    def get_mesh(self, part_name: str) -> bpy.types.Mesh:
        mesh = self.meshes.get(part_name)
        if mesh is not None:
            return mesh

        # Build prototype cleanly in active scene, keep its Mesh datablock, unlink temp objects
        if part_name in CITY_COMPONENTS:
            obj, col_obj, _ = build_city_component(part_name, load_textures=self.load_textures)
        elif part_name in ATOMIC_PARTS:
            obj, col_obj, _ = build_atomic_part(part_name, load_textures=self.load_textures)
        else:
            raise KeyError(f"Unknown Tier-1 component '{part_name}'")

        mesh = obj.data
        mesh.use_fake_user = True
        mesh.calc_loop_triangles()
        self.meshes[part_name] = mesh
        self.tris[part_name] = len(mesh.loop_triangles)

        # Remove temporary build objects so scene stays clean
        bpy.data.objects.remove(obj, do_unlink=True)
        if col_obj is not None:
            cmesh = col_obj.data
            bpy.data.objects.remove(col_obj, do_unlink=True)
            bpy.data.meshes.remove(cmesh)

        return mesh

    def spawn(
        self,
        part_name: str,
        parent: Optional[bpy.types.Object],
        loc: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        yaw_deg: float = 0.0,
        scale: Tuple[float, float, float] = (1.0, 1.0, 1.0),
        theme: Optional[str] = None,
        counter: Optional[Counter] = None,
    ) -> bpy.types.Object:
        """Instantiates one Tier-1 component mesh with optional per-theme material override."""
        mesh = self.get_mesh(part_name)
        obj = bpy.data.objects.new(f"inst_{part_name}", mesh)
        obj.location = Vector(loc)
        obj.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
        obj.scale = Vector(scale)
        bpy.context.scene.collection.objects.link(obj)
        if parent is not None:
            obj.parent = parent

        if theme is not None:
            tmats = self.get_theme_mats(theme)
            for idx, m_orig in enumerate(mesh.materials):
                if m_orig is None:
                    continue
                base_slot = m_orig.name.split("__")[0]
                if base_slot in tmats:
                    obj.material_slots[idx].link = "OBJECT"
                    obj.material_slots[idx].material = tmats[base_slot]

        if counter is not None:
            counter[part_name] += 1
        return obj


# ==============================================================================================
# 3. DECLARATIVE BUILDING RECIPES (100% INSTANCED FROM TIER-1 COMPONENTS!)
# ==============================================================================================

BUILDING_RECIPES: Dict[str, dict] = {
    "sovereign_hero_spire": {
        "kind": "tower",
        "label": "SOVEREIGN HERO SPIRE",
        "plinth": {"nx": 5, "ny": 5, "stairs": True},
        "tiers": [
            # Grand double-height lobby & colonnade podium (4x4 bays -> 36x36m)
            {
                "nx": 4, "ny": 4, "levels": 1,
                "pier": "cc_pier_fin_white",
                "facade": "cc_colonnade_bay",
                "front_center_facade": "cc_lobby_arch_bay",
                "has_belt": False, "has_setback_ledge": True,
            },
            # Lower skyscraper shaft (3x3 bays -> 28x28m, 4 double-height tiers = 28.8m)
            {
                "nx": 3, "ny": 3, "levels": 4,
                "pier": "cc_pier_fin_white",
                "facade": "cc_facade_curtain_fin",
                "alt_facade": "cc_facade_armored_bay",
                "balcony_level": 2,
                "has_belt": True, "has_setback_ledge": True,
            },
            # Mid skyscraper shaft (2x2 bays -> 20x20m, 6 double-height tiers = 43.2m)
            {
                "nx": 2, "ny": 2, "levels": 6,
                "pier": "cc_pier_fin_white",
                "facade": "cc_facade_curtain_fin",
                "balcony_level": 3,
                "has_belt": True, "has_setback_ledge": True,
            },
            # Upper executive spire shaft (1x1 bays -> 12x12m, 4 double-height tiers = 28.8m)
            {
                "nx": 1, "ny": 1, "levels": 4,
                "pier": "cc_pier_buttress_dark",
                "facade": "cc_facade_curtain_fin",
                "has_belt": True, "has_setback_ledge": False,
            },
        ],
        "crown": "sovereign_fins",
    },
    "stepped_corporate_tower": {
        "kind": "tower",
        "label": "CORPORATE STARPORT TOWER",
        "plinth": {"nx": 4, "ny": 3, "stairs": False},
        "tiers": [
            {
                "nx": 3, "ny": 2, "levels": 1,
                "pier": "cc_pier_buttress_dark",
                "facade": "cc_colonnade_bay",
                "front_center_facade": "cc_lobby_arch_bay",
                "has_belt": False, "has_setback_ledge": True,
            },
            {
                "nx": 3, "ny": 2, "levels": 4,
                "pier": "cc_pier_buttress_dark",
                "facade": "cc_facade_curtain_fin",
                "balcony_level": 2,
                "has_belt": True, "has_setback_ledge": True,
            },
            {
                "nx": 2, "ny": 2, "levels": 5,
                "pier": "cc_pier_fin_white",
                "facade": "cc_facade_balcony_bay",
                "alt_facade": "cc_facade_curtain_fin",
                "has_belt": True, "has_setback_ledge": False,
            },
        ],
        "crown": "helipad",
    },
    "louvered_blade_tower": {
        "kind": "tower",
        "label": "LOUVERED BLADE TOWER",
        "plinth": {"nx": 3, "ny": 3, "stairs": False},
        "tiers": [
            {
                "nx": 2, "ny": 2, "levels": 1,
                "pier": "cc_pier_buttress_dark",
                "lift_corner": 0,  # Panoramic glass elevator shaft running up NE corner!
                "facade": "cc_colonnade_bay",
                "front_center_facade": "cc_lobby_arch_bay",
                "has_belt": False, "has_setback_ledge": False,
            },
            {
                "nx": 2, "ny": 2, "levels": 4,
                "pier": "cc_pier_buttress_dark",
                "lift_corner": 0,
                "facade": "cc_facade_louver_horiz",
                "alt_facade": "cc_facade_armored_bay",
                "has_belt": True, "has_setback_ledge": False,
            },
            {
                "nx": 2, "ny": 2, "levels": 4,
                "pier": "cc_pier_buttress_dark",
                "lift_corner": 0,
                "facade": "cc_facade_louver_horiz",
                "has_belt": True, "has_setback_ledge": False,
            },
        ],
        "crown": "blade_slope",
    },
    "needle_obs_tower": {
        "kind": "tower",
        "label": "NEEDLE OBSERVATION SPIRE",
        "plinth": {"nx": 2, "ny": 2, "stairs": False},
        "tiers": [
            {
                "nx": 1, "ny": 1, "levels": 1,
                "pier": "cc_pier_fin_white",
                "lift_corner": 0,
                "facade": "cc_lobby_arch_bay",
                "has_belt": True, "has_setback_ledge": False,
            },
            {
                "nx": 1, "ny": 1, "levels": 7,
                "pier": "cc_pier_fin_white",
                "lift_corner": 0,
                "facade": "cc_facade_armored_bay",
                "alt_facade": "cc_facade_curtain_fin",
                "has_belt": True, "has_setback_ledge": False,
            },
        ],
        "crown": "obs_needle",
    },
    "civic_dome_transit_hub": {
        "kind": "dome_hub",
        "label": "CIVIC DOME TRANSIT HUB",
        "sectors": 12,
        "include_viaduct_stub": False,
    },
    "terraced_plaza_block": {
        "kind": "skywalk_plaza",
        "label": "SKYWALK PLAZA COMPLEX",
    },
    "spaceport_hangar_complex": {
        "kind": "spaceport_hangar",
        "label": "SPACEPORT HANGAR COMPLEX",
    },
}


# ----------------------------------------------------------------------------------------------
# Internal Watertight Modular Assembly Helpers
# ----------------------------------------------------------------------------------------------

def _cap_flat_deck(
    lib: ComponentLibrary,
    parent: bpy.types.Object,
    half_x: float,
    half_y: float,
    z_top: float,
    theme: str,
    counter: Counter,
    tile_part: str = "found_landing_pad_tile",
) -> None:
    """Watertight modular roof/terrace deck tiling using 4x4m Tier-1 atomic deck tiles."""
    nx4 = max(1, int(round((2.0 * half_x) / 4.0)))
    ny4 = max(1, int(round((2.0 * half_y) / 4.0)))
    sx = (2.0 * half_x) / (nx4 * 4.0)
    sy = (2.0 * half_y) / (ny4 * 4.0)
    step_x = 4.0 * sx
    step_y = 4.0 * sy
    for ix in range(nx4):
        for iy in range(ny4):
            cx = -half_x + (ix + 0.5) * step_x
            cy = -half_y + (iy + 0.5) * step_y
            lib.spawn(tile_part, parent, (cx, cy, z_top), yaw_deg=0.0, scale=(sx, sy, 0.35), theme=theme, counter=counter)


def _place_perimeter_ring(
    lib: ComponentLibrary,
    parent: bpy.types.Object,
    nx: int,
    ny: int,
    z: float,
    pier_part: str,
    facade_n: List[str],
    facade_s: List[str],
    facade_e: List[str],
    facade_w: List[str],
    theme: str,
    counter: Counter,
    lift_corner: Optional[int] = None,
    pier_scale_z: float = 1.0,
) -> None:
    """Snaps 4 corner piers + all N/S/E/W 8.0m facade bays cleanly on the exact architectural grid."""
    cx = nx * 4.0 + 2.0
    cy = ny * 4.0 + 2.0
    wall_x = nx * 4.0 + 2.8
    wall_y = ny * 4.0 + 2.8

    # 4 corner piers (NE=0, NW=1, SW=2, SE=3)
    corners = [
        (( cx,  cy, z),   0.0),
        ((-cx,  cy, z),  90.0),
        ((-cx, -cy, z), 180.0),
        (( cx, -cy, z), -90.0),
    ]
    for ci, (pos, yaw) in enumerate(corners):
        p_name = "cc_pier_glass_lift" if (lift_corner is not None and ci == lift_corner) else pier_part
        lib.spawn(p_name, parent, pos, yaw_deg=yaw, scale=(1.0, 1.0, pier_scale_z), theme=theme, counter=counter)

    # North (+Y, yaw=0) & South (-Y, yaw=180) bays
    for i in range(nx):
        bx = -nx * 4.0 + 4.0 + i * BAY_W
        lib.spawn(facade_n[i % len(facade_n)], parent, (bx,  wall_y, z), yaw_deg=0.0,   theme=theme, counter=counter)
        lib.spawn(facade_s[i % len(facade_s)], parent, (bx, -wall_y, z), yaw_deg=180.0, theme=theme, counter=counter)

    # East (+X, yaw=-90) & West (-X, yaw=+90) bays
    for j in range(ny):
        by = -ny * 4.0 + 4.0 + j * BAY_W
        lib.spawn(facade_e[j % len(facade_e)], parent, ( wall_x, by, z), yaw_deg=-90.0, theme=theme, counter=counter)
        lib.spawn(facade_w[j % len(facade_w)], parent, (-wall_x, by, z), yaw_deg=90.0,  theme=theme, counter=counter)


def _place_setback_cornice_ring(
    lib: ComponentLibrary,
    parent: bpy.types.Object,
    nx: int,
    ny: int,
    z: float,
    theme: str,
    counter: Counter,
) -> None:
    """Places chamfered `cc_setback_ledge` cornices around the entire top edge of a tier."""
    wall_x = nx * 4.0 + 3.0
    wall_y = ny * 4.0 + 3.0
    for i in range(nx):
        bx = -nx * 4.0 + 4.0 + i * BAY_W
        lib.spawn("cc_setback_ledge", parent, (bx,  wall_y, z), yaw_deg=0.0,   theme=theme, counter=counter)
        lib.spawn("cc_setback_ledge", parent, (bx, -wall_y, z), yaw_deg=180.0, theme=theme, counter=counter)
    for j in range(ny):
        by = -ny * 4.0 + 4.0 + j * BAY_W
        lib.spawn("cc_setback_ledge", parent, ( wall_x, by, z), yaw_deg=-90.0, theme=theme, counter=counter)
        lib.spawn("cc_setback_ledge", parent, (-wall_x, by, z), yaw_deg=90.0,  theme=theme, counter=counter)


def _place_plinth_grid(
    lib: ComponentLibrary,
    parent: bpy.types.Object,
    nx: int,
    ny: int,
    z: float,
    theme: str,
    counter: Counter,
    add_front_stairs: bool = False,
) -> None:
    """Tiles an nx x ny grid of `cc_plaza_plinth_8m` foundation decks."""
    for ix in range(nx):
        for iy in range(ny):
            px = (-nx * 0.5 + ix + 0.5) * BAY_W
            py = (-ny * 0.5 + iy + 0.5) * BAY_W
            lib.spawn("cc_plaza_plinth_8m", parent, (px, py, z), yaw_deg=0.0, theme=theme, counter=counter)
    if add_front_stairs:
        # Grand stepped staircase on -Y (front plaza approach) rising from z-3.6 to z
        stair_y = -(ny * 0.5) * BAY_W - 3.2
        lib.spawn("cc_civic_stair_wide", parent, (0.0, stair_y, z - STORY_H), yaw_deg=180.0, theme=theme, counter=counter)


# ----------------------------------------------------------------------------------------------
# Main Declarative Building Assembler
# ----------------------------------------------------------------------------------------------

def assemble_building(
    lib: ComponentLibrary,
    recipe_name: str,
    theme: str = "vesper_highspire",
    location: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw_deg: float = 0.0,
    parent: Optional[bpy.types.Object] = None,
    overrides: Optional[dict] = None,
    name_prefix: str = "",
) -> Tuple[bpy.types.Object, dict]:
    """Assembles a complete building 100% from instanced Tier-1 components.

    Supports biome-aware `overrides` (e.g. swapping tower facades to `cc_facade_louver_horiz`
    or piers to `cc_pier_buttress_dark` on desert planets!) so the exact same recipe adapts
    cleanly to any world.
    """
    base_recipe = BUILDING_RECIPES[recipe_name]
    overrides = overrides or {}
    kind = base_recipe["kind"]

    root_name = f"{name_prefix}{recipe_name}_{theme}"
    root = bpy.data.objects.new(root_name, None)
    root.location = Vector(location)
    root.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    bpy.context.scene.collection.objects.link(root)
    if parent is not None:
        root.parent = parent

    counter: Counter = Counter()
    max_z = 0.0

    if kind == "tower":
        max_z = _build_tower_from_recipe(lib, root, base_recipe, theme, counter, overrides)
    elif kind == "dome_hub":
        max_z = _build_dome_hub(lib, root, base_recipe, theme, counter, overrides)
    elif kind == "skywalk_plaza":
        max_z = _build_skywalk_plaza(lib, root, theme, counter, overrides)
    elif kind == "spaceport_hangar":
        max_z = _build_spaceport_hangar(lib, root, theme, counter, overrides)
    else:
        raise ValueError(f"Unknown recipe kind '{kind}'")

    total_instances = sum(counter.values())
    total_tris = sum(lib.tris.get(k, 0) * v for k, v in counter.items())
    stats = {
        "recipe": recipe_name,
        "label": base_recipe.get("label", recipe_name.upper()),
        "theme": theme,
        "total_instances": total_instances,
        "unique_components": len(counter),
        "total_tris": total_tris,
        "height_m": round(max_z, 1),
        "by_component": dict(sorted(counter.items())),
    }
    return root, stats


def _build_tower_from_recipe(
    lib: ComponentLibrary,
    root: bpy.types.Object,
    recipe: dict,
    theme: str,
    counter: Counter,
    overrides: dict,
) -> float:
    # Optional plaza plinth base
    plinth = recipe.get("plinth")
    if plinth and not overrides.get("skip_plinth", False):
        _place_plinth_grid(lib, root, plinth["nx"], plinth["ny"], 0.0, theme, counter, add_front_stairs=plinth.get("stairs", False))

    z = 0.0
    tiers = recipe["tiers"]
    facade_ovr = overrides.get("facade_override")
    pier_ovr = overrides.get("pier_override")

    last_nx, last_ny = 2, 2
    for t_idx, tier in enumerate(tiers):
        nx = tier["nx"]
        ny = tier["ny"]
        levels = tier["levels"]
        pier = pier_ovr if (pier_ovr and t_idx > 0) else tier["pier"]
        if pier_ovr and t_idx == 0 and tier["pier"] != "cc_pier_glass_lift":
            pier = pier_ovr
        lift_corner = tier.get("lift_corner")

        base_facade = tier["facade"]
        if facade_ovr and base_facade not in ("cc_colonnade_bay", "cc_lobby_arch_bay"):
            base_facade = facade_ovr
        alt_facade = tier.get("alt_facade", base_facade)
        if facade_ovr and alt_facade not in ("cc_colonnade_bay", "cc_lobby_arch_bay", "cc_facade_armored_bay"):
            alt_facade = facade_ovr
        front_center = tier.get("front_center_facade")
        balcony_lvl = tier.get("balcony_level")

        for lv in range(levels):
            f_n = [base_facade] * nx
            f_s = [base_facade] * nx
            f_e = [alt_facade if (lv % 2 == 1) else base_facade] * ny
            f_w = [alt_facade if (lv % 2 == 1) else base_facade] * ny

            # Hero ground lobby entrance on front (-Y) and rear (+Y) center bays
            if lv == 0 and front_center:
                mid_i = nx // 2
                f_s[mid_i] = front_center
                if nx >= 2 and nx % 2 == 0:
                    f_s[mid_i - 1] = front_center
                f_n[mid_i] = front_center

            # Feature sky-terrace balcony floor
            if balcony_lvl is not None and lv == balcony_lvl:
                f_s = ["cc_facade_balcony_bay"] * nx
                f_n = ["cc_facade_balcony_bay"] * nx

            _place_perimeter_ring(
                lib, root, nx, ny, z, pier,
                f_n, f_s, f_e, f_w,
                theme, counter, lift_corner=lift_corner,
            )
            z += TIER_H

        # Mechanical HVAC collar belt between tower tiers!
        if tier.get("has_belt", False):
            belt_row_x = ["cc_mech_collar_belt"] * nx
            belt_row_y = ["cc_mech_collar_belt"] * ny
            _place_perimeter_ring(
                lib, root, nx, ny, z, pier,
                belt_row_x, belt_row_x, belt_row_y, belt_row_y,
                theme, counter, lift_corner=lift_corner, pier_scale_z=0.5,
            )
            z += STORY_H

        # Watertight roof / setback terrace cap + chamfered setback cornice ledges!
        half_x = nx * 4.0 + 3.6
        half_y = ny * 4.0 + 3.6
        _cap_flat_deck(lib, root, half_x, half_y, z, theme, counter, tile_part="found_landing_pad_tile")
        if tier.get("has_setback_ledge", False):
            _place_setback_cornice_ring(lib, root, nx, ny, z - 0.12, theme, counter)

        last_nx, last_ny = nx, ny

    # --- Modular Tower Crown Assemblies (100% Tier-1 Components!) ---
    crown = overrides.get("crown_override", recipe.get("crown", "rooftop_mech"))
    top_hx = last_nx * 4.0 + 2.0
    top_hy = last_ny * 4.0 + 2.0

    if crown == "sovereign_fins":
        # 4 iconic sweeping `cc_crown_sovereign_fin` wings flanking the central spire!
        # Plus an upper setback crown penthouse tier + tall `cc_crown_spire_mast`!
        crown_pier = pier_ovr or "cc_pier_fin_white"
        crown_fac = facade_ovr or "cc_facade_curtain_fin"
        _place_perimeter_ring(
            lib, root, 1, 1, z, crown_pier,
            [crown_fac], [crown_fac],
            [crown_fac], [crown_fac],
            theme, counter,
        )
        _cap_flat_deck(lib, root, 7.6, 7.6, z + TIER_H, theme, counter)
        fin_off = 7.4
        for fx, fy, fyaw in (
            ( fin_off, 0.0, -90.0),
            (-fin_off, 0.0,  90.0),
            (0.0,  fin_off,   0.0),
            (0.0, -fin_off, 180.0),
        ):
            lib.spawn("cc_crown_sovereign_fin", root, (fx, fy, z), yaw_deg=fyaw, theme=theme, counter=counter)
        # Central beacon spire mast perched on top penthouse deck
        lib.spawn("cc_crown_spire_mast", root, (0.0, 0.0, z + TIER_H), yaw_deg=0.0, theme=theme, counter=counter)
        # Twin rooftop HVAC exhaust turbines & radar mast from Pillar 2A `atomic.py`!
        lib.spawn("roof_exhaust_turbine", root, (-4.2, -4.2, z + TIER_H), yaw_deg=0.0, theme=theme, counter=counter)
        lib.spawn("roof_radar_mast", root, (4.2, 4.2, z + TIER_H), yaw_deg=45.0, theme=theme, counter=counter)
        z += TIER_H + 34.0

    elif crown == "helipad":
        # Cantilevered rooftop starship landing pad deck (NO helicopter H!) + rooftop comms/turbines
        lib.spawn("cc_crown_helipad_deck", root, (0.0, 0.0, z), yaw_deg=0.0, theme=theme, counter=counter)
        lib.spawn("roof_radar_mast", root, (-7.8, 7.8, z), yaw_deg=-35.0, theme=theme, counter=counter)
        lib.spawn("roof_exhaust_turbine", root, (7.8, 7.8, z), yaw_deg=0.0, theme=theme, counter=counter)
        lib.spawn("roof_exhaust_turbine", root, (7.8, -7.8, z), yaw_deg=90.0, theme=theme, counter=counter)
        lib.spawn("roof_solar_radiator", root, (-7.8, -7.8, z), yaw_deg=180.0, theme=theme, counter=counter)
        z += 4.5

    elif crown == "blade_slope":
        # Sculpted slanted penthouse roof blades arrayed cleanly across the roof!
        for ix in range(last_nx):
            bx = -last_nx * 4.0 + 4.0 + ix * BAY_W
            lib.spawn("cc_crown_blade_slope", root, (bx,  3.8, z), yaw_deg=0.0, theme=theme, counter=counter)
            lib.spawn("cc_crown_blade_slope", root, (bx, -4.2, z), yaw_deg=0.0, scale=(1.0, 1.0, 0.55), theme=theme, counter=counter)
        lib.spawn("roof_solar_radiator", root, (-4.0, -7.6, z), yaw_deg=180.0, theme=theme, counter=counter)
        lib.spawn("roof_radar_mast", root, (4.8, -7.2, z), yaw_deg=0.0, theme=theme, counter=counter)
        z += 11.2

    elif crown == "obs_needle":
        # Iconic 360-deg cantilevered observation deck ring + upper shaft + tall spire needle!
        lib.spawn("cc_crown_obs_ring", root, (0.0, 0.0, z), yaw_deg=0.0, theme=theme, counter=counter)
        z += TIER_H
        _place_perimeter_ring(
            lib, root, 1, 1, z, "cc_pier_fin_white",
            ["cc_facade_curtain_fin"], ["cc_facade_curtain_fin"],
            ["cc_facade_curtain_fin"], ["cc_facade_curtain_fin"],
            theme, counter,
        )
        z += TIER_H
        _cap_flat_deck(lib, root, 7.2, 7.2, z, theme, counter)
        lib.spawn("cc_crown_spire_mast", root, (0.0, 0.0, z), yaw_deg=0.0, theme=theme, counter=counter)
        z += 34.0

    else:
        # Rooftop mechanical skylight atrium & HVAC turbines from Pillar 2A `atomic.py`
        lib.spawn("roof_skylight_atrium", root, (0.0, 0.0, z), yaw_deg=0.0, scale=(1.6, 1.6, 1.0), theme=theme, counter=counter)
        lib.spawn("roof_exhaust_turbine", root, (-top_hx * 0.55, top_hy * 0.55, z), yaw_deg=0.0, theme=theme, counter=counter)
        lib.spawn("roof_radar_mast", root, (top_hx * 0.55, -top_hy * 0.55, z), yaw_deg=30.0, theme=theme, counter=counter)
        z += 4.2

    return z


def _build_dome_hub(
    lib: ComponentLibrary,
    root: bpy.types.Object,
    recipe: dict,
    theme: str,
    counter: Counter,
    overrides: dict,
) -> float:
    # Terraced 5x5 civic plaza foundation deck beneath the 36m diameter geodesic dome!
    if not overrides.get("skip_plinth", False):
        _place_plinth_grid(lib, root, 5, 5, 0.0, theme, counter, add_front_stairs=True)

    # 12 radially arrayed 30-deg geodesic glass dome sectors locking seamlessly together!
    sectors = recipe.get("sectors", 12)
    for i in range(sectors):
        lib.spawn("cc_dome_rib_sector", root, (0.0, 0.0, 0.0), yaw_deg=i * (360.0 / sectors), theme=theme, counter=counter)

    # Central apex skylight oculus ring locking the 12 dome ribs together at Z = 13.75 m
    lib.spawn("cc_dome_apex_oculus", root, (0.0, 0.0, DOME_H - 0.80), yaw_deg=0.0, theme=theme, counter=counter)

    # 4 grand cardinal lobby entrance arches protruding cleanly from dome perimeter (N/S/E/W)
    for pos, yaw in (
        ((0.0, -18.2, 0.0), 180.0),
        ((0.0,  18.2, 0.0),   0.0),
        (( 18.2, 0.0, 0.0), -90.0),
        ((-18.2, 0.0, 0.0),  90.0),
    ):
        lib.spawn("cc_lobby_arch_bay", root, pos, yaw_deg=yaw, theme=theme, counter=counter)

    # Visible illuminated civic interior right inside the transparent glass dome!
    lib.spawn("cc_int_holo_monolith", root, (0.0, 0.0, 0.0), yaw_deg=0.0, theme=theme, counter=counter)
    for ang in (45.0, 135.0, 225.0, 315.0):
        rad = math.radians(ang)
        lib.spawn("cc_int_planter_bench", root, (math.cos(rad) * 8.5, math.sin(rad) * 8.5, 0.0), yaw_deg=ang + 90.0, theme=theme, counter=counter)
    for ix in (-2, -1, 0, 1, 2):
        for iy in (-2, -1, 0, 1, 2):
            if ix * ix + iy * iy <= 6:
                lib.spawn("int_concourse_floor", root, (ix * 4.0, iy * 4.0, 0.06), yaw_deg=0.0, theme=theme, counter=counter)

    return DOME_H + 5.0


def _build_skywalk_plaza(
    lib: ComponentLibrary,
    root: bpy.types.Object,
    theme: str,
    counter: Counter,
    overrides: dict,
) -> float:
    """Twin terraced mid-rise civic blocks bridged mid-air by a 16m glazed `cc_skywalk_span`!"""
    facade = overrides.get("facade_override", CITY_THEMES[theme]["default_facade"])
    pier = overrides.get("pier_override", CITY_THEMES[theme]["default_pier"])

    # Shared elevated civic plaza deck spanning 7x3 plinths (56 x 24 m) + twin grand staircases
    if not overrides.get("skip_plinth", False):
        _place_plinth_grid(lib, root, 7, 3, 0.0, theme, counter, add_front_stairs=True)

    # West Civic Block centered at X = -17.0 m (2x2 bays -> 20x20m, 4 tiers tall = 32.4 m)
    west_x = -17.0
    west_root = bpy.data.objects.new("skywalk_west_block", None)
    west_root.location = Vector((west_x, 0.0, 0.0))
    bpy.context.scene.collection.objects.link(west_root)
    west_root.parent = root

    z_w = 0.0
    _place_perimeter_ring(
        lib, west_root, 2, 2, z_w, pier,
        ["cc_colonnade_bay", "cc_colonnade_bay"],
        ["cc_lobby_arch_bay", "cc_colonnade_bay"],
        ["cc_colonnade_bay", "cc_colonnade_bay"],
        ["cc_colonnade_bay", "cc_colonnade_bay"],
        theme, counter,
    )
    z_w += TIER_H
    for lv in range(4):
        fb = "cc_facade_balcony_bay" if lv == 2 else facade
        _place_perimeter_ring(lib, west_root, 2, 2, z_w, pier, [fb, fb], [fb, fb], [facade, facade], [facade, facade], theme, counter)
        z_w += TIER_H
    _place_perimeter_ring(
        lib, west_root, 2, 2, z_w, pier,
        ["cc_mech_collar_belt"] * 2, ["cc_mech_collar_belt"] * 2,
        ["cc_mech_collar_belt"] * 2, ["cc_mech_collar_belt"] * 2,
        theme, counter, pier_scale_z=0.5,
    )
    z_w += STORY_H
    _cap_flat_deck(lib, west_root, 11.6, 11.6, z_w, theme, counter)
    _place_setback_cornice_ring(lib, west_root, 2, 2, z_w - 0.12, theme, counter)
    lib.spawn("roof_skylight_atrium", west_root, (0.0, 0.0, z_w), yaw_deg=0.0, scale=(2.0, 2.0, 1.0), theme=theme, counter=counter)
    lib.spawn("roof_solar_radiator", west_root, (-6.2, 6.2, z_w), yaw_deg=0.0, theme=theme, counter=counter)
    lib.spawn("roof_exhaust_turbine", west_root, (6.2, 6.2, z_w), yaw_deg=0.0, theme=theme, counter=counter)

    # East Civic Block centered at X = +17.0 m (2x2 bays -> 20x20m, 3 tiers tall = 25.2 m)
    east_x = 17.0
    east_root = bpy.data.objects.new("skywalk_east_block", None)
    east_root.location = Vector((east_x, 0.0, 0.0))
    bpy.context.scene.collection.objects.link(east_root)
    east_root.parent = root

    z_e = 0.0
    _place_perimeter_ring(
        lib, east_root, 2, 2, z_e, pier,
        ["cc_colonnade_bay", "cc_colonnade_bay"],
        ["cc_colonnade_bay", "cc_lobby_arch_bay"],
        ["cc_colonnade_bay", "cc_colonnade_bay"],
        ["cc_colonnade_bay", "cc_colonnade_bay"],
        theme, counter,
    )
    z_e += TIER_H
    for lv in range(3):
        fb = "cc_facade_balcony_bay" if lv == 1 else facade
        _place_perimeter_ring(lib, east_root, 2, 2, z_e, pier, [fb, fb], [fb, fb], [facade, facade], [facade, facade], theme, counter)
        z_e += TIER_H
    _cap_flat_deck(lib, east_root, 11.6, 11.6, z_e, theme, counter)
    _place_setback_cornice_ring(lib, east_root, 2, 2, z_e - 0.12, theme, counter)
    lib.spawn("cc_crown_blade_slope", east_root, (-4.0, 3.0, z_e), yaw_deg=0.0, theme=theme, counter=counter)
    lib.spawn("cc_crown_blade_slope", east_root, ( 4.0, 3.0, z_e), yaw_deg=0.0, theme=theme, counter=counter)
    lib.spawn("roof_radar_mast", east_root, (0.0, -5.8, z_e), yaw_deg=0.0, theme=theme, counter=counter)

    # Panoramic 16m enclosed glazed pedestrian skybridge connecting West (+X = -6.2) & East (-X = +6.2) at Z = 14.4 m!
    lib.spawn("cc_skywalk_span", root, (0.0, 0.0, TIER_H * 2.0), yaw_deg=0.0, scale=(0.86, 1.0, 1.0), theme=theme, counter=counter)
    # Courtyard planter benches in the plaza promenade beneath the skywalk
    lib.spawn("cc_int_planter_bench", root, (0.0, -4.5, 0.0), yaw_deg=0.0, theme=theme, counter=counter)
    lib.spawn("cc_int_planter_bench", root, (0.0,  4.5, 0.0), yaw_deg=0.0, theme=theme, counter=counter)

    return max(z_w + 3.5, z_e + 11.0)


def _build_spaceport_hangar(
    lib: ComponentLibrary,
    root: bpy.types.Object,
    theme: str,
    counter: Counter,
    overrides: dict,
) -> float:
    """Monumental spaceport hangar built 100% from hangar portals, ribbed walls, piers & starship pad apron."""
    # Apron foundation deck (5x5 plinths)
    if not overrides.get("skip_plinth", False):
        _place_plinth_grid(lib, root, 5, 5, 0.0, theme, counter, add_front_stairs=False)

    # Hangar structure: 3 bays wide (24m + piers = 32m) x 3 bays deep (24m + piers = 32m), height 10.8 m
    # Front (-Y): monumental 16m `cc_hangar_portal_bay` centered + flanking `cc_hangar_wall_bay`s
    wall_y = 14.8
    wall_x = 14.8
    lib.spawn("cc_hangar_portal_bay", root, (0.0, -wall_y, 0.0), yaw_deg=180.0, theme=theme, counter=counter)
    lib.spawn("cc_hangar_wall_bay", root, (-12.0, -wall_y, 0.0), yaw_deg=180.0, theme=theme, counter=counter)
    lib.spawn("cc_hangar_wall_bay", root, ( 12.0, -wall_y, 0.0), yaw_deg=180.0, theme=theme, counter=counter)

    # Rear (+Y), East (+X), West (-X) heavy ribbed hangar walls
    for bx in (-8.0, 0.0, 8.0):
        lib.spawn("cc_hangar_wall_bay", root, (bx, wall_y, 0.0), yaw_deg=0.0, theme=theme, counter=counter)
    for by in (-8.0, 0.0, 8.0):
        lib.spawn("cc_hangar_wall_bay", root, ( wall_x, by, 0.0), yaw_deg=-90.0, theme=theme, counter=counter)
        lib.spawn("cc_hangar_wall_bay", root, (-wall_x, by, 0.0), yaw_deg=90.0,  theme=theme, counter=counter)

    # 4 heavy dark corner structural buttresses scaled to 10.8m (1.5 * 7.2)
    for cx, cy, cyaw in ((14.0, 14.0, 0.0), (-14.0, 14.0, 90.0), (-14.0, -14.0, 180.0), (14.0, -14.0, -90.0)):
        lib.spawn("cc_pier_buttress_dark", root, (cx, cy, 0.0), yaw_deg=cyaw, scale=(1.0, 1.0, 1.5), theme=theme, counter=counter)

    # Watertight hangar roof deck + rooftop starship shuttle pad + ATC radar & HVAC turbines!
    _cap_flat_deck(lib, root, 15.6, 15.6, HANGAR_H, theme, counter, tile_part="found_landing_pad_tile")
    _place_setback_cornice_ring(lib, root, 3, 3, HANGAR_H - 0.12, theme, counter)
    lib.spawn("cc_crown_helipad_deck", root, (0.0, 0.0, HANGAR_H), yaw_deg=0.0, theme=theme, counter=counter)
    lib.spawn("roof_radar_mast", root, (-11.2, 10.5, HANGAR_H), yaw_deg=-25.0, theme=theme, counter=counter)
    lib.spawn("roof_exhaust_turbine", root, (11.2, 10.5, HANGAR_H), yaw_deg=0.0, theme=theme, counter=counter)
    lib.spawn("roof_exhaust_turbine", root, (11.2, -10.5, HANGAR_H), yaw_deg=0.0, theme=theme, counter=counter)
    lib.spawn("flair_hvac_chiller", root, (-11.2, -10.5, HANGAR_H), yaw_deg=90.0, theme=theme, counter=counter)

    return HANGAR_H + 5.5


# ==============================================================================================
# 4. WALKABLE GRAND INTERIOR CONCOURSE ASSEMBLER (100% MODULAR!)
# ==============================================================================================

def assemble_concourse_interior(
    lib: ComponentLibrary,
    theme: str = "vesper_highspire",
    location: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw_deg: float = 0.0,
) -> Tuple[bpy.types.Object, dict]:
    """Assembles a monumental walkable civic concourse hall purely from Tier-1 components:
    `cc_int_lobby_vault_rib`, `cc_int_atrium_column`, `cc_int_mezzanine_balcony`,
    `cc_int_holo_monolith`, `cc_int_planter_bench`, `cc_lobby_arch_bay`, `cc_colonnade_bay`,
    paired with Pillar 2A `atomic.py` floors, stairs, elevators, consoles, partitions & trusses!
    """
    root = bpy.data.objects.new(f"concourse_interior_{theme}", None)
    root.location = Vector(location)
    root.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    bpy.context.scene.collection.objects.link(root)

    counter: Counter = Counter()

    # 1. Ground Concourse Floor: 6x8 grid of `atomic.py` 4x4m `int_concourse_floor` (24m x 32m walkable hall!)
    for ix in range(-3, 3):
        for iy in range(-4, 4):
            lib.spawn("int_concourse_floor", root, ((ix + 0.5) * 4.0, (iy + 0.5) * 4.0, 0.0), theme=theme, counter=counter)

    # 2. Sweeping Vaulted Atrium Ceiling: 5x `cc_int_lobby_vault_rib` spaced every 6.4m along Y
    for ry in (-12.8, -6.4, 0.0, 6.4, 12.8):
        lib.spawn("cc_int_lobby_vault_rib", root, (0.0, ry, 0.0), yaw_deg=0.0, theme=theme, counter=counter)

    # 3. Sculpted Triple-Height Atrium Columns flanking the central nave
    for sx in (-7.4, 7.4):
        for cy in (-9.6, -3.2, 3.2, 9.6):
            lib.spawn("cc_int_atrium_column", root, (sx, cy, 0.0), yaw_deg=0.0, theme=theme, counter=counter)

    # 4. Cantilevered Interior Mezzanine Galleries at Z = 3.6 m along West (-X) and East (+X) flanks!
    for my in (-8.0, 0.0, 8.0):
        lib.spawn("cc_int_mezzanine_balcony", root, (-9.4, my, STORY_H), yaw_deg=-90.0, theme=theme, counter=counter)
        lib.spawn("cc_int_mezzanine_balcony", root, ( 9.4, my, STORY_H), yaw_deg= 90.0, theme=theme, counter=counter)
        # Side arcade ceiling trusses closing side aisles cleanly at Z = 7.2 m AND Z = 10.8 m (airtight!)
        for ty in (my - 2.0, my + 2.0):
            lib.spawn("int_ceiling_truss", root, (-10.0, ty, STORY_H * 2.0), theme=theme, counter=counter)
            lib.spawn("int_ceiling_truss", root, ( 10.0, ty, STORY_H * 2.0), theme=theme, counter=counter)
            lib.spawn("int_concourse_floor", root, (-10.0, ty, STORY_H * 3.0), theme=theme, counter=counter)
            lib.spawn("int_concourse_floor", root, ( 10.0, ty, STORY_H * 3.0), theme=theme, counter=counter)
    # Close upper side walls above mezzanine glass partitions (Z = 7.2..10.8 m) so zero exterior sky leaks!
    for ey in (-12.0, -4.0, 4.0, 12.0):
        lib.spawn("cc_facade_armored_bay", root, (-11.6, ey, STORY_H * 2.0), yaw_deg=-90.0, scale=(1.0, 1.0, 0.52), theme=theme, counter=counter)
        lib.spawn("cc_facade_armored_bay", root, ( 11.6, ey, STORY_H * 2.0), yaw_deg= 90.0, scale=(1.0, 1.0, 0.52), theme=theme, counter=counter)

    # 5. Side Enclosure Walls (Ground + Mezzanine levels): Elevator Bank, Glass Office Partitions & Cladding!
    # West wall (-X = -11.8 m): Elevator bank + glass executive lounges on mezzanine
    for ey in (-6.0, -2.0, 2.0, 6.0):
        lib.spawn("int_elevator_frame", root, (-11.6, ey, 0.0), yaw_deg=-90.0, theme=theme, counter=counter)
        lib.spawn("int_glass_partition", root, (-11.2, ey, STORY_H), yaw_deg=-90.0, theme=theme, counter=counter)
    for ey in (-10.0, 10.0):
        lib.spawn("cc_colonnade_bay", root, (-11.6, ey, 0.0), yaw_deg=-90.0, theme=theme, counter=counter)
        lib.spawn("cc_facade_curtain_fin", root, (-11.6, ey, STORY_H), yaw_deg=-90.0, theme=theme, counter=counter)

    # East wall (+X = +11.8 m): Colonnade shops + Operations/Ticketing Console Banks + Glass partitions
    for ey in (-8.0, 0.0, 8.0):
        lib.spawn("cc_colonnade_bay", root, (11.6, ey, 0.0), yaw_deg=90.0, theme=theme, counter=counter)
        lib.spawn("int_glass_partition", root, (11.2, ey - 2.0, STORY_H), yaw_deg=90.0, theme=theme, counter=counter)
        lib.spawn("int_glass_partition", root, (11.2, ey + 2.0, STORY_H), yaw_deg=90.0, theme=theme, counter=counter)
    lib.spawn("int_ops_console_bank", root, (9.6, -4.5, 0.0), yaw_deg=90.0, theme=theme, counter=counter)
    lib.spawn("int_ops_console_bank", root, (9.6,  4.5, 0.0), yaw_deg=90.0, theme=theme, counter=counter)

    # 6. Walkable Modular Stair Flights climbing from Concourse Z=0 up to Mezzanine Z=3.6 m!
    # Two half-storey flights (1.8 m each) on East & West rear corners
    lib.spawn("int_modular_stairs", root, (-8.8,  8.5, 0.0),       yaw_deg=180.0, theme=theme, counter=counter)
    lib.spawn("int_modular_stairs", root, (-8.8,  4.5, 1.8),       yaw_deg=180.0, theme=theme, counter=counter)
    lib.spawn("int_modular_stairs", root, ( 8.8,  8.5, 0.0),       yaw_deg=180.0, theme=theme, counter=counter)
    lib.spawn("int_modular_stairs", root, ( 8.8,  4.5, 1.8),       yaw_deg=180.0, theme=theme, counter=counter)

    # 7. Monumental Far End Wall (+Y = +15.8 m): Grand Glazed `cc_lobby_arch_bay` looking out onto the city plaza!
    lib.spawn("cc_lobby_arch_bay", root, ( 0.0, 15.6, 0.0), yaw_deg=0.0, theme=theme, counter=counter)
    lib.spawn("cc_colonnade_bay",  root, (-8.0, 15.6, 0.0), yaw_deg=0.0, theme=theme, counter=counter)
    lib.spawn("cc_colonnade_bay",  root, ( 8.0, 15.6, 0.0), yaw_deg=0.0, theme=theme, counter=counter)
    # Upper glazed clerestory transom above far entrance arch (Z = 7.2 m)
    lib.spawn("cc_facade_curtain_fin", root, ( 0.0, 15.6, TIER_H), yaw_deg=0.0, scale=(1.0, 1.0, 0.52), theme=theme, counter=counter)
    lib.spawn("cc_facade_curtain_fin", root, (-8.0, 15.6, TIER_H), yaw_deg=0.0, scale=(1.0, 1.0, 0.52), theme=theme, counter=counter)
    lib.spawn("cc_facade_curtain_fin", root, ( 8.0, 15.6, TIER_H), yaw_deg=0.0, scale=(1.0, 1.0, 0.52), theme=theme, counter=counter)

    # Rear enclosure wall behind camera (-Y = -15.8 m) so light bounces realistically
    for bx in (-8.0, 0.0, 8.0):
        lib.spawn("cc_colonnade_bay", root, (bx, -15.6, 0.0), yaw_deg=180.0, theme=theme, counter=counter)
        lib.spawn("cc_facade_armored_bay", root, (bx, -15.6, TIER_H), yaw_deg=180.0, scale=(1.0, 1.0, 0.52), theme=theme, counter=counter)

    # 8. Centerpiece Architectural Furniture: Holo Directory Monolith + Flanking Planter Benches!
    lib.spawn("cc_int_holo_monolith", root, (0.0, 2.5, 0.0), yaw_deg=0.0, theme=theme, counter=counter)
    lib.spawn("cc_int_planter_bench", root, (-4.4, -4.5, 0.0), yaw_deg=90.0, theme=theme, counter=counter)
    lib.spawn("cc_int_planter_bench", root, ( 4.4, -4.5, 0.0), yaw_deg=90.0, theme=theme, counter=counter)
    lib.spawn("cc_int_planter_bench", root, (-4.4,  9.2, 0.0), yaw_deg=90.0, theme=theme, counter=counter)
    lib.spawn("cc_int_planter_bench", root, ( 4.4,  9.2, 0.0), yaw_deg=90.0, theme=theme, counter=counter)

    total_instances = sum(counter.values())
    total_tris = sum(lib.tris.get(k, 0) * v for k, v in counter.items())
    return root, {
        "theme": theme,
        "total_instances": total_instances,
        "unique_components": len(counter),
        "total_tris": total_tris,
        "by_component": dict(sorted(counter.items())),
    }


# ==============================================================================================
# 5. FAST MULTI-PLANET CITY DISTRICT COMPOSER (`assemble_district`)
# ==============================================================================================

VESPER_DISTRICT_LAYOUT: dict = {
    "name": "highspire_district",
    "theme": "vesper_highspire",
    "plaza_blocks": [
        # Central waterfront & hero civic terrace plazas (center_x, center_y, nx, ny, z)
        (0.0, -8.0, 18, 12, 0.0),
        (-98.0, 14.0, 9, 9, 3.6),
        ( 98.0, 14.0, 9, 9, 3.6),
    ],
    "buildings": [
        # Center Hero Sovereign Spire
        {"recipe": "sovereign_hero_spire",     "loc": (   0.0,  36.0, 0.0), "yaw":   0.0},
        # Iconic Geodesic Civic Dome Transit Hub on foreground central plaza
        {"recipe": "civic_dome_transit_hub",   "loc": (   2.0, -24.0, 0.0), "yaw":   0.0, "overrides": {"skip_plinth": True}},
        # West & East flanking skyscrapers (connected mid-air to Hero Spire by skywalks!)
        {"recipe": "stepped_corporate_tower",  "loc": ( -48.0,  28.0, 0.0), "yaw":   6.0},
        {"recipe": "louvered_blade_tower",     "loc": (  44.0,  30.0, 0.0), "yaw":  -8.0, "overrides": {"facade_override": "cc_facade_curtain_fin", "pier_override": "cc_pier_fin_white"}},
        {"recipe": "needle_obs_tower",         "loc": ( -38.0,  88.0, 0.0), "yaw":  24.0},
        {"recipe": "needle_obs_tower",         "loc": (  46.0,  94.0, 0.0), "yaw": -30.0},
        {"recipe": "stepped_corporate_tower",  "loc": (-102.0,  62.0, 3.6), "yaw":  12.0, "overrides": {"crown_override": "blade_slope"}},
        {"recipe": "louvered_blade_tower",     "loc": ( 104.0,  64.0, 3.6), "yaw": -12.0},
        {"recipe": "terraced_plaza_block",     "loc": ( -98.0, -10.0, 3.6), "yaw":   6.0, "overrides": {"skip_plinth": True}},
        {"recipe": "terraced_plaza_block",     "loc": (  98.0, -10.0, 3.6), "yaw":  -6.0, "overrides": {"skip_plinth": True}},
        # Waterfront Spaceport Hangar Complexes flanking the transit viaduct
        {"recipe": "spaceport_hangar_complex", "loc": ( -84.0, -88.0, 0.0), "yaw":  12.0},
        {"recipe": "spaceport_hangar_complex", "loc": (  86.0, -88.0, 0.0), "yaw": -12.0},
    ],
    # Elevated Maglev Viaduct line sweeping across the waterfront promenade
    "viaduct": {"y": -58.0, "x_start": -136.0, "x_end": 136.0, "z_ground": 0.0},
    # Mid-air pedestrian skywalk bridges docking solidly into both flanking towers & Hero Spire!
    "skywalks": [
        {"loc": (-24.0, 32.0, 28.8), "yaw":  14.0, "scale_x": 1.32},
        {"loc": ( 24.0, 33.0, 36.0), "yaw": -12.0, "scale_x": 1.28},
    ],
}

KHARIS_DISTRICT_LAYOUT: dict = {
    "name": "sunreach_district",
    "theme": "kharis_sunreach",
    "plaza_blocks": [
        (0.0, -8.0, 18, 12, 0.0),
        (-98.0, 14.0, 9, 9, 3.6),
        ( 98.0, 14.0, 9, 9, 3.6),
    ],
    "buildings": [
        # EXACT SAME Tier-1 components — desert solar-louver & bronze-buttress architectural configuration!
        {"recipe": "sovereign_hero_spire",     "loc": (   0.0,  36.0, 0.0), "yaw":   0.0,
         "overrides": {"facade_override": "cc_facade_louver_horiz", "pier_override": "cc_pier_buttress_dark"}},
        {"recipe": "civic_dome_transit_hub",   "loc": (  -2.0, -24.0, 0.0), "yaw":  15.0, "overrides": {"skip_plinth": True}},
        {"recipe": "louvered_blade_tower",     "loc": ( -44.0,  28.0, 0.0), "yaw":   8.0},
        {"recipe": "stepped_corporate_tower",  "loc": (  48.0,  28.0, 0.0), "yaw":  -8.0,
         "overrides": {"facade_override": "cc_facade_louver_horiz", "pier_override": "cc_pier_buttress_dark"}},
        {"recipe": "needle_obs_tower",         "loc": (  44.0,  88.0, 0.0), "yaw": -20.0,
         "overrides": {"facade_override": "cc_facade_louver_horiz", "pier_override": "cc_pier_buttress_dark"}},
        {"recipe": "needle_obs_tower",         "loc": ( -42.0,  92.0, 0.0), "yaw":  24.0,
         "overrides": {"facade_override": "cc_facade_armored_bay", "pier_override": "cc_pier_buttress_dark"}},
        {"recipe": "terraced_plaza_block",     "loc": ( -98.0, -10.0, 3.6), "yaw":   6.0,
         "overrides": {"skip_plinth": True, "facade_override": "cc_facade_louver_horiz", "pier_override": "cc_pier_buttress_dark"}},
        {"recipe": "terraced_plaza_block",     "loc": (  98.0, -10.0, 3.6), "yaw":  -6.0,
         "overrides": {"skip_plinth": True, "facade_override": "cc_facade_louver_horiz", "pier_override": "cc_pier_buttress_dark"}},
        {"recipe": "louvered_blade_tower",     "loc": (-104.0,  62.0, 3.6), "yaw":  12.0},
        {"recipe": "stepped_corporate_tower",  "loc": ( 102.0,  64.0, 3.6), "yaw": -12.0,
         "overrides": {"facade_override": "cc_facade_louver_horiz", "pier_override": "cc_pier_buttress_dark", "crown_override": "blade_slope"}},
        {"recipe": "spaceport_hangar_complex", "loc": ( -84.0, -88.0, 0.0), "yaw":  10.0},
        {"recipe": "spaceport_hangar_complex", "loc": (  86.0, -88.0, 0.0), "yaw": -10.0},
    ],
    "viaduct": {"y": -58.0, "x_start": -136.0, "x_end": 136.0, "z_ground": 0.0},
    "skywalks": [
        {"loc": (-24.0, 32.0, 28.8), "yaw":  12.0, "scale_x": 1.28},
        {"loc": ( 24.0, 32.0, 36.0), "yaw": -14.0, "scale_x": 1.32},
    ],
}


def assemble_district(
    lib: ComponentLibrary,
    layout: dict,
    theme_override: Optional[str] = None,
) -> Tuple[bpy.types.Object, dict]:
    """Composes an entire multi-block planet city district purely by instancing Tier-1 components!"""
    theme = theme_override or layout["theme"]
    root = bpy.data.objects.new(f"district_{layout['name']}_{theme}", None)
    bpy.context.scene.collection.objects.link(root)

    total_counter: Counter = Counter()
    building_summaries = []

    # 1. Terraced Civic Plaza Decks (`cc_plaza_plinth_8m` + `cc_civic_stair_wide`)
    for cx, cy, nx, ny, z in layout.get("plaza_blocks", []):
        p_root = bpy.data.objects.new(f"plaza_{int(cx)}_{int(cy)}", None)
        p_root.location = Vector((cx, cy, z))
        bpy.context.scene.collection.objects.link(p_root)
        p_root.parent = root
        _place_plinth_grid(lib, p_root, nx, ny, 0.0, theme, total_counter, add_front_stairs=(z > 0.5))

    # 2. Declarative Modular Buildings
    for idx, bspec in enumerate(layout.get("buildings", [])):
        _, bstats = assemble_building(
            lib,
            bspec["recipe"],
            theme=theme,
            location=bspec["loc"],
            yaw_deg=bspec.get("yaw", 0.0),
            parent=root,
            overrides=bspec.get("overrides"),
            name_prefix=f"b{idx:02d}_",
        )
        for k, v in bstats["by_component"].items():
            total_counter[k] += v
        building_summaries.append({
            "recipe": bstats["recipe"],
            "instances": bstats["total_instances"],
            "height_m": bstats["height_m"],
        })

    # 3. Elevated Maglev Transit Viaduct Line (`cc_viaduct_pylon` + `cc_viaduct_deck`)
    viaduct = layout.get("viaduct")
    if viaduct:
        vy = viaduct["y"]
        vz = viaduct.get("z_ground", 0.0)
        x = viaduct["x_start"]
        x_end = viaduct["x_end"]
        step = 16.0
        while x <= x_end + 0.1:
            lib.spawn("cc_viaduct_pylon", root, (x, vy, vz), yaw_deg=0.0, theme=theme, counter=total_counter)
            if x + step <= x_end + 0.1:
                lib.spawn("cc_viaduct_deck", root, (x + step * 0.5, vy, vz + 10.0), yaw_deg=0.0, theme=theme, counter=total_counter)
            x += step

    # 4. Elevated Inter-Tower Skywalk Bridges (`cc_skywalk_span`)
    for sw in layout.get("skywalks", []):
        lib.spawn(
            "cc_skywalk_span",
            root,
            sw["loc"],
            yaw_deg=sw.get("yaw", 0.0),
            scale=(sw.get("scale_x", 1.0), 1.0, 1.0),
            theme=theme,
            counter=total_counter,
        )

    total_instances = sum(total_counter.values())
    total_tris = sum(lib.tris.get(k, 0) * v for k, v in total_counter.items())
    return root, {
        "district": layout["name"],
        "theme": theme,
        "buildings": len(building_summaries),
        "building_details": building_summaries,
        "total_instances": total_instances,
        "unique_components": len(total_counter),
        "total_tris": total_tris,
        "by_component": dict(sorted(total_counter.items())),
    }

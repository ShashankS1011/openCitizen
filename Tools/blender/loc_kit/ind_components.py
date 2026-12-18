"""Tier-1 Modular Industrial Component Library (26 High-Detail Hard-Surface Parts).

Pairs with Pillar 2A's 28 Tier-1 architectural parts (`loc_kit.atomic`) to form a
54-part modular surface construction system for SpaceGame's planetary outposts.

Categories (26 parts):
  1. Extraction & Derrick Modular Kit (7 parts):
     - ic_derrick_base_aframe   : Flanged I-beam quad A-frame base + 4 hydraulic stabilizers
     - ic_crucible_core_pit     : Hexagonal extraction core ring + 6 heat-shield petals + emitter
     - ic_truss_tower_6m        : 6m stackable X-braced open steel lattice mast w/ ladder
     - ic_column_segment_6m     : 6m smooth 36-seg bolted thermal/drill column + gauge pipes
     - ic_counterweight_pod     : Armored chamfered machinery/winch pod + hazard plates & louvers
     - ic_derrick_crown_jib     : Rooftop pulley crown + cantilevered yellow service jib + beacon
     - ic_exhaust_flare_stack   : Tall bolted refinery exhaust chimney + heat shields + flare cap
  2. Tank, Silo & Piping Modular Kit (7 parts):
     - ic_silo_plinth_base      : Battered octagonal concrete plinth (-4m skirt) + bolted steel ring
     - ic_silo_barrel_4m        : 4m stackable smooth 44-seg ribbed silo shell + sight gauge & hatch
     - ic_silo_dome_cap         : Smooth 48-seg pressure dome + arched cradle ribs + davit & relief valve
     - ic_silo_hopper_legs      : Conical discharge hopper + rotary gate valve + 6 X-braced legs
     - ic_catwalk_stair_flight  : Perforated anti-slip steel staircase (3.6m rise) + double handrails
     - ic_pipe_bridge_12m       : 12m overhead gusseted steel pipe-rack carrying 3 pipes + cable tray
     - ic_pump_manifold_skid    : Heavy booster pump skid w/ twin buffer tanks, valves & gauges
  3. Compound Decks, Freight & Landing Kit (6 parts):
     - ic_deck_slab_12m         : 12x12m heavy concrete compound deck tile (-4m retaining skirt)
     - ic_deck_trench_12m       : 12x12m deck tile w/ central recessed pipe trench & grating
     - ic_pad_blast_shield      : Hydraulic louvered jet-blast deflector wall w/ hazard stripes
     - ic_iso_container_6m      : Corrugated 6m ISO freight container w/ twist-locks & cam bars
     - ic_gantry_crane_bay      : Heavy portal gantry crane w/ I-beam trolley, hoist & strobes
     - ic_floodlight_mast       : 11m lattice yard floodlight tower w/ twin LED arrays & cabinet
  4. High-Detail Interior Operations & Industrial Prop Kit (6 parts):
     - ic_int_ergo_chair        : Sculpted 5-star caster ergonomic operator chair
     - ic_int_command_desk      : Bevelled angled console bay w/ keyboard, dual VESA monitors & loom
     - ic_int_holomap_table     : Octagonal tactical holomap pedestal w/ optics & 3D hologram
     - ic_int_server_rack       : 6-blade vented industrial server rack w/ status LEDs & wire tray
     - ic_int_workbench_tools   : Heavy steel workbench w/ vise, oscilloscope, bins & tool pegboard
     - ic_int_storage_pallet    : Industrial pallet w/ sealed crates, gas cylinders & lashing straps

Every component is built with:
  - Per-bucket ANGLE-limited Bevels + smooth shading + Weighted Normals
  - Real 2K PBR maps (_col, _nor DX->GL flipped, _orm AO/Rough/Metal, _emi)
  - Satin-matte weathered roughness + micro-grain bump (zero plastic shine)
  - Baked 'Wear' vertex colors (R=convex edge wear, G=crevice grime, B=accent mask)
  - Seamless 360-deg cylindrical UVs on silos/columns/pipes + exact trim_bands.json UVs
  - Individual visual GLB (<name>.glb), convex collision GLB (<name>_c.glb), and sockets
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
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

from loc_kit.geom import (  # noqa: E402
    BEVEL_BUCKETS,
    GRID_H,
    GRID_M,
    MATERIAL_SPECS as BASE_MATERIAL_SPECS,
    PROJECT,
    TEX_DIR,
    KitBuilder,
    _load_image_cached,
    clear_scene,
    export_glb,
    load_trim_bands,
)

IND_MOD_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "ind_modular")

# ---------------------------------------------------------------------------
# Semantic Weathered Satin-Matte Industrial 2K PBR Material Library
# (Designed to work both in neutral studio look and under any BiomeTheme!)
# ---------------------------------------------------------------------------
IC_MATERIAL_SPECS: dict[str, dict[str, Any]] = {}
for _k, _v in BASE_MATERIAL_SPECS.items():
    _copy = dict(_v)
    # Elevate satin-matte weathered realism on base architectural materials too
    if _k == "loc_white_cladding":
        _copy["rough"] = 0.48
        _copy["rough_bias"] = 0.14
        _copy["rough_scale"] = 1.12
    elif _k == "loc_industrial_steel":
        _copy["rough"] = 0.52
        _copy["rough_bias"] = 0.08
        _copy["rough_scale"] = 1.08
    elif _k == "loc_dark_metal":
        _copy["rough"] = 0.46
        _copy["rough_bias"] = 0.06
        _copy["rough_scale"] = 1.04
    elif _k == "loc_concrete_deck":
        _copy["rough"] = 0.88
        _copy["rough_bias"] = 0.08
        _copy["rough_scale"] = 1.05
    elif _k == "loc_glass_clear":
        _copy["tint"] = (0.12, 0.22, 0.28)
        _copy["rough"] = 0.05
        _copy["alpha"] = 0.28
    IC_MATERIAL_SPECS[_k] = _copy

IC_MATERIAL_SPECS.update({
    "ic_steel_primary": {
        "tex_set": "loc_industrial_steel", "uv_scale": 0.26, "tint": (0.48, 0.53, 0.58),
        "rough": 0.54, "rough_scale": 1.12, "rough_bias": 0.08, "metal": 0.62, "metal_scale": 0.78,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "ic_steel_heavy": {
        "tex_set": "loc_industrial_steel", "uv_scale": 0.34, "tint": (0.22, 0.24, 0.27),
        "rough": 0.50, "rough_scale": 1.06, "rough_bias": 0.07, "metal": 0.76, "metal_scale": 0.90,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "ic_cladding_shell": {
        "tex_set": "loc_white_cladding", "uv_scale": 0.24, "tint": (0.82, 0.83, 0.81),
        "rough": 0.52, "rough_scale": 1.18, "rough_bias": 0.14, "metal": 0.14, "metal_scale": 0.75,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocWhiteCladding",
    },
    "ic_accent_paint": {
        "tex_set": "loc_industrial_steel", "uv_scale": 0.32, "tint": (0.76, 0.34, 0.10),
        "rough": 0.54, "rough_scale": 1.14, "rough_bias": 0.12, "metal": 0.26, "metal_scale": 0.35,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "ic_safety_yellow": {
        "tex_set": "loc_industrial_steel", "uv_scale": 0.34, "tint": (0.88, 0.60, 0.07),
        "rough": 0.52, "rough_scale": 1.10, "rough_bias": 0.12, "metal": 0.14, "metal_scale": 0.20,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "ic_pipe_metal": {
        "tex_set": "loc_industrial_steel", "uv_scale": 0.36, "tint": (0.54, 0.38, 0.26),
        "rough": 0.56, "rough_scale": 1.15, "rough_bias": 0.08, "metal": 0.64, "metal_scale": 0.78,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "ic_chrome_piston": {
        "tex_set": "loc_industrial_steel", "uv_scale": 0.50, "tint": (0.86, 0.89, 0.92),
        "rough": 0.24, "rough_scale": 0.58, "rough_bias": 0.02, "metal": 0.94, "metal_scale": 1.0,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "ic_concrete_heavy": {
        "tex_set": "loc_concrete_deck", "uv_scale": 0.22, "tint": (0.62, 0.62, 0.60),
        "rough": 0.90, "rough_scale": 1.06, "rough_bias": 0.08, "metal": 0.0, "metal_scale": 0.0,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocConcreteDeck",
    },
    "ic_concrete_dark": {
        "tex_set": "loc_concrete_deck", "uv_scale": 0.28, "tint": (0.30, 0.31, 0.32),
        "rough": 0.92, "rough_scale": 1.08, "rough_bias": 0.08, "metal": 0.0, "metal_scale": 0.0,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocConcreteDeck",
    },
    "ic_cargo_paint": {
        "tex_set": "loc_industrial_steel", "uv_scale": 0.28, "tint": (0.36, 0.44, 0.32),
        "rough": 0.58, "rough_scale": 1.18, "rough_bias": 0.14, "metal": 0.22, "metal_scale": 0.28,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "ic_valve_red": {
        "tex_set": "loc_white_cladding", "uv_scale": 0.45, "tint": (0.68, 0.10, 0.07),
        "rough": 0.46, "rough_scale": 1.05, "rough_bias": 0.10, "metal": 0.22, "metal_scale": 0.40,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocWhiteCladding",
    },
    "ic_brass_fitting": {
        "tex_set": "loc_industrial_steel", "uv_scale": 0.55, "tint": (0.78, 0.62, 0.26),
        "rough": 0.36, "rough_scale": 0.80, "rough_bias": 0.04, "metal": 0.88, "metal_scale": 0.95,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "ic_rubber_matte": {
        "tex_set": "loc_interior_finish", "uv_scale": 0.90, "tint": (0.12, 0.13, 0.15),
        "rough": 0.78, "rough_scale": 1.35, "rough_bias": 0.22, "metal": 0.02, "metal_scale": 0.0,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocInteriorFinish",
    },
    "ic_screen_dark": {
        "tex_set": None, "uv_scale": 1.0, "tint": (0.015, 0.030, 0.045),
        "rough": 0.12, "metal": 0.12, "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocCurtainGlass",
    },
    "ic_core_emitter": {
        "tex_set": None, "uv_scale": 1.0, "tint": (1.0, 0.26, 0.03),
        "rough": 0.22, "metal": 0.0, "emissive": (1.0, 0.28, 0.03), "emi_strength": 15.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocEmissive_Amber",
    },
    "ic_holo_emitter": {
        "tex_set": None, "uv_scale": 1.0, "tint": (0.10, 0.86, 1.0),
        "rough": 0.12, "metal": 0.0, "emissive": (0.12, 0.88, 1.0), "emi_strength": 6.0, "alpha": 0.64,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocEmissive_Cyan",
    },
    "ic_flood_led": {
        "tex_set": None, "uv_scale": 1.0, "tint": (1.0, 0.95, 0.84),
        "rough": 0.18, "metal": 0.0, "emissive": (1.0, 0.94, 0.82), "emi_strength": 12.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocEmissive_Warm",
    },
})

IC_SLOT_NAMES = list(IC_MATERIAL_SPECS.keys())
IC_SLOT_INDEX = {name: i for i, name in enumerate(IC_SLOT_NAMES)}


def build_pbr_material(
    mat_name: str,
    spec: dict[str, Any],
    load_textures: bool = True,
    weather_overlay: dict[str, Any] | None = None,
    grime_color: tuple[float, float, float] = (0.34, 0.32, 0.30),
    grime_strength: float = 0.38,
    edge_wear_strength: float = 0.18,
    skip_overlay: bool = False,
) -> bpy.types.Material:
    """Builds a high-realism satin-matte 2K PBR Principled BSDF with Wear & optional Biome Weathering.

    weather_overlay (optional dict):
      - color: (r, g, b) of snow / volcanic ash / moss deposit
      - rough: float roughness of deposit (e.g. 0.86 for snow, 0.94 for ash)
      - metal: float metallic of deposit (0.0)
      - z_thresh: float minimum Normal.Z for upward-facing accumulation (e.g. 0.58)
      - strength: float blend strength [0..1]
      - noise_scale: float world-space noise scale
      - bottom_moss: optional dict for lower-Z damp/moss staining
    """
    mat = bpy.data.materials.get(mat_name)
    if mat is not None:
        return mat

    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    tint = spec["tint"]
    mat.diffuse_color = (tint[0], tint[1], tint[2], spec["alpha"])
    mat.metallic = spec["metal"]
    mat.roughness = spec["rough"]

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1080, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (740, 0)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.38 if spec["metal"] < 0.3 else 0.50
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Base Color"].default_value = (tint[0], tint[1], tint[2], 1.0)
    bsdf.inputs["Metallic"].default_value = spec["metal"]
    bsdf.inputs["Roughness"].default_value = spec["rough"]
    if "Alpha" in bsdf.inputs and spec["alpha"] < 0.99:
        bsdf.inputs["Alpha"].default_value = spec["alpha"]
        if "glass" in mat_name:
            if "IOR" in bsdf.inputs:
                bsdf.inputs["IOR"].default_value = 1.48
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.35

    tex_set = spec["tex_set"]
    col_out = None
    rough_out = None
    metal_out = None
    norm_out = None

    if load_textures and tex_set is not None:
        col_path = os.path.join(TEX_DIR, f"{tex_set}_col.png")
        nor_path = os.path.join(TEX_DIR, f"{tex_set}_nor.png")
        orm_path = os.path.join(TEX_DIR, f"{tex_set}_orm.png")
        emi_path = os.path.join(TEX_DIR, f"{tex_set}_emi.png")

        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-1220, 0)
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.location = (-1020, 0)
        sc = spec["uv_scale"]
        mp.inputs["Scale"].default_value = (sc, sc, 1.0)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

        # High-frequency procedural micro-grain for tactile non-plastic PBR variation
        n_grain = nt.nodes.new("ShaderNodeTexNoise")
        n_grain.location = (-780, -760)
        n_grain.inputs["Scale"].default_value = 18.0
        n_grain.inputs["Detail"].default_value = 8.0
        n_grain.inputs["Roughness"].default_value = 0.68
        nt.links.new(tc.outputs["Object"], n_grain.inputs["Vector"])

        # Vertex Color 'Wear' (R = convex edge wear, G = concave crevice grime)
        vcol = nt.nodes.new("ShaderNodeVertexColor")
        vcol.layer_name = "Wear"
        vcol.location = (-780, 560)
        sep_w = nt.nodes.new("ShaderNodeSeparateColor")
        sep_w.location = (-560, 560)
        nt.links.new(vcol.outputs["Color"], sep_w.inputs["Color"])

        if os.path.exists(col_path):
            n_col = nt.nodes.new("ShaderNodeTexImage")
            n_col.location = (-740, 280)
            n_col.image = _load_image_cached(col_path, "sRGB")
            nt.links.new(mp.outputs["Vector"], n_col.inputs["Vector"])
            col_out = n_col.outputs["Color"]

            if tint != (1.0, 1.0, 1.0):
                mix_t = nt.nodes.new("ShaderNodeMix")
                mix_t.data_type = "RGBA"
                mix_t.blend_type = "MULTIPLY"
                mix_t.location = (-440, 280)
                mix_t.inputs["Factor"].default_value = 1.0
                mix_t.inputs[7].default_value = (tint[0], tint[1], tint[2], 1.0)
                nt.links.new(col_out, mix_t.inputs[6])
                col_out = mix_t.outputs[2]

        if os.path.exists(orm_path):
            n_orm = nt.nodes.new("ShaderNodeTexImage")
            n_orm.location = (-740, -40)
            n_orm.image = _load_image_cached(orm_path, "Non-Color")
            nt.links.new(mp.outputs["Vector"], n_orm.inputs["Vector"])
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            sep.location = (-480, -40)
            nt.links.new(n_orm.outputs["Color"], sep.inputs["Color"])

            if col_out is not None:
                mix_ao = nt.nodes.new("ShaderNodeMix")
                mix_ao.data_type = "RGBA"
                mix_ao.blend_type = "MULTIPLY"
                mix_ao.location = (-220, 280)
                mix_ao.inputs["Factor"].default_value = 0.72
                nt.links.new(col_out, mix_ao.inputs[6])
                nt.links.new(sep.outputs["Red"], mix_ao.inputs[7])
                col_out = mix_ao.outputs[2]

            # Satin-matte weathered roughness: scale + bias + subtle micro-grain + edge-wear polish
            r_sock = sep.outputs["Green"]
            rough_scale = spec.get("rough_scale", 1.0)
            rough_bias = spec.get("rough_bias", 0.0)
            if abs(rough_scale - 1.0) > 1e-3 or abs(rough_bias) > 1e-3:
                m_r = nt.nodes.new("ShaderNodeMath")
                m_r.operation = "MULTIPLY_ADD"
                m_r.use_clamp = True
                m_r.location = (-200, -40)
                m_r.inputs[1].default_value = rough_scale
                m_r.inputs[2].default_value = rough_bias
                nt.links.new(r_sock, m_r.inputs[0])
                r_sock = m_r.outputs["Value"]

            # Add subtle micro-grain variation (+/- 0.04) to eliminate flat CG sheen
            g_shift = nt.nodes.new("ShaderNodeMapRange")
            g_shift.location = (-200, -200)
            g_shift.inputs["From Min"].default_value = 0.0
            g_shift.inputs["From Max"].default_value = 1.0
            g_shift.inputs["To Min"].default_value = -0.035
            g_shift.inputs["To Max"].default_value = 0.045
            nt.links.new(n_grain.outputs["Fac"], g_shift.inputs["Value"])

            r_add = nt.nodes.new("ShaderNodeMath")
            r_add.operation = "ADD"
            r_add.use_clamp = True
            r_add.location = (0, -40)
            nt.links.new(r_sock, r_add.inputs[0])
            nt.links.new(g_shift.outputs["Result"], r_add.inputs[1])
            rough_out = r_add.outputs["Value"]

            m_sock = sep.outputs["Blue"]
            metal_scale = spec.get("metal_scale", 1.0)
            if abs(metal_scale - 1.0) > 1e-3:
                m_m = nt.nodes.new("ShaderNodeMath")
                m_m.operation = "MULTIPLY"
                m_m.use_clamp = True
                m_m.location = (-200, -340)
                m_m.inputs[1].default_value = metal_scale
                nt.links.new(m_sock, m_m.inputs[0])
                m_sock = m_m.outputs["Value"]
            metal_out = m_sock

        # Apply Vertex Color Wear (crevice grime + metallic convex bevel chipping)
        if col_out is not None and tex_set != "loc_trim_arch":
            grime_fac = nt.nodes.new("ShaderNodeMath")
            grime_fac.operation = "MULTIPLY"
            grime_fac.location = (-220, 480)
            grime_fac.inputs[1].default_value = grime_strength
            nt.links.new(sep_w.outputs["Green"], grime_fac.inputs[0])

            mix_grime = nt.nodes.new("ShaderNodeMix")
            mix_grime.data_type = "RGBA"
            mix_grime.blend_type = "MULTIPLY"
            mix_grime.location = (20, 280)
            mix_grime.inputs[7].default_value = (grime_color[0], grime_color[1], grime_color[2], 1.0)
            nt.links.new(grime_fac.outputs["Value"], mix_grime.inputs["Factor"])
            nt.links.new(col_out, mix_grime.inputs[6])
            col_out = mix_grime.outputs[2]

            edge_fac = nt.nodes.new("ShaderNodeMath")
            edge_fac.operation = "MULTIPLY"
            edge_fac.location = (-220, 620)
            edge_fac.inputs[1].default_value = edge_wear_strength
            nt.links.new(sep_w.outputs["Red"], edge_fac.inputs[0])

            mix_edge = nt.nodes.new("ShaderNodeMix")
            mix_edge.data_type = "RGBA"
            mix_edge.blend_type = "SCREEN"
            mix_edge.location = (200, 280)
            mix_edge.inputs[7].default_value = (0.76, 0.79, 0.84, 1.0)
            nt.links.new(edge_fac.outputs["Value"], mix_edge.inputs["Factor"])
            nt.links.new(col_out, mix_edge.inputs[6])
            col_out = mix_edge.outputs[2]

        # Normal map (DX -> GL G flip) + subtle micro-grain tactile bump
        if os.path.exists(nor_path):
            n_nor = nt.nodes.new("ShaderNodeTexImage")
            n_nor.location = (-740, -480)
            n_nor.image = _load_image_cached(nor_path, "Non-Color")
            nt.links.new(mp.outputs["Vector"], n_nor.inputs["Vector"])
            sep_n = nt.nodes.new("ShaderNodeSeparateColor")
            sep_n.location = (-480, -480)
            nt.links.new(n_nor.outputs["Color"], sep_n.inputs["Color"])
            inv_g = nt.nodes.new("ShaderNodeMath")
            inv_g.operation = "SUBTRACT"
            inv_g.location = (-280, -500)
            inv_g.inputs[0].default_value = 1.0
            nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])
            comb_n = nt.nodes.new("ShaderNodeCombineColor")
            comb_n.location = (-100, -480)
            nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
            nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
            nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.location = (100, -480)
            nmap.inputs["Strength"].default_value = 0.96
            nt.links.new(comb_n.outputs["Color"], nmap.inputs["Color"])

            bump_micro = nt.nodes.new("ShaderNodeBump")
            bump_micro.location = (290, -480)
            bump_micro.inputs["Strength"].default_value = 0.08 if tex_set != "loc_concrete_deck" else 0.20
            bump_micro.inputs["Distance"].default_value = 0.008
            nt.links.new(n_grain.outputs["Fac"], bump_micro.inputs["Height"])
            nt.links.new(nmap.outputs["Normal"], bump_micro.inputs["Normal"])
            norm_out = bump_micro.outputs["Normal"]

        # World-space Biome Weathering Overlay (Snow on Hale, Volcanic Ash on Cinder, Moss/Grime on Arden!)
        if weather_overlay and not skip_overlay and col_out is not None and tex_set != "loc_curtain_glass":
            geom_node = nt.nodes.new("ShaderNodeNewGeometry")
            geom_node.location = (-340, 860)
            sep_gn = nt.nodes.new("ShaderNodeSeparateXYZ")
            sep_gn.location = (-140, 860)
            nt.links.new(geom_node.outputs["Normal"], sep_gn.inputs["Vector"])

            w_noise = nt.nodes.new("ShaderNodeTexNoise")
            w_noise.location = (-140, 1020)
            w_noise.inputs["Scale"].default_value = weather_overlay.get("noise_scale", 0.35)
            w_noise.inputs["Detail"].default_value = 8.0
            w_noise.inputs["Roughness"].default_value = 0.65
            nt.links.new(geom_node.outputs["Position"], w_noise.inputs["Vector"])

            # Modulate Normal.Z with patchy world-space noise
            n_shift = nt.nodes.new("ShaderNodeMapRange")
            n_shift.location = (60, 1020)
            n_shift.inputs["From Min"].default_value = 0.0
            n_shift.inputs["From Max"].default_value = 1.0
            n_shift.inputs["To Min"].default_value = -0.18
            n_shift.inputs["To Max"].default_value = 0.22
            nt.links.new(w_noise.outputs["Fac"], n_shift.inputs["Value"])

            nz_mod = nt.nodes.new("ShaderNodeMath")
            nz_mod.operation = "ADD"
            nz_mod.location = (220, 900)
            nt.links.new(sep_gn.outputs["Z"], nz_mod.inputs[0])
            nt.links.new(n_shift.outputs["Result"], nz_mod.inputs[1])

            z_th = weather_overlay.get("z_thresh", 0.62)
            mask_rng = nt.nodes.new("ShaderNodeMapRange")
            mask_rng.clamp = True
            mask_rng.location = (380, 900)
            mask_rng.inputs["From Min"].default_value = z_th
            mask_rng.inputs["From Max"].default_value = min(0.99, z_th + 0.20)
            mask_rng.inputs["To Min"].default_value = 0.0
            mask_rng.inputs["To Max"].default_value = weather_overlay.get("strength", 0.85)
            nt.links.new(nz_mod.outputs["Value"], mask_rng.inputs["Value"])

            ov_col = weather_overlay["color"]
            mix_ov = nt.nodes.new("ShaderNodeMix")
            mix_ov.data_type = "RGBA"
            mix_ov.location = (440, 280)
            mix_ov.inputs[7].default_value = (ov_col[0], ov_col[1], ov_col[2], 1.0)
            nt.links.new(mask_rng.outputs["Result"], mix_ov.inputs["Factor"])
            nt.links.new(col_out, mix_ov.inputs[6])
            col_out = mix_ov.outputs[2]

            if rough_out is not None:
                mix_or = nt.nodes.new("ShaderNodeMix")
                mix_or.data_type = "FLOAT"
                mix_or.location = (440, -40)
                mix_or.inputs["B"].default_value = weather_overlay.get("rough", 0.88)
                nt.links.new(mask_rng.outputs["Result"], mix_or.inputs["Factor"])
                nt.links.new(rough_out, mix_or.inputs["A"])
                rough_out = mix_or.outputs["Result"]

            if metal_out is not None:
                mix_om = nt.nodes.new("ShaderNodeMix")
                mix_om.data_type = "FLOAT"
                mix_om.location = (440, -220)
                mix_om.inputs["B"].default_value = weather_overlay.get("metal", 0.0)
                nt.links.new(mask_rng.outputs["Result"], mix_om.inputs["Factor"])
                nt.links.new(metal_out, mix_om.inputs["A"])
                metal_out = mix_om.outputs["Result"]

            # Optional ground-proximity moss / damp base staining (e.g., Arden)
            bmoss = weather_overlay.get("bottom_moss")
            if bmoss:
                sep_pos = nt.nodes.new("ShaderNodeSeparateXYZ")
                sep_pos.location = (-140, 720)
                nt.links.new(geom_node.outputs["Position"], sep_pos.inputs["Vector"])

                m_z = nt.nodes.new("ShaderNodeMapRange")
                m_z.clamp = True
                m_z.location = (100, 720)
                m_z.inputs["From Min"].default_value = bmoss.get("z_high", 1.8)
                m_z.inputs["From Max"].default_value = bmoss.get("z_low", -0.6)
                m_z.inputs["To Min"].default_value = 0.0
                m_z.inputs["To Max"].default_value = bmoss.get("strength", 0.42)
                nt.links.new(sep_pos.outputs["Z"], m_z.inputs["Value"])

                m_mul = nt.nodes.new("ShaderNodeMath")
                m_mul.operation = "MULTIPLY"
                m_mul.location = (280, 720)
                nt.links.new(m_z.outputs["Result"], m_mul.inputs[0])
                nt.links.new(w_noise.outputs["Fac"], m_mul.inputs[1])

                mc = bmoss["color"]
                mix_mc = nt.nodes.new("ShaderNodeMix")
                mix_mc.data_type = "RGBA"
                mix_mc.location = (580, 280)
                mix_mc.inputs[7].default_value = (mc[0], mc[1], mc[2], 1.0)
                nt.links.new(m_mul.outputs["Value"], mix_mc.inputs["Factor"])
                nt.links.new(col_out, mix_mc.inputs[6])
                col_out = mix_mc.outputs[2]

        if col_out is not None:
            nt.links.new(col_out, bsdf.inputs["Base Color"])
        if rough_out is not None:
            nt.links.new(rough_out, bsdf.inputs["Roughness"])
        if metal_out is not None:
            nt.links.new(metal_out, bsdf.inputs["Metallic"])
        if norm_out is not None:
            nt.links.new(norm_out, bsdf.inputs["Normal"])

        if spec["emissive"] is not None and os.path.exists(emi_path):
            n_emi = nt.nodes.new("ShaderNodeTexImage")
            n_emi.location = (-740, -760)
            n_emi.image = _load_image_cached(emi_path, "sRGB")
            nt.links.new(mp.outputs["Vector"], n_emi.inputs["Vector"])
            e_tint = spec["emissive"]
            if e_tint != (1.0, 1.0, 1.0):
                mix_et = nt.nodes.new("ShaderNodeMix")
                mix_et.data_type = "RGBA"
                mix_et.blend_type = "MULTIPLY"
                mix_et.location = (-400, -760)
                mix_et.inputs["Factor"].default_value = 1.0
                mix_et.inputs[7].default_value = (e_tint[0], e_tint[1], e_tint[2], 1.0)
                nt.links.new(n_emi.outputs["Color"], mix_et.inputs[6])
                nt.links.new(mix_et.outputs[2], bsdf.inputs["Emission Color"])
            else:
                nt.links.new(n_emi.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = spec["emi_strength"]
    elif spec["emissive"] is not None:
        e = spec["emissive"]
        bsdf.inputs["Emission Color"].default_value = (e[0], e[1], e[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = spec["emi_strength"]

    return mat


def ensure_ic_material(name: str, load_textures: bool = True) -> bpy.types.Material:
    return build_pbr_material(name, IC_MATERIAL_SPECS[name], load_textures=load_textures)


# ---------------------------------------------------------------------------
# IndCompBuilder — Hard-Surface Builder w/ Cylindrical UVs, I-Beams, Bolts & Flanges
# ---------------------------------------------------------------------------
class IndCompBuilder(KitBuilder):
    """Enhanced Tier-1 hard-surface builder with seamless cylindrical UVs, I-beams, bolts & valves."""

    def __init__(self, name: str):
        super().__init__(name)

    def _bucket(self, kind: str):
        bm = self.buckets.get(kind)
        if bm is None:
            bm = bmesh.new()
            bm.faces.layers.int.new("trim_band")
            bm.faces.layers.float.new("trim_u0")
            bm.faces.layers.float.new("trim_u1")
            bm.faces.layers.float.new("accent_mask")
            bm.faces.layers.float.new("cyl_cx")
            bm.faces.layers.float.new("cyl_cy")
            bm.faces.layers.float.new("cyl_r")
            self.buckets[kind] = bm
        return bm

    def _emit_poly(
        self,
        pts,
        faces,
        mat_name,
        bucket="plate",
        trim_band=-1,
        trim_u=(0.0, 1.0),
        accent=0.0,
        cyl_meta: tuple[float, float, float] | None = None,
    ):
        bm = self._bucket(bucket)
        tb_layer = bm.faces.layers.int["trim_band"]
        u0_layer = bm.faces.layers.float["trim_u0"]
        u1_layer = bm.faces.layers.float["trim_u1"]
        ac_layer = bm.faces.layers.float["accent_mask"]
        cx_layer = bm.faces.layers.float["cyl_cx"]
        cy_layer = bm.faces.layers.float["cyl_cy"]
        cr_layer = bm.faces.layers.float["cyl_r"]

        m_idx = IC_SLOT_INDEX[mat_name]
        M = self.xform
        verts = [bm.verts.new(M @ Vector(p)) for p in pts]
        w_cx, w_cy, w_r = 0.0, 0.0, 0.0
        if cyl_meta is not None:
            wc = M @ Vector((cyl_meta[0], cyl_meta[1], 0.0))
            w_cx, w_cy, w_r = wc.x, wc.y, cyl_meta[2]
        created = []
        for fidx in faces:
            fverts = [verts[i] for i in fidx]
            try:
                f = bm.faces.new(fverts)
            except ValueError:
                continue
            f.material_index = m_idx
            f[tb_layer] = int(trim_band)
            f[u0_layer] = float(trim_u[0])
            f[u1_layer] = float(trim_u[1])
            f[ac_layer] = float(accent)
            f[cx_layer] = float(w_cx)
            f[cy_layer] = float(w_cy)
            f[cr_layer] = float(w_r)
            created.append(f)
        return created

    def smooth_cylinder_z(
        self,
        cx: float,
        cy: float,
        z0: float,
        z1: float,
        r0: float,
        r1: float | None = None,
        segs: int = 36,
        mat: str = "ic_cladding_shell",
        bucket: str = "plate",
        trim_band: int = -1,
        trim_u: tuple[float, float] = (0.0, 1.0),
        closed_ends: bool = True,
    ):
        """Vertical smooth cylinder/frustum with true 360-deg seamless cylindrical UVs."""
        if r1 is None:
            r1 = r0
        ring0, ring1 = [], []
        for i in range(segs):
            ang = math.tau * i / segs
            ca, sa = math.cos(ang), math.sin(ang)
            ring0.append((cx + ca * r0, cy + sa * r0, z0))
            ring1.append((cx + ca * r1, cy + sa * r1, z1))
        pts = ring0 + ring1
        faces = []
        if closed_ends:
            faces.append(tuple(range(segs - 1, -1, -1)))
            faces.append(tuple(range(segs, 2 * segs)))
        for i in range(segs):
            j = (i + 1) % segs
            faces.append((i, j, segs + j, segs + i))
        self._emit_poly(
            pts, faces, mat, bucket=bucket, trim_band=trim_band, trim_u=trim_u,
            cyl_meta=(cx, cy, max(r0, r1)),
        )

    def dome_z(
        self,
        cx: float,
        cy: float,
        z_base: float,
        radius: float,
        height: float,
        segs: int = 48,
        rings: int = 9,
        mat: str = "ic_cladding_shell",
        bucket: str = "plate",
    ):
        """Smooth oblate hemispherical pressure dome with seamless polar/cylindrical UVs."""
        ring_list = []
        for rk in range(rings):
            t = rk / float(rings)
            phi = t * (math.pi * 0.5)
            r = radius * math.cos(phi)
            z = z_base + height * math.sin(phi)
            if rk == rings - 1:
                r = max(r, radius * 0.05)
            ring = []
            for i in range(segs):
                ang = math.tau * i / segs
                ring.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r, z))
            ring_list.append(ring)
        pts = [p for r in ring_list for p in r]
        m = len(ring_list)
        faces = [tuple(range(segs - 1, -1, -1)), tuple(range((m - 1) * segs, m * segs))]
        for k in range(m - 1):
            a, b = k * segs, (k + 1) * segs
            for i in range(segs):
                j = (i + 1) % segs
                faces.append((a + i, a + j, b + j, b + i))
        self._emit_poly(pts, faces, mat, bucket=bucket, cyl_meta=(cx, cy, radius))

    def ibeam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float = 0.28,
        depth: float = 0.34,
        flange_t: float = 0.045,
        web_t: float = 0.040,
        mat: str = "ic_steel_heavy",
        bucket: str = "frame",
    ):
        """True flanged H/I-beam structural member from p0 to p1."""
        a, b = Vector(p0), Vector(p1)
        axis = b - a
        L = axis.length
        if L < 1e-5:
            return
        d = axis.normalized()
        ref = Vector((0, 0, 1)) if abs(d.z) < 0.92 else Vector((1, 0, 0))
        e1 = d.cross(ref).normalized()
        e2 = d.cross(e1).normalized()
        M = Matrix((
            (e1.x, e2.x, d.x, a.x),
            (e1.y, e2.y, d.y, a.y),
            (e1.z, e2.z, d.z, a.z),
            (0.0,  0.0,  0.0, 1.0),
        ))
        self.push_xform(M)
        hw, hd = width * 0.5, depth * 0.5
        self.box(-hw, -hd, 0.0, hw, -hd + flange_t, L, mat, bucket=bucket)
        self.box(-hw, hd - flange_t, 0.0, hw, hd, L, mat, bucket=bucket)
        self.box(-web_t * 0.5, -hd + flange_t * 0.8, 0.0, web_t * 0.5, hd - flange_t * 0.8, L, mat, bucket=bucket)
        self.pop_xform()

    def strut_box(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        w: float,
        h: float | None = None,
        mat: str = "ic_steel_heavy",
        bucket: str = "frame",
    ):
        """Oriented rectangular structural strut between p0 and p1."""
        if h is None:
            h = w
        a, b = Vector(p0), Vector(p1)
        axis = b - a
        L = axis.length
        if L < 1e-5:
            return
        d = axis.normalized()
        ref = Vector((0, 0, 1)) if abs(d.z) < 0.92 else Vector((1, 0, 0))
        e1 = d.cross(ref).normalized()
        e2 = d.cross(e1).normalized()
        M = Matrix((
            (e1.x, e2.x, d.x, a.x),
            (e1.y, e2.y, d.y, a.y),
            (e1.z, e2.z, d.z, a.z),
            (0.0,  0.0,  0.0, 1.0),
        ))
        self.push_xform(M)
        self.box(-w * 0.5, -h * 0.5, 0.0, w * 0.5, h * 0.5, L, mat, bucket=bucket)
        self.pop_xform()

    def bolt_ring_z(
        self,
        cx: float,
        cy: float,
        z: float,
        ring_r: float,
        count: int = 12,
        bolt_r: float = 0.032,
        bolt_h: float = 0.045,
        mat: str = "ic_chrome_piston",
    ):
        """Ring of physical hex bolt heads around a flange."""
        for i in range(count):
            ang = math.tau * i / count
            bx = cx + math.cos(ang) * ring_r
            by = cy + math.sin(ang) * ring_r
            self.cylinder((bx, by, z), (bx, by, z + bolt_h), bolt_r, bolt_r, 6, mat=mat, bucket="fine")

    def handwheel_valve(
        self,
        center: tuple[float, float, float],
        normal_dir: tuple[float, float, float],
        radius: float = 0.16,
        mat_wheel: str = "ic_valve_red",
    ):
        """Detailed spoked industrial handwheel valve + stem + brass packing nut."""
        c = Vector(center)
        d = Vector(normal_dir).normalized()
        ref = Vector((0, 0, 1)) if abs(d.z) < 0.92 else Vector((1, 0, 0))
        e1 = d.cross(ref).normalized()
        e2 = d.cross(e1).normalized()
        M = Matrix((
            (e1.x, e2.x, d.x, c.x),
            (e1.y, e2.y, d.y, c.y),
            (e1.z, e2.z, d.z, c.z),
            (0.0,  0.0,  0.0, 1.0),
        ))
        self.push_xform(M)
        self.cylinder((0, 0, -0.06), (0, 0, 0.03), radius * 0.34, radius * 0.28, 6, mat="ic_brass_fitting", bucket="fine")
        self.cylinder((0, 0, 0.02), (0, 0, 0.14), radius * 0.15, radius * 0.15, 10, mat="ic_chrome_piston", bucket="fine")
        self.hollow_tube((0, 0, 0.12), (0, 0, 0.175), radius, radius * 0.76, 16, mat=mat_wheel, bucket="fine")
        for i in range(4):
            ang = i * math.pi * 0.5
            ca, sa = math.cos(ang), math.sin(ang)
            self.cylinder((0, 0, 0.145), (ca * radius * 0.85, sa * radius * 0.85, 0.145),
                          radius * 0.09, radius * 0.09, 6, mat=mat_wheel, bucket="fine")
        self.cylinder((0, 0, 0.12), (0, 0, 0.19), radius * 0.22, radius * 0.18, 8, mat="ic_steel_heavy", bucket="fine")
        self.pop_xform()

    def hydraulic_piston(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        r_barrel: float = 0.095,
        mat_barrel: str = "ic_steel_heavy",
        mat_accent: str = "ic_safety_yellow",
    ):
        """Detailed dual-stage hydraulic actuator with clevis mounts, barrel collar & chrome rod."""
        a, b = Vector(p0), Vector(p1)
        axis = b - a
        L = axis.length
        if L < 0.1:
            return
        d = axis.normalized()
        mid = a + d * (L * 0.56)
        # End clevis blocks
        self.cylinder(a - d * 0.04, a + d * 0.10, r_barrel * 1.15, r_barrel * 1.15, 10, mat="ic_steel_heavy", bucket="fine")
        self.cylinder(b - d * 0.10, b + d * 0.04, r_barrel * 0.90, r_barrel * 0.90, 10, mat="ic_steel_heavy", bucket="fine")
        # Outer dark hydraulic barrel + painted gland nut collar
        self.cylinder(a + d * 0.06, mid, r_barrel, r_barrel, 14, mat=mat_barrel, bucket="frame")
        self.cylinder(mid - d * 0.10, mid + d * 0.04, r_barrel * 1.18, r_barrel * 1.14, 14, mat=mat_accent, bucket="fine")
        # Polished chrome piston rod
        self.cylinder(mid, b - d * 0.06, r_barrel * 0.56, r_barrel * 0.56, 12, mat="ic_chrome_piston", bucket="fine")

    def pressure_gauge(
        self,
        pos: tuple[float, float, float],
        face_dir: tuple[float, float, float],
        radius: float = 0.075,
    ):
        """Brass-bezel dial pressure gauge with recessed bright face."""
        c = Vector(pos)
        d = Vector(face_dir).normalized()
        self.cylinder(c - d * 0.03, c + d * 0.02, radius * 1.05, radius * 1.05, 14, mat="ic_brass_fitting", bucket="fine")
        self.cylinder(c + d * 0.015, c + d * 0.028, radius * 0.82, radius * 0.82, 14, mat="loc_interior_finish", bucket="raw")
        self.cylinder(c - d * 0.08, c - d * 0.02, radius * 0.24, radius * 0.24, 8, mat="ic_steel_heavy", bucket="fine")

    def _project_uvs(self, mesh):
        """Box-projects 1m UVs, exact trim-band UVs, and seamless 360-deg cylindrical UVs."""
        bands = load_trim_bands()
        bm = bmesh.new()
        bm.from_mesh(mesh)
        uv_layer = bm.loops.layers.uv.verify()
        tb_layer = bm.faces.layers.int.get("trim_band")
        u0_layer = bm.faces.layers.float.get("trim_u0")
        u1_layer = bm.faces.layers.float.get("trim_u1")
        cx_layer = bm.faces.layers.float.get("cyl_cx")
        cy_layer = bm.faces.layers.float.get("cyl_cy")
        cr_layer = bm.faces.layers.float.get("cyl_r")

        for f in bm.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            tb = f[tb_layer] if tb_layer is not None else -1
            cr = f[cr_layer] if cr_layer is not None else 0.0

            if cr > 1e-4 and az < 0.85:
                cx = f[cx_layer]
                cy = f[cy_layer]
                circ = math.tau * cr
                angs = [math.atan2(l.vert.co.y - cy, l.vert.co.x - cx) for l in f.loops]
                # Unwrap seam cleanly per face
                a0 = angs[0]
                u_angles = []
                for a in angs:
                    da = a - a0
                    if da > math.pi:
                        a -= math.tau
                    elif da < -math.pi:
                        a += math.tau
                    u_angles.append(a)
                if 0 <= tb < len(bands):
                    v0, v1 = bands[tb]["v_blender_safe"]
                    zs = [l.vert.co.z for l in f.loops]
                    zmin, zmax = min(zs), max(zs)
                    dz = max(zmax - zmin, 1e-4)
                    for l, ua, cz in zip(f.loops, u_angles, zs):
                        u_val = (ua / math.tau) * circ * 0.28
                        v_val = v0 + ((cz - zmin) / dz) * (v1 - v0)
                        l[uv_layer].uv = (u_val, v_val)
                else:
                    for l, ua in zip(f.loops, u_angles):
                        u_val = (ua / math.tau) * circ
                        l[uv_layer].uv = (u_val, l.vert.co.z)
            elif 0 <= tb < len(bands):
                v0, v1 = bands[tb]["v_blender_safe"]
                tu0 = f[u0_layer] if u0_layer is not None else 0.0
                tu1 = f[u1_layer] if u1_layer is not None else 1.0
                coords = [l.vert.co for l in f.loops]
                if az >= ax and az >= ay:
                    us, vs = [c.x for c in coords], [c.y for c in coords]
                elif ax >= ay:
                    us, vs = [c.y for c in coords], [c.z for c in coords]
                else:
                    us, vs = [c.x for c in coords], [c.z for c in coords]
                min_u, max_u = min(us), max(us)
                min_v, max_v = min(vs), max(vs)
                du = max(max_u - min_u, 1e-4)
                dv = max(max_v - min_v, 1e-4)
                for l, cu, cv in zip(f.loops, us, vs):
                    nu = (cu - min_u) / du
                    nv = (cv - min_v) / dv
                    if (ay >= ax and ay >= az and n.y > 0.0) or (ax > ay and ax >= az and n.x < 0.0):
                        nu = 1.0 - nu
                    if tu0 == 0.0 and tu1 == 1.0:
                        u_val = (-cu if (ay >= ax and ay >= az and n.y > 0.0) else cu) * 0.25
                    else:
                        u_val = tu0 + nu * (tu1 - tu0)
                    v_val = v0 + nv * (v1 - v0)
                    l[uv_layer].uv = (u_val, v_val)
            else:
                for l in f.loops:
                    c = l.vert.co
                    if az >= ax and az >= ay:
                        l[uv_layer].uv = (c.x, c.y)
                    elif ax >= ay:
                        l[uv_layer].uv = (c.y * (1.0 if n.x >= 0 else -1.0), c.z)
                    else:
                        l[uv_layer].uv = (c.x * (1.0 if n.y >= 0 else -1.0), c.z)

        bm.to_mesh(mesh)
        bm.free()

    def finish(self, load_textures: bool = True):
        """Finalizes bevel buckets, weighted normals, UVs, Wear colors, and convex collision."""
        bucket_objs = []
        for kind, bm in sorted(self.buckets.items()):
            if len(bm.verts) == 0:
                bm.free()
                continue
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            mesh = bpy.data.meshes.new(f"{self.name}_{kind}")
            bm.to_mesh(mesh)
            bm.free()
            for slot in IC_SLOT_NAMES:
                mesh.materials.append(ensure_ic_material(slot, load_textures=load_textures))
            obj = bpy.data.objects.new(mesh.name, mesh)
            bpy.context.scene.collection.objects.link(obj)

            width, segs, angle = BEVEL_BUCKETS[kind]
            if width > 0.0:
                self._apply_mod(
                    obj, "BEVEL",
                    width=width, segments=segs, limit_method="ANGLE",
                    angle_limit=math.radians(angle), use_clamp_overlap=True, harden_normals=False,
                )
            obj.data.shade_smooth()
            obj.data.set_sharp_from_angle(angle=math.radians(angle if width == 0.0 else max(angle, 42.0)))
            self._apply_mod(obj, "WEIGHTED_NORMAL", keep_sharp=True, weight=65, mode="FACE_AREA")
            bucket_objs.append(obj)

        self.buckets.clear()
        if not bucket_objs:
            raise RuntimeError(f"IndCompBuilder '{self.name}' produced zero geometry")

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

        self._project_uvs(obj.data)
        self._bake_wear_vertex_colors(obj.data)
        obj.data.calc_loop_triangles()

        col_obj = None
        if self.colliders:
            cbm = bmesh.new()
            for col in self.colliders:
                cverts = [cbm.verts.new(Vector(p)) for p in col["pts"]]
                for fidx in col["faces"]:
                    try:
                        cbm.faces.new([cverts[i] for i in fidx])
                    except ValueError:
                        pass
            bmesh.ops.recalc_face_normals(cbm, faces=cbm.faces)
            cmesh = bpy.data.meshes.new(f"{self.name}_c")
            cbm.to_mesh(cmesh)
            cbm.free()
            col_obj = bpy.data.objects.new(f"{self.name}_c", cmesh)
            bpy.context.scene.collection.objects.link(col_obj)

        return obj, col_obj


# ---------------------------------------------------------------------------
# Component Registry
# ---------------------------------------------------------------------------
IND_COMPONENTS: dict[str, dict[str, Any]] = {}


def ind_component(category: str, label: str, description: str):
    def deco(fn):
        IND_COMPONENTS[fn.__name__] = {
            "name": fn.__name__,
            "category": category,
            "label": label,
            "description": description,
            "build": fn,
        }
        return fn
    return deco


# ===========================================================================
# KIT 1: EXTRACTION & DERRICK MODULAR KIT (7 PARTS)
# ===========================================================================

@ind_component("Extraction & Derrick", "Derrick A-Frame Base", "Flanged I-beam quad A-frame base with hydraulic stabilizers & anchor shoes")
def ic_derrick_base_aframe(kb: IndCompBuilder):
    base_h = 4.80
    bot_r = 3.25
    top_r = 1.92  # matches ic_truss_tower_6m 4.0m footprint!

    # 4 heavy concrete anchor pedestals with bolted steel base plates & hex nuts
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            bx, by = sx * bot_r, sy * bot_r
            tx, ty = sx * top_r, sy * top_r
            # Grounded anchor pedestal plunging -1.5m into pad/terrain
            kb.chamfer_box(bx - 0.72, by - 0.72, -1.50, bx + 0.72, by + 0.72, 0.34, 0.16, "ic_concrete_heavy", bucket="chunky")
            kb.chamfer_box(bx - 0.54, by - 0.54, 0.32, bx + 0.54, by + 0.54, 0.46, 0.10, "ic_steel_heavy", bucket="frame")
            kb.bolt_ring_z(bx, by, 0.45, 0.40, count=8, bolt_r=0.035, bolt_h=0.045)
            # Heavy battered flanged I-beam main leg
            kb.ibeam((bx, by, 0.40), (tx, ty, base_h), width=0.38, depth=0.44, flange_t=0.06, web_t=0.05, mat="ic_steel_heavy")
            # Heavy steel corner gusset fin bracing leg to base plate
            kb.strut_box((bx * 0.80, by * 0.80, 0.42), (bx * 0.94, by * 0.94, 1.65), 0.18, 0.24, "ic_accent_paint", bucket="frame")
            # Outrigger hydraulic stabilizer leg + dual-stage hydraulic piston!
            out_x, out_y = sx * (bot_r + 1.05), sy * (bot_r + 1.05)
            kb.chamfer_box(out_x - 0.44, out_y - 0.44, -0.30, out_x + 0.44, out_y + 0.44, 0.18, 0.09, "ic_steel_heavy", bucket="chunky")
            kb.box(out_x - 0.38, out_y - 0.38, 0.16, out_x + 0.38, out_y + 0.38, 0.26, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.0, 0.48))
            kb.hydraulic_piston((tx * 1.15, ty * 1.15, 2.55), (out_x, out_y, 0.26), r_barrel=0.115)
            # Flexible hydraulic pressure hose loop along leg
            kb.pipe_run([
                (tx * 1.04, ty * 1.04, 2.75), (tx * 1.18, ty * 1.18, 2.40),
                (bx * 0.96, by * 0.96, 1.05), (bx * 0.84, by * 0.84, 0.55),
            ], 0.032, segs=8, mat="ic_rubber_matte", bucket="fine", collars=False)

    # Top heavy steel ring collar beam at Z=4.45..4.80m (mounting platform for truss tower!)
    t_out = top_r + 0.36
    t_in = top_r - 0.26
    for sy in (-1.0, 1.0):
        y0, y1 = min(sy * t_in, sy * t_out), max(sy * t_in, sy * t_out)
        kb.box(-t_out, y0, base_h - 0.44, t_out, y1, base_h, "ic_steel_heavy", bucket="chunky")
        kb.box(-t_out + 0.25, sy * (t_out - 0.02), base_h - 0.36, t_out - 0.25, sy * (t_out + 0.03), base_h - 0.12,
               "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.0, 0.48))
    for sx in (-1.0, 1.0):
        x0, x1 = min(sx * t_in, sx * t_out), max(sx * t_in, sx * t_out)
        kb.box(x0, -t_in, base_h - 0.44, x1, t_in, base_h, "ic_steel_heavy", bucket="chunky")

    # Side horizontal tie girders + heavy K-brace diagonals on 3 sides (leave -Y open for crucible access!)
    corners_b = [(-bot_r, -bot_r), (bot_r, -bot_r), (bot_r, bot_r), (-bot_r, bot_r)]
    corners_t = [(-top_r, -top_r), (top_r, -top_r), (top_r, top_r), (-top_r, top_r)]
    for i in range(4):
        j = (i + 1) % 4
        b0, b1 = corners_b[i], corners_b[j]
        t0, t1 = corners_t[i], corners_t[j]
        mid0 = ((b0[0] + t0[0]) * 0.5, (b0[1] + t0[1]) * 0.5, base_h * 0.52)
        mid1 = ((b1[0] + t1[0]) * 0.5, (b1[1] + t1[1]) * 0.5, base_h * 0.52)
        if i != 0:  # keep front -Y portal tall & clear
            kb.ibeam(mid0, mid1, width=0.22, depth=0.26, mat="ic_steel_primary")
            mid_top = ((t0[0] + t1[0]) * 0.5, (t0[1] + t1[1]) * 0.5, base_h - 0.22)
            kb.strut_box(mid0, mid_top, 0.13, 0.13, "ic_steel_heavy")
            kb.strut_box(mid1, mid_top, 0.13, 0.13, "ic_steel_heavy")
        # Corner safety beacons at top collar
        kb.cylinder((t0[0] * 1.12, t0[1] * 1.12, base_h), (t0[0] * 1.12, t0[1] * 1.12, base_h + 0.22),
                    0.07, 0.055, 10, "loc_emissive_amber", bucket="raw")

    kb.add_collider_box(-bot_r - 0.72, -bot_r - 0.72, -1.5, bot_r + 0.72, bot_r + 0.72, base_h)
    kb.add_socket("base_ground", (0.0, 0.0, 0.0), (0, 0, -1), "foundation")
    kb.add_socket("core_center", (0.0, 0.0, 0.0), (0, 0, 1), "crucible")
    kb.add_socket("tower_top",   (0.0, 0.0, base_h), (0, 0, 1), "derrick_stack")


@ind_component("Extraction & Derrick", "Crucible Core Pit", "Armored hexagonal extraction core ring with 6 heat-shield petals & glowing emitter")
def ic_crucible_core_pit(kb: IndCompBuilder):
    # Hexagonal stepped concrete + dark-steel containment base
    for r_out, z0, z1, mat in (
        (2.65, -0.80, 0.36, "ic_concrete_heavy"),
        (2.35, 0.34, 0.78, "ic_steel_heavy"),
    ):
        poly = [(math.cos(math.tau * i / 6.0) * r_out, math.sin(math.tau * i / 6.0) * r_out) for i in range(6)]
        kb.prism_xy(poly, z0, z1, mat=mat, bucket="chunky")

    # Recessed glowing molten / cryo core pit emitter cylinder + stepped energy emitter rings!
    kb.smooth_cylinder_z(0.0, 0.0, 0.42, 1.55, 1.38, 1.24, segs=30, mat="ic_core_emitter", bucket="raw")
    kb.hollow_tube((0.0, 0.0, 0.74), (0.0, 0.0, 1.72), 1.66, 1.36, segs=24, mat="ic_steel_heavy", bucket="plate")
    kb.smooth_cylinder_z(0.0, 0.0, 1.56, 1.76, 1.74, 1.74, segs=24, mat="loc_trim_arch", bucket="frame", trim_band=5)
    kb.bolt_ring_z(0.0, 0.0, 1.76, 1.54, count=12, bolt_r=0.032, bolt_h=0.04)

    # 6 angled armored heat-shield petals + hydraulic tilting pistons + radial feed conduits
    for i in range(6):
        ang = i * math.pi / 3.0 + math.pi / 6.0
        kb.push_xform(Matrix.Rotation(ang, 4, "Z"))
        # Sloped faceted armor shield petal
        kb.prism_yz([
            (1.62, 0.78), (2.28, 0.78), (2.06, 2.38), (1.76, 2.52), (1.42, 2.30), (1.48, 0.84),
        ], -0.62, 0.62, "ic_accent_paint", bucket="plate")
        # Inner thermal radiator glow slot on petal face
        kb.box(-0.46, 2.02, 1.28, 0.46, 2.22, 1.98, "loc_trim_arch", bucket="frame", trim_band=9)
        # Hydraulic petal actuator strut
        kb.hydraulic_piston((0.0, 2.34, 0.50), (0.0, 2.08, 1.75), r_barrel=0.068)
        # Radial pressure feed pipe with flange collars & valve
        kb.pipe_run([(0.0, 1.56, 0.96), (0.0, 2.48, 0.96), (0.0, 2.48, 0.34)], 0.085, segs=10, mat="ic_pipe_metal")
        if i % 2 == 0:
            kb.handwheel_valve((0.0, 2.48, 0.96), (0.0, 1.0, 0.0), radius=0.14)
        kb.pop_xform()

    # Central focus emitter spire & cross-bridge safety grate bars over glowing pit
    kb.smooth_cylinder_z(0.0, 0.0, 1.45, 2.15, 0.44, 0.24, segs=18, mat="ic_steel_heavy", bucket="frame")
    kb.smooth_cylinder_z(0.0, 0.0, 2.12, 2.42, 0.22, 0.14, segs=16, mat="ic_core_emitter", bucket="raw")
    for ang_deg in (0.0, 60.0, 120.0):
        kb.push_xform(Matrix.Rotation(math.radians(ang_deg), 4, "Z"))
        kb.box(-1.55, -0.055, 1.66, 1.55, 0.055, 1.78, "ic_steel_heavy", bucket="frame")
        kb.pop_xform()

    kb.add_collider_box(-2.65, -2.65, -0.8, 2.65, 2.65, 2.52)
    kb.add_socket("base_mount", (0.0, 0.0, 0.0), (0, 0, -1), "crucible")
    kb.add_socket("column_seat", (0.0, 0.0, 1.78), (0, 0, 1), "column")


@ind_component("Extraction & Derrick", "6m Lattice Truss Tower", "6m stackable open X-braced steel lattice mast with gussets & service ladder")
def ic_truss_tower_6m(kb: IndCompBuilder):
    hw = 1.92  # 3.84m center-to-center corner columns
    h = 6.00

    # 4 corner heavy flanged I-columns + top/bottom bolted splice plates
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cx, cy = sx * hw, sy * hw
            kb.ibeam((cx, cy, 0.0), (cx, cy, h), width=0.28, depth=0.30, flange_t=0.045, web_t=0.04, mat="ic_steel_heavy")
            for pz in (0.0, h - 0.12):
                kb.chamfer_box(cx - 0.24, cy - 0.24, pz, cx + 0.24, cy + 0.24, pz + 0.12, 0.05, "ic_steel_primary", bucket="frame")
                kb.bolt_ring_z(cx, cy, pz + 0.11, 0.17, count=4, bolt_r=0.024, bolt_h=0.03)

    # 2 stacked 3.0m open X-braced truss bays with gusset plates on all 4 sides
    corners = [(-hw, -hw), (hw, -hw), (hw, hw), (-hw, hw)]
    for tier in range(2):
        z0 = tier * 3.0
        z1 = z0 + 3.0
        for i in range(4):
            j = (i + 1) % 4
            c0, c1 = corners[i], corners[j]
            # Horizontal perimeter tie beams at z0 and z1
            if tier == 0:
                kb.strut_box((c0[0], c0[1], 0.14), (c1[0], c1[1], 0.14), 0.14, 0.16, "ic_steel_heavy")
            kb.strut_box((c0[0], c0[1], z1 - 0.12), (c1[0], c1[1], z1 - 0.12), 0.14, 0.16, "ic_steel_heavy")
            # True X-brace diagonal tubular struts
            kb.cylinder((c0[0], c0[1], z0 + 0.14), (c1[0], c1[1], z1 - 0.14), 0.068, 0.068, 10, "ic_steel_primary", bucket="frame")
            kb.cylinder((c1[0], c1[1], z0 + 0.14), (c0[0], c0[1], z1 - 0.14), 0.068, 0.068, 10, "ic_steel_primary", bucket="frame")
            # Central X-intersection bolted gusset hub plate
            mx, my, mz = (c0[0] + c1[0]) * 0.5, (c0[1] + c1[1]) * 0.5, (z0 + z1) * 0.5
            kb.chamfer_box(mx - 0.18, my - 0.18, mz - 0.18, mx + 0.18, my + 0.18, mz + 0.18, 0.04, "ic_accent_paint", bucket="fine")

    # Mid-tier partial maintenance catwalk & perimeter grating ledge on +X side
    kb.box(hw - 0.20, -hw + 0.18, 2.86, hw + 0.85, hw - 0.18, 2.98, "loc_trim_arch", bucket="plate", trim_band=6)
    kb.box(hw + 0.78, -hw + 0.18, 2.98, hw + 0.86, hw - 0.18, 3.12, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.0, 0.48))
    for py in (-hw + 0.24, -0.60, 0.60, hw - 0.24):
        kb.cylinder((hw + 0.82, py, 2.98), (hw + 0.82, py, 4.02), 0.026, 0.026, 8, "ic_steel_heavy", bucket="fine")
    kb.cylinder((hw + 0.82, -hw + 0.22, 4.02), (hw + 0.82, hw - 0.22, 4.02), 0.028, 0.028, 8, "ic_safety_yellow", bucket="fine")
    kb.cylinder((hw + 0.82, -hw + 0.22, 3.54), (hw + 0.82, hw - 0.22, 3.54), 0.022, 0.022, 8, "ic_safety_yellow", bucket="fine")

    # Vertical service ladder + safety hoops climbing +X face (Z=0..6m)
    lx = hw + 0.26
    for ly in (-0.22, 0.22):
        kb.cylinder((lx, ly, 0.0), (lx, ly, h), 0.024, 0.024, 8, "ic_steel_heavy", bucket="fine")
    for k in range(18):
        rz = 0.20 + k * 0.32
        kb.cylinder((lx, -0.22, rz), (lx, 0.22, rz), 0.016, 0.016, 6, "ic_chrome_piston", bucket="fine")

    kb.add_collider_box(-hw - 0.25, -hw - 0.25, 0.0, hw + 0.86, hw + 0.25, h)
    kb.add_socket("stack_bottom", (0.0, 0.0, 0.0), (0, 0, -1), "derrick_stack")
    kb.add_socket("stack_top",    (0.0, 0.0, h),   (0, 0,  1), "derrick_stack")
    kb.add_socket("side_mount_e", (hw + 0.25, 0.0, 3.0), (1, 0, 0), "pod_mount")
    kb.add_socket("side_mount_w", (-hw - 0.25, 0.0, 3.0), (-1, 0, 0), "pod_mount")


@ind_component("Extraction & Derrick", "6m Bolted Column Segment", "6m smooth 36-seg thermal/drill column with bolted flanges & gauge pipes")
def ic_column_segment_6m(kb: IndCompBuilder):
    r = 1.08
    h = 6.00

    # Smooth 36-seg cylindrical main pressure column
    kb.smooth_cylinder_z(0.0, 0.0, 0.0, h, r, r, segs=36, mat="ic_cladding_shell", bucket="plate")

    # Top, middle & bottom heavy bolted titanium flange collars + hex bolts
    for cz in (0.16, 2.00, 4.00, h - 0.16):
        kb.smooth_cylinder_z(0.0, 0.0, cz - 0.15, cz + 0.15, r + 0.14, r + 0.14, segs=36,
                             mat="loc_trim_arch", bucket="frame", trim_band=5)
        kb.bolt_ring_z(0.0, 0.0, cz + 0.14, r + 0.08, count=12, bolt_r=0.028, bolt_h=0.036)

    # 4 vertical structural fin stiffeners + clamped external gauge/coolant pipes
    for i in range(4):
        ang = i * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        kb.push_xform(Matrix.Rotation(ang, 4, "Z"))
        kb.box(r - 0.04, -0.06, 0.30, r + 0.16, 0.06, h - 0.30, "ic_steel_heavy", bucket="frame")
        # External vertical gauge pipe offset from shell with clamp rings
        px = r + 0.26
        kb.cylinder((px, 0.16, 0.0), (px, 0.16, h), 0.068, 0.068, 10, "ic_pipe_metal", bucket="frame")
        for bz in (1.0, 3.0, 5.0):
            kb.box(r, 0.08, bz - 0.05, px + 0.09, 0.24, bz + 0.05, "ic_steel_heavy", bucket="fine")
        if i == 0:
            kb.pressure_gauge((px + 0.08, 0.16, 2.50), (1, 0, 0), radius=0.095)
            kb.handwheel_valve((px + 0.06, 0.16, 1.55), (1, 0, 0), radius=0.14)
        kb.pop_xform()

    # Recessed thermal heat-exchange radiator vent panels on +Y and -Y sides
    for sy in (-1.0, 1.0):
        y0, y1 = min(sy * (r - 0.02), sy * (r + 0.11)), max(sy * (r - 0.02), sy * (r + 0.11))
        kb.box(-0.46, y0, 2.24, 0.46, y1, 3.76, "loc_trim_arch", bucket="frame", trim_band=9)
        kb.box(-0.52, y0, 4.35, 0.52, y1, 5.05, "loc_trim_arch", bucket="fine", trim_band=8, trim_u=(0.01, 0.16))

    kb.add_collider_box(-r - 0.32, -r - 0.32, 0.0, r + 0.32, r + 0.32, h)
    kb.add_socket("col_bottom", (0.0, 0.0, 0.0), (0, 0, -1), "column")
    kb.add_socket("col_top",    (0.0, 0.0, h),   (0, 0,  1), "column")


@ind_component("Extraction & Derrick", "Counterweight & Winch Pod", "Armored chamfered machinery pod with hazard plates, louvers & cable winch")
def ic_counterweight_pod(kb: IndCompBuilder):
    # Heavy cantilevered steel mounting cradle underneath
    for sx in (-1.45, 0.0, 1.45):
        kb.prism_yz([(-1.45, -0.75), (-1.20, -0.75), (1.35, -0.04), (1.35, 0.16), (-1.45, 0.16)],
                    sx - 0.12, sx + 0.12, "ic_steel_heavy", bucket="chunky")

    # Main chamfered armored steel counterweight housing (4.0 x 2.8 x 2.6m)
    kb.chamfer_box(-2.00, -1.40, 0.12, 2.00, 1.40, 2.58, 0.24, "ic_steel_primary", bucket="plate")
    # Heavy accent armor collar & overhanging top weather brow
    kb.chamfer_box(-2.08, -1.48, 0.12, 2.08, 1.48, 0.54, 0.24, "ic_steel_heavy", bucket="chunky")
    kb.chamfer_box(-2.06, -1.46, 2.38, 2.06, 1.46, 2.68, 0.24, "ic_accent_paint", bucket="plate")

    # Crisp diagonal hazard stripe plates on front +Y and rear -Y bumpers
    kb.box(-1.58, 1.46, 0.18, 1.58, 1.52, 0.46, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.0, 0.48))
    kb.box(-1.58, -1.52, 0.18, 1.58, -1.46, 0.46, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.0, 0.48))

    # Recessed cooling louver exhaust banks on both sides
    for sx in (-1.0, 1.0):
        x0, x1 = min(sx * 1.98, sx * 2.08), max(sx * 1.98, sx * 2.08)
        kb.box(x0, -0.92, 0.78, x1, 0.92, 2.05, "loc_trim_arch", bucket="frame", trim_band=1)
        # Bolted lifting lug ears
        for ly in (-0.95, 0.95):
            kb.box(min(sx * 2.00, sx * 2.26), ly - 0.08, 2.15, max(sx * 2.00, sx * 2.26), ly + 0.08, 2.52, "ic_safety_yellow", bucket="fine")

    # Exposed heavy-duty steel cable winch drum mounted on +Y front bay
    for wx in (-0.96, 0.96):
        kb.prism_yz([(1.32, 0.56), (2.22, 0.56), (2.22, 1.46), (1.32, 1.96)], wx - 0.10, wx + 0.10, "ic_steel_heavy", bucket="frame")
    # Drum core + 10 ribbed steel cable wraps + twin flanged end discs
    kb.cylinder((-0.90, 1.80, 1.12), (0.90, 1.80, 1.12), 0.42, 0.42, 20, "ic_steel_heavy", bucket="plate")
    for fi in (-0.86, 0.86):
        kb.cylinder((fi - 0.04, 1.80, 1.12), (fi + 0.04, 1.80, 1.12), 0.58, 0.58, 20, "ic_safety_yellow", bucket="frame")
    for ci in range(9):
        cx = -0.72 + ci * 0.18
        kb.cylinder((cx - 0.045, 1.80, 1.12), (cx + 0.045, 1.80, 1.12), 0.46, 0.46, 16, "ic_chrome_piston", bucket="fine")
    # Winch drive gearbox + hydraulic motor + status LEDs
    kb.chamfer_box(1.06, 1.46, 0.78, 1.66, 2.14, 1.48, 0.08, "ic_accent_paint", bucket="frame")
    kb.box(-1.68, 1.38, 1.96, -1.16, 1.46, 2.14, "loc_emissive_amber", bucket="raw")
    kb.box(-1.68, 1.38, 0.86, -1.04, 1.44, 1.48, "loc_trim_arch", bucket="fine", trim_band=8, trim_u=(0.51, 0.67))

    # Top maintenance hatch + cooling stack
    kb.chamfer_box(-0.72, -0.64, 2.66, 0.72, 0.64, 2.86, 0.10, "ic_steel_heavy", bucket="frame")
    kb.cylinder((1.10, -0.60, 2.66), (1.10, -0.60, 3.18), 0.24, 0.20, 16, "ic_steel_heavy", bucket="frame")

    kb.add_collider_box(-2.26, -1.52, -0.75, 2.26, 2.26, 3.18)
    kb.add_socket("back_mount", (0.0, -1.42, 1.25), (0, -1, 0), "pod_mount")
    kb.add_socket("base_mount", (0.0, 0.0, 0.0), (0, 0, -1), "prop")


@ind_component("Extraction & Derrick", "Derrick Crown & Service Jib", "Rooftop pulley crown, cantilevered yellow jib crane & aviation beacon")
def ic_derrick_crown_jib(kb: IndCompBuilder):
    hw = 1.96

    # Heavy bolted crown perimeter platform frame (matches ic_truss_tower_6m top!)
    kb.box(-hw - 0.24, -hw - 0.24, 0.0, hw + 0.24, hw + 0.24, 0.34, "ic_steel_heavy", bucket="chunky")
    kb.box(-hw - 0.16, -hw - 0.16, 0.32, hw + 0.16, hw + 0.16, 0.42, "loc_trim_arch", bucket="plate", trim_band=6)

    # Perimeter safety railing around crown deck
    for sx in (-hw - 0.14, hw + 0.14):
        for sy in (-hw - 0.14, 0.0, hw + 0.14):
            kb.cylinder((sx, sy, 0.40), (sx, sy, 1.46), 0.028, 0.028, 8, "ic_steel_heavy", bucket="fine")
    for rz in (0.94, 1.46):
        for sy in (-hw - 0.14, hw + 0.14):
            kb.cylinder((-hw - 0.14, sy, rz), (hw + 0.14, sy, rz), 0.026, 0.026, 8, "ic_safety_yellow", bucket="fine")
        for sx in (-hw - 0.14, hw + 0.14):
            kb.cylinder((sx, -hw - 0.14, rz), (sx, hw + 0.14, rz), 0.026, 0.026, 8, "ic_safety_yellow", bucket="fine")

    # Twin A-frame pulley gantry standards + giant dual cable sheave wheels
    for sx in (-0.86, 0.86):
        kb.ibeam((sx, -1.25, 0.36), (sx, 0.0, 2.86), width=0.22, depth=0.26, mat="ic_steel_heavy")
        kb.ibeam((sx,  1.25, 0.36), (sx, 0.0, 2.86), width=0.22, depth=0.26, mat="ic_steel_heavy")
    kb.box(-1.12, -0.34, 2.54, 1.12, 0.34, 2.94, "ic_steel_heavy", bucket="frame")
    # Heavy axle & twin grooved sheave pulley wheels
    kb.cylinder((-1.18, 0.0, 2.74), (1.18, 0.0, 2.74), 0.11, 0.11, 12, "ic_chrome_piston", bucket="fine")
    for wx in (-0.42, 0.42):
        kb.cylinder((wx - 0.11, 0.0, 2.74), (wx + 0.11, 0.0, 2.74), 0.72, 0.72, 24, "ic_accent_paint", bucket="plate")
        kb.cylinder((wx - 0.14, 0.0, 2.74), (wx + 0.14, 0.0, 2.74), 0.56, 0.56, 20, "ic_steel_heavy", bucket="frame")

    # Cantilevered Safety-Yellow Service Jib Crane extending +4.2m along +Y!
    jib_z = 2.62
    kb.ibeam((0.0, -1.80, jib_z), (0.0, 4.40, jib_z), width=0.34, depth=0.44, flange_t=0.055, web_t=0.045, mat="ic_safety_yellow")
    # Rear counterweight block + twin angled tension tie-back rods from peak mast
    kb.chamfer_box(-0.56, -2.35, jib_z - 0.46, 0.56, -1.45, jib_z + 0.32, 0.08, "ic_steel_heavy", bucket="chunky")
    kb.cylinder((0.0, 0.0, 2.90), (0.0, 0.0, 4.55), 0.14, 0.09, 12, "ic_steel_heavy", bucket="frame")
    kb.cylinder((0.0, 0.0, 4.35), (0.0, 4.05, jib_z + 0.22), 0.042, 0.042, 8, "ic_chrome_piston", bucket="fine")
    kb.cylinder((0.0, 0.0, 4.35), (0.0, -2.05, jib_z + 0.28), 0.042, 0.042, 8, "ic_chrome_piston", bucket="fine")
    # Hoist trolley + steel cables + yellow/black weighted hook block
    kb.chamfer_box(-0.34, 3.05, jib_z - 0.38, 0.34, 3.85, jib_z + 0.08, 0.05, "ic_steel_heavy", bucket="frame")
    for cy in (3.28, 3.62):
        kb.cylinder((0.0, cy, jib_z - 0.38), (0.0, cy, jib_z - 1.56), 0.022, 0.022, 8, "ic_chrome_piston", bucket="fine")
    kb.chamfer_box(-0.20, 3.16, jib_z - 1.96, 0.20, 3.74, jib_z - 1.48, 0.05, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.0, 0.48))
    kb.cylinder((0.0, 3.45, jib_z - 1.96), (0.0, 3.45, jib_z - 2.34), 0.05, 0.04, 8, "ic_steel_heavy", bucket="fine")
    kb.box(-0.06, 3.38, jib_z - 2.48, 0.06, 3.68, jib_z - 2.32, "ic_steel_heavy", bucket="fine")

    # Lightning arrestor spire + glowing red aviation warning beacon!
    kb.cylinder((0.0, 0.0, 4.50), (0.0, 0.0, 5.45), 0.045, 0.020, 10, "ic_chrome_piston", bucket="fine")
    kb.cylinder((0.0, 0.0, 5.38), (0.0, 0.0, 5.66), 0.10, 0.075, 12, "loc_emissive_beacon", bucket="raw")

    kb.add_collider_box(-hw - 0.24, -2.35, 0.0, hw + 0.24, 4.45, 5.66)
    kb.add_socket("crown_bottom", (0.0, 0.0, 0.0), (0, 0, -1), "derrick_stack")


@ind_component("Extraction & Derrick", "Refinery Exhaust Flare Stack", "Tall bolted refinery exhaust chimney with heat-shield rings & glowing ember cap")
def ic_exhaust_flare_stack(kb: IndCompBuilder):
    h = 9.20
    # Heavy bolted concrete/steel square base plinth with 8 radial gusset fins
    kb.chamfer_box(-1.32, -1.32, -0.80, 1.32, 1.32, 0.42, 0.24, "ic_concrete_heavy", bucket="chunky")
    kb.smooth_cylinder_z(0.0, 0.0, 0.40, 0.62, 1.18, 1.12, segs=28, mat="ic_steel_heavy", bucket="chunky")
    kb.bolt_ring_z(0.0, 0.0, 0.61, 1.04, count=12, bolt_r=0.032, bolt_h=0.045)
    for i in range(8):
        ang = math.tau * i / 8.0
        kb.push_xform(Matrix.Rotation(ang, 4, "Z"))
        kb.prism_xz([(0.68, 0.56), (1.14, 0.56), (0.76, 1.62), (0.64, 1.62)], -0.05, 0.05, "ic_steel_heavy", bucket="frame")
        kb.pop_xform()

    # Tapered 28-seg bolted main refinery stack cylinder
    kb.smooth_cylinder_z(0.0, 0.0, 0.56, h - 0.70, 0.78, 0.54, segs=28, mat="ic_steel_heavy", bucket="plate")
    for cz, rad in ((2.4, 0.74), (4.6, 0.68), (6.8, 0.61)):
        kb.smooth_cylinder_z(0.0, 0.0, cz - 0.12, cz + 0.12, rad + 0.10, rad + 0.10, segs=28,
                             mat="loc_trim_arch", bucket="frame", trim_band=5)
        kb.bolt_ring_z(0.0, 0.0, cz + 0.12, rad + 0.06, count=10, bolt_r=0.022, bolt_h=0.03)

    # 3 baffled concentric external heat-shield shroud rings with standoff struts
    for sz, sr in ((3.2, 0.94), (5.5, 0.88), (7.6, 0.82)):
        kb.hollow_tube((0.0, 0.0, sz), (0.0, 0.0, sz + 0.64), sr, sr - 0.07, segs=24, mat="ic_accent_paint", bucket="plate")
        for i in range(6):
            ang = math.tau * i / 6.0
            ca, sa = math.cos(ang), math.sin(ang)
            kb.strut_box((ca * (sr - 0.30), sa * (sr - 0.30), sz + 0.32),
                         (ca * (sr - 0.05), sa * (sr - 0.05), sz + 0.32), 0.06, 0.12, "ic_steel_heavy")

    # Venturi flare crown + 6 angled wind-guard petals + glowing ember/thermal cap
    kb.hollow_tube((0.0, 0.0, h - 0.80), (0.0, 0.0, h), 0.72, 0.52, segs=24, mat="ic_steel_heavy", bucket="frame")
    kb.smooth_cylinder_z(0.0, 0.0, h - 0.42, h - 0.08, 0.50, 0.46, segs=20, mat="ic_core_emitter", bucket="raw")
    for i in range(6):
        ang = math.tau * i / 6.0
        kb.push_xform(Matrix.Rotation(ang, 4, "Z"))
        kb.prism_xz([(0.58, h - 0.62), (0.86, h + 0.18), (0.78, h + 0.22), (0.52, h - 0.54)],
                    -0.16, 0.16, "ic_steel_primary", bucket="frame")
        kb.pop_xform()

    # Side feeder exhaust duct elbow + service ladder
    kb.pipe_run([(0.68, 0.0, 1.85), (1.36, 0.0, 1.85), (1.36, 0.0, 0.42)], 0.24, segs=14, mat="ic_pipe_metal")
    for ly in (-0.18, 0.18):
        kb.cylinder((-0.92, ly, 0.42), (-0.72, ly, h - 1.0), 0.022, 0.022, 6, "ic_steel_heavy", bucket="fine")
    for k in range(22):
        t = k / 21.0
        rx = -0.92 + t * 0.20
        rz = 0.65 + t * (h - 1.85)
        kb.cylinder((rx, -0.18, rz), (rx, 0.18, rz), 0.015, 0.015, 6, "ic_chrome_piston", bucket="fine")

    kb.add_collider_box(-1.32, -1.32, -0.8, 1.56, 1.32, h + 0.24)
    kb.add_socket("stack_base", (0.0, 0.0, 0.0), (0, 0, -1), "foundation")


# ===========================================================================
# KIT 2: TANK, SILO & PIPING MODULAR KIT (7 PARTS)
# ===========================================================================

@ind_component("Tank, Silo & Piping", "Silo Foundation Plinth", "Battered octagonal concrete plinth (-4m skirt) with bolted steel ring")
def ic_silo_plinth_base(kb: IndCompBuilder):
    r_top = 3.20
    r_bot = 3.85
    skirt_z = -4.00
    top_z = 0.72

    # Deep battered octagonal retaining foundation skirt (-4.0m to +0.58m)
    ring_bot = [(math.cos(math.tau * i / 8.0 + math.pi / 8.0) * r_bot,
                 math.sin(math.tau * i / 8.0 + math.pi / 8.0) * r_bot, skirt_z) for i in range(8)]
    ring_top = [(math.cos(math.tau * i / 8.0 + math.pi / 8.0) * r_top,
                 math.sin(math.tau * i / 8.0 + math.pi / 8.0) * r_top, 0.56) for i in range(8)]
    kb.loft_rings([ring_bot, ring_top], mat="ic_concrete_heavy", bucket="chunky")

    # 8 heavy battered concrete radial buttress ribs around perimeter
    for i in range(8):
        ang = math.tau * i / 8.0
        kb.push_xform(Matrix.Rotation(ang, 4, "Z"))
        kb.prism_xz([
            (r_top - 0.18, 0.44), (r_top + 0.16, 0.34), (r_bot + 0.38, skirt_z), (r_top - 0.18, skirt_z),
        ], -0.24, 0.24, "ic_concrete_dark", bucket="chunky")
        kb.pop_xform()

    # Heavy bolted dark-steel top tank anchor ring (R=2.76m, top at Z=0.72m)
    kb.smooth_cylinder_z(0.0, 0.0, 0.52, top_z, 2.86, 2.80, segs=36, mat="ic_steel_heavy", bucket="chunky")
    kb.bolt_ring_z(0.0, 0.0, top_z - 0.01, 2.74, count=16, bolt_r=0.034, bolt_h=0.048)

    # Recessed pipe-manifold trench stub & yellow hazard bumper curb on +Y front face
    kb.box(-1.12, r_top - 0.28, 0.14, 1.12, r_top + 0.06, 0.46, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.0, 0.48))
    kb.pipe_run([(-0.45, 2.40, 0.62), (-0.45, 3.45, 0.62), (-0.45, 3.45, 0.08)], 0.13, segs=12, mat="ic_pipe_metal")
    kb.pipe_run([(0.45, 2.40, 0.62), (0.45, 3.45, 0.62), (0.45, 3.45, 0.08)], 0.11, segs=12, mat="ic_steel_primary")
    kb.handwheel_valve((-0.45, 3.45, 0.62), (0.0, 1.0, 0.0), radius=0.16)

    kb.add_collider_box(-r_top, -r_top, skirt_z, r_top, r_top, top_z)
    kb.add_socket("base_ground", (0.0, 0.0, 0.0), (0, 0, -1), "foundation")
    kb.add_socket("silo_seat",   (0.0, 0.0, top_z), (0, 0, 1), "silo_stack")


@ind_component("Tank, Silo & Piping", "4m Ribbed Silo Barrel", "4m stackable smooth 44-seg ribbed cylindrical silo section with bolted seams")
def ic_silo_barrel_4m(kb: IndCompBuilder):
    r = 2.62
    h = 4.00

    # Smooth 44-seg main cylindrical silo barrel (true 360-deg cylindrical UVs!)
    kb.smooth_cylinder_z(0.0, 0.0, 0.0, h, r, r, segs=44, mat="ic_cladding_shell", bucket="plate")

    # Top, bottom, and mid circumferential bolted titanium pressure collars (inset slightly from Z=0/h to avoid coplanar caps!)
    for cz, dr, ch in ((0.18, 0.10, 0.14), (2.00, 0.08, 0.11), (h - 0.18, 0.10, 0.14)):
        kb.smooth_cylinder_z(0.0, 0.0, cz - ch, cz + ch, r + dr, r + dr, segs=44,
                             mat="loc_trim_arch", bucket="frame", trim_band=5)
        kb.bolt_ring_z(0.0, 0.0, cz + ch - 0.01, r + dr - 0.03, count=16, bolt_r=0.025, bolt_h=0.03)

    # 8 vertical external structural stiffener ribs with chamfered gussets
    for i in range(8):
        ang = math.tau * i / 8.0 + math.pi / 8.0
        kb.push_xform(Matrix.Rotation(ang, 4, "Z"))
        kb.box(r - 0.04, -0.085, 0.18, r + 0.15, 0.085, h - 0.18, "ic_steel_primary", bucket="frame")
        kb.box(r + 0.12, -0.115, 0.24, r + 0.18, 0.115, h - 0.24, "ic_steel_heavy", bucket="fine")
        kb.pop_xform()

    # Accent painted identification band around upper drum + stencil decal plate
    kb.smooth_cylinder_z(0.0, 0.0, 2.72, 3.38, r + 0.032, r + 0.032, segs=44, mat="ic_accent_paint", bucket="plate")
    kb.box(-0.72, r + 0.02, 2.78, 0.72, r + 0.08, 3.32, "loc_trim_arch", bucket="fine", trim_band=8, trim_u=(0.01, 0.16))

    # Bolted circular pressure inspection manway hatch on +Y lower face
    kb.cylinder((0.0, r - 0.04, 1.12), (0.0, r + 0.18, 1.12), 0.44, 0.40, 18, "ic_steel_heavy", bucket="frame")
    kb.cylinder((0.0, r + 0.16, 1.12), (0.0, r + 0.24, 1.12), 0.34, 0.30, 16, "ic_steel_primary", bucket="fine")
    kb.handwheel_valve((0.0, r + 0.20, 1.12), (0.0, 1.0, 0.0), radius=0.14)

    # External armored vertical level-gauge sight tube on +X side
    kb.cylinder((r + 0.22, 0.0, 0.35), (r + 0.22, 0.0, h - 0.35), 0.065, 0.065, 12, "loc_glass_clear", bucket="raw")
    kb.cylinder((r + 0.22, 0.0, 0.35), (r + 0.22, 0.0, 2.45), 0.042, 0.042, 10, "loc_emissive_amber", bucket="raw")
    for gz in (0.35, 1.40, 2.60, h - 0.35):
        kb.box(r - 0.04, -0.10, gz - 0.05, r + 0.30, 0.10, gz + 0.05, "ic_steel_heavy", bucket="fine")

    kb.add_collider_box(-r - 0.20, -r - 0.20, 0.0, r + 0.30, r + 0.24, h)
    kb.add_socket("silo_bottom", (0.0, 0.0, 0.0), (0, 0, -1), "silo_stack")
    kb.add_socket("silo_top",    (0.0, 0.0, h),   (0, 0,  1), "silo_stack")


@ind_component("Tank, Silo & Piping", "48-Seg Pressure Dome Cap", "Smooth 48-seg pressure dome with arched cradle ribs, davit manway & relief valve")
def ic_silo_dome_cap(kb: IndCompBuilder):
    r = 2.64
    dh = 1.95

    # Bolted lower base collar ring seating onto ic_silo_barrel_4m
    kb.smooth_cylinder_z(0.0, 0.0, 0.0, 0.28, r + 0.12, r + 0.10, segs=48, mat="loc_trim_arch", bucket="frame", trim_band=5)
    kb.bolt_ring_z(0.0, 0.0, 0.27, r + 0.04, count=16, bolt_r=0.026, bolt_h=0.032)

    # Smooth 48-seg oblate hemispherical pressure dome!
    kb.dome_z(0.0, 0.0, 0.24, r, dh, segs=48, rings=10, mat="ic_cladding_shell", bucket="plate")

    # 8 arched external structural steel cradle ribs hugging the dome curvature
    for i in range(8):
        ang = math.tau * i / 8.0
        kb.push_xform(Matrix.Rotation(ang, 4, "Z"))
        pts_rib = []
        for k in range(7):
            phi = (k / 6.0) * (math.pi * 0.42)
            rr = (r + 0.04) * math.cos(phi)
            zz = 0.24 + (dh + 0.04) * math.sin(phi)
            pts_rib.append((rr, zz))
        for k in range(len(pts_rib) - 1):
            p0 = (pts_rib[k][0], 0.0, pts_rib[k][1])
            p1 = (pts_rib[k + 1][0], 0.0, pts_rib[k + 1][1])
            kb.strut_box(p0, p1, 0.11, 0.14, "ic_steel_heavy", bucket="frame")
        kb.pop_xform()

    # Crown octagonal service deck ring + davit hatch + pressure relief valve stack!
    crown_z = 0.24 + dh - 0.12
    kb.smooth_cylinder_z(0.0, 0.0, crown_z - 0.14, crown_z + 0.16, 0.96, 0.92, segs=24, mat="ic_steel_heavy", bucket="chunky")
    kb.smooth_cylinder_z(0.0, 0.0, crown_z + 0.14, crown_z + 0.28, 0.54, 0.50, segs=20, mat="ic_accent_paint", bucket="frame")
    kb.bolt_ring_z(0.0, 0.0, crown_z + 0.27, 0.44, count=10, bolt_r=0.022, bolt_h=0.028)

    # Hinged maintenance davit hoist arm beside manway
    kb.cylinder((0.72, 0.0, crown_z), (0.72, 0.0, crown_z + 1.18), 0.048, 0.042, 10, "ic_safety_yellow", bucket="fine")
    kb.cylinder((0.72, 0.0, crown_z + 1.12), (0.12, 0.0, crown_z + 1.12), 0.042, 0.036, 10, "ic_safety_yellow", bucket="fine")

    # Twin pressure relief valve stack + brass gauges + warning beacon
    kb.pipe_run([(-0.66, 0.28, crown_z), (-0.66, 0.28, crown_z + 0.78), (-1.02, 0.28, crown_z + 0.78)], 0.075, segs=10, mat="ic_pipe_metal")
    kb.handwheel_valve((-0.66, 0.28, crown_z + 0.48), (-1.0, 0.0, 0.0), radius=0.13)
    kb.cylinder((0.0, -0.68, crown_z + 0.14), (0.0, -0.68, crown_z + 0.95), 0.035, 0.028, 8, "ic_steel_heavy", bucket="fine")
    kb.cylinder((0.0, -0.68, crown_z + 0.92), (0.0, -0.68, crown_z + 1.12), 0.075, 0.06, 10, "loc_emissive_beacon", bucket="raw")

    kb.add_collider_box(-r - 0.14, -r - 0.14, 0.0, r + 0.14, r + 0.14, crown_z + 1.20)
    kb.add_socket("dome_bottom", (0.0, 0.0, 0.0), (0, 0, -1), "silo_stack")


@ind_component("Tank, Silo & Piping", "Conical Silo Hopper & Legs", "Conical discharge hopper with rotary gate valve & 6 X-braced structural legs")
def ic_silo_hopper_legs(kb: IndCompBuilder):
    r_top = 2.64
    h_top = 4.60
    r_leg = 2.74

    # Heavy top ring girder seating ic_silo_barrel_4m at Z=4.60m
    kb.smooth_cylinder_z(0.0, 0.0, h_top - 0.36, h_top, r_top + 0.18, r_top + 0.14, segs=36, mat="ic_steel_heavy", bucket="chunky")
    kb.bolt_ring_z(0.0, 0.0, h_top - 0.01, r_top + 0.06, count=18, bolt_r=0.028, bolt_h=0.036)

    # Smooth 36-seg conical steel discharge hopper funnel (Z=4.28 down to Z=1.75)
    kb.smooth_cylinder_z(0.0, 0.0, 1.75, h_top - 0.30, 0.56, r_top - 0.04, segs=36, mat="ic_steel_primary", bucket="plate")
    kb.smooth_cylinder_z(0.0, 0.0, 2.90, 3.12, 1.66, 1.82, segs=36, mat="loc_trim_arch", bucket="frame", trim_band=5)

    # Pneumatic rotary discharge gate valve + hydraulic actuator + flanged drop chute
    kb.chamfer_box(-0.74, -0.74, 1.18, 0.74, 0.74, 1.82, 0.14, "ic_steel_heavy", bucket="chunky")
    kb.hydraulic_piston((0.72, 0.0, 1.50), (1.72, 0.0, 1.50), r_barrel=0.085)
    kb.handwheel_valve((0.0, 0.74, 1.50), (0.0, 1.0, 0.0), radius=0.18)
    kb.smooth_cylinder_z(0.0, 0.0, 0.56, 1.22, 0.44, 0.52, segs=20, mat="ic_accent_paint", bucket="frame")
    kb.smooth_cylinder_z(0.0, 0.0, 0.50, 0.64, 0.54, 0.54, segs=20, mat="loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.0, 0.48))

    # 6 heavy structural H-column legs + concrete anchor pads + circumferential X-bracing
    leg_pts = []
    for i in range(6):
        ang = math.tau * i / 6.0 + math.pi / 6.0
        lx, ly = math.cos(ang) * r_leg, math.sin(ang) * r_leg
        bx, by = math.cos(ang) * (r_leg + 0.34), math.sin(ang) * (r_leg + 0.34)
        leg_pts.append(((bx, by), (lx, ly)))
        # Concrete anchor pad with -1.5m skirt + bolted steel base plate
        kb.chamfer_box(bx - 0.48, by - 0.48, -1.50, bx + 0.48, by + 0.48, 0.24, 0.10, "ic_concrete_heavy", bucket="chunky")
        kb.chamfer_box(bx - 0.34, by - 0.34, 0.22, bx + 0.34, by + 0.34, 0.34, 0.06, "ic_steel_heavy", bucket="frame")
        kb.bolt_ring_z(bx, by, 0.33, 0.24, count=4, bolt_r=0.025, bolt_h=0.032)
        kb.ibeam((bx, by, 0.28), (lx, ly, h_top - 0.14), width=0.26, depth=0.30, mat="ic_steel_heavy")
        # Radial gusset knee bracing hopper cone to column
        kb.strut_box((lx * 0.92, ly * 0.92, 2.75), (lx * 0.56, ly * 0.56, 2.75), 0.12, 0.16, "ic_steel_primary")

    # X-brace bays between legs (leave bay 0 open on -Y for vehicle/conveyor pass-through!)
    for i in range(6):
        if i in (1, 4):
            continue  # clear drive-through aisle along Y!
        j = (i + 1) % 6
        b0, t0 = leg_pts[i]
        b1, t1 = leg_pts[j]
        kb.cylinder((b0[0], b0[1], 0.55), (t1[0], t1[1], h_top - 0.48), 0.055, 0.055, 8, "ic_steel_primary", bucket="frame")
        kb.cylinder((b1[0], b1[1], 0.55), (t0[0], t0[1], h_top - 0.48), 0.055, 0.055, 8, "ic_steel_primary", bucket="frame")
        kb.strut_box(((b0[0] + t0[0]) * 0.5, (b0[1] + t0[1]) * 0.5, 2.45),
                     ((b1[0] + t1[0]) * 0.5, (b1[1] + t1[1]) * 0.5, 2.45), 0.11, 0.11, "ic_steel_heavy")

    kb.add_collider_box(-r_leg - 0.5, -r_leg - 0.5, -1.5, r_leg + 0.5, r_leg + 0.5, h_top)
    kb.add_socket("base_ground", (0.0, 0.0, 0.0), (0, 0, -1), "foundation")
    kb.add_socket("silo_seat",   (0.0, 0.0, h_top), (0, 0, 1), "silo_stack")


@ind_component("Tank, Silo & Piping", "Industrial Stair Flight", "Perforated anti-slip steel staircase (3.6m rise) with double handrails & kickplate")
def ic_catwalk_stair_flight(kb: IndCompBuilder):
    hw = 0.78  # 1.56m wide clear industrial stair
    rise = GRID_H  # 3.60m exact storey rise!
    run = 4.20
    n_steps = 14
    y_start = -run * 0.5
    y_end = run * 0.5
    step_dy = run / n_steps
    step_dz = rise / n_steps

    # Heavy steel channel stringers on left & right + intermediate support posts
    for sx in (-hw, hw - 0.10):
        kb.prism_yz([
            (y_start - 0.12, 0.0), (y_start + 0.30, 0.0),
            (y_end + 0.10, rise - 0.34), (y_end + 0.85, rise - 0.34),
            (y_end + 0.85, rise), (y_end - 0.05, rise), (y_start - 0.12, 0.28),
        ], sx, sx + 0.10, "ic_steel_heavy", bucket="chunky")
        # Mid-span steel vertical support column down to ground
        kb.ibeam((sx + 0.05, 0.25, 0.0), (sx + 0.05, 0.25, rise * 0.52), width=0.14, depth=0.16, mat="ic_steel_heavy")
        kb.ibeam((sx + 0.05, y_end + 0.65, 0.0), (sx + 0.05, y_end + 0.65, rise - 0.18), width=0.14, depth=0.16, mat="ic_steel_heavy")

    # 14 perforated anti-slip steel grating treads with yellow hazard nosing
    for i in range(n_steps):
        y0 = y_start + i * step_dy
        y1 = y0 + step_dy + 0.04
        zt = (i + 1) * step_dz
        kb.box(-hw + 0.10, y0, zt - 0.06, hw - 0.10, y1, zt, "loc_trim_arch", bucket="plate", trim_band=6)
        kb.box(-hw + 0.12, y0 - 0.01, zt - 0.035, hw - 0.12, y0 + 0.035, zt + 0.005, "ic_safety_yellow", bucket="fine")

    # Top perforated landing platform + kickplate
    kb.box(-hw + 0.08, y_end, rise - 0.12, hw - 0.08, y_end + 0.85, rise, "loc_trim_arch", bucket="plate", trim_band=6)

    # Double tubular steel handrails + solid yellow safety kickplates
    rail_h = 1.08
    for sx in (-hw + 0.05, hw - 0.05):
        # Sloped kickplate toe-board
        kb.prism_yz([
            (y_start, 0.18), (y_end, rise - 0.06), (y_end, rise + 0.14), (y_start, 0.38),
        ], sx - 0.02, sx + 0.02, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.0, 0.48))
        for frac in (0.0, 0.33, 0.67, 1.0):
            py = y_start + frac * run
            pz = frac * rise
            kb.cylinder((sx, py, pz + 0.06), (sx, py, pz + rail_h + 0.06), 0.024, 0.024, 8, "ic_steel_heavy", bucket="fine")
        kb.cylinder((sx, y_end + 0.80, rise), (sx, y_end + 0.80, rise + rail_h), 0.024, 0.024, 8, "ic_steel_heavy", bucket="fine")
        for rh in (rail_h, 0.58):
            kb.cylinder((sx, y_start, rh + 0.06), (sx, y_end, rise + rh + 0.04), 0.026, 0.026, 8, "ic_safety_yellow", bucket="fine")
            kb.cylinder((sx, y_end, rise + rh + 0.04), (sx, y_end + 0.82, rise + rh + 0.04), 0.026, 0.026, 8, "ic_safety_yellow", bucket="fine")

    kb.add_collider_prism_yz([(y_start, 0.0), (y_end, 0.0), (y_end, rise), (y_start, 0.25)], -hw, hw, tag="stairs")
    kb.add_collider_box(-hw, y_end, rise - 0.20, hw, y_end + 0.85, rise, tag="landing")
    kb.add_socket("stair_bottom", (0.0, y_start, 0.0), (0, -1, 0), "walkway")
    kb.add_socket("stair_top",    (0.0, y_end + 0.85, rise), (0, 1, 0), "walkway")


@ind_component("Tank, Silo & Piping", "12m Overhead Pipe Bridge", "12m gusseted steel pipe-rack bridge carrying 3 clamped pipes & cable tray")
def ic_pipe_bridge_12m(kb: IndCompBuilder):
    hl = 6.00  # 12.0m exact span along X
    hw = 1.24  # 2.48m width
    gh = 1.65  # truss depth

    # Twin 12m Warren truss side girders (bottom chord Z=0, top chord Z=gh)
    for sy in (-hw, hw):
        kb.ibeam((-hl, sy, 0.08), (hl, sy, 0.08), width=0.18, depth=0.22, mat="ic_steel_heavy")
        kb.ibeam((-hl, sy, gh), (hl, sy, gh), width=0.18, depth=0.22, mat="ic_steel_heavy")
        n_bays = 6
        bay_w = (2.0 * hl) / n_bays
        for i in range(n_bays):
            xa = -hl + i * bay_w
            xb = xa + bay_w
            kb.strut_box((xa, sy, 0.10), (xa, sy, gh), 0.12, 0.12, "ic_steel_heavy")
            if i % 2 == 0:
                kb.strut_box((xa, sy, 0.14), (xb, sy, gh - 0.06), 0.10, 0.10, "ic_steel_primary")
            else:
                kb.strut_box((xa, sy, gh - 0.06), (xb, sy, 0.14), 0.10, 0.10, "ic_steel_primary")
        kb.strut_box((hl, sy, 0.10), (hl, sy, gh), 0.12, 0.12, "ic_steel_heavy")

    # Cross-bents & pipe support saddles every 2.0m + top electrical cable tray
    for i in range(7):
        bx = -hl + i * 2.0
        kb.box(bx - 0.08, -hw, -0.02, bx + 0.08, hw, 0.16, "ic_steel_heavy", bucket="frame")
        kb.box(bx - 0.07, -hw, gh - 0.06, bx + 0.07, hw, gh + 0.08, "ic_steel_heavy", bucket="frame")

    # 3 clamped pressurized industrial pipes of varied diameters & materials + bolted expansion flanges
    pipe_specs = [
        (-0.62, 0.56, 0.24, "ic_cladding_shell"),  # main insulated transfer trunk
        ( 0.06, 0.52, 0.18, "ic_pipe_metal"),      # high-temp process line
        ( 0.66, 0.48, 0.14, "ic_accent_paint"),    # pressurized return/coolant line
    ]
    for py, pz, rad, pmat in pipe_specs:
        kb.cylinder((-hl, py, pz), (hl, py, pz), rad, rad, 16, mat=pmat, bucket="plate")
        for fx in (-4.0, 0.0, 4.0):
            kb.cylinder((fx - 0.08, py, pz), (fx + 0.08, py, pz), rad * 1.28, rad * 1.28, 16,
                        mat="loc_trim_arch", bucket="frame", trim_band=5)
        for cx in (-5.0, -3.0, -1.0, 1.0, 3.0, 5.0):
            # Pipe clamp U-bracket & saddle block
            kb.box(cx - 0.06, py - rad * 1.15, 0.14, cx + 0.06, py + rad * 1.15, pz, "ic_steel_heavy", bucket="fine")
            kb.hollow_tube((cx - 0.04, py, pz), (cx + 0.04, py, pz), rad * 1.16, rad * 0.98, 14, "ic_steel_heavy", bucket="fine")

    # Inline mid-span pressure relief manifold + red spoked valve wheel + pressure gauge
    kb.chamfer_box(-0.36, -0.18, 0.34, 0.36, 0.34, 0.84, 0.06, "ic_steel_heavy", bucket="frame")
    kb.handwheel_valve((0.0, 0.34, 0.64), (0.0, 1.0, 0.0), radius=0.17)
    kb.pressure_gauge((-0.24, 0.34, 0.70), (0.0, 1.0, 0.0), radius=0.075)

    # Top perforated electrical cable tray + 3 bundled armored power cables
    kb.box(-hl, -0.44, gh + 0.06, hl, 0.44, gh + 0.14, "loc_trim_arch", bucket="frame", trim_band=6)
    for cy in (-0.24, 0.0, 0.24):
        kb.cylinder((-hl, cy, gh + 0.19), (hl, cy, gh + 0.19), 0.048, 0.048, 8, "ic_rubber_matte", bucket="fine")

    # End portal drop-flange gussets (allows mounting on columns or building walls!)
    for sx in (-hl + 0.12, hl - 0.12):
        kb.box(sx - 0.12, -hw - 0.08, -0.35, sx + 0.12, hw + 0.08, 0.10, "ic_steel_heavy", bucket="chunky")

    kb.add_collider_box(-hl, -hw - 0.10, -0.35, hl, hw + 0.10, gh + 0.26)
    kb.add_socket("bridge_west", (-hl, 0.0, 0.0), (-1, 0, 0), "pipe_bridge")
    kb.add_socket("bridge_east", ( hl, 0.0, 0.0), ( 1, 0, 0), "pipe_bridge")


@ind_component("Tank, Silo & Piping", "Booster Pump Manifold Skid", "Compact heavy pump skid with twin horizontal buffer tanks, valves & gauges")
def ic_pump_manifold_skid(kb: IndCompBuilder):
    # Welded heavy I-beam steel base skid (3.8 x 2.3m) w/ hazard end bumpers & forklift slots
    kb.box(-1.90, -1.15, 0.0, 1.90, 1.15, 0.22, "ic_steel_heavy", bucket="chunky")
    kb.box(-1.82, -1.06, 0.20, 1.82, 1.06, 0.28, "loc_trim_arch", bucket="plate", trim_band=6)
    for sx in (-1.0, 1.0):
        kb.box(min(sx * 1.88, sx * 1.95), -1.08, 0.04, max(sx * 1.88, sx * 1.95), 1.08, 0.22,
               "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.0, 0.48))

    # Twin horizontal cylindrical pressure buffer tanks on saddle cradles (rear side Y=-0.42)
    for ty, tz, tmat in ((-0.46, 0.92, "ic_cladding_shell"), (-0.46, 1.66, "ic_accent_paint")):
        # Saddle cradles
        for sx in (-1.05, 0.65):
            kb.box(sx - 0.10, ty - 0.36, 0.26, sx + 0.10, ty + 0.36, tz, "ic_steel_heavy", bucket="frame")
        # Horizontal 24-seg tank shell + domed end caps + bolted band straps
        kb.cylinder((-1.42, ty, tz), (1.02, ty, tz), 0.34, 0.34, 24, mat=tmat, bucket="plate")
        kb.cylinder((-1.42, ty, tz), (-1.58, ty, tz), 0.34, 0.14, 20, mat=tmat, bucket="plate")
        kb.cylinder((1.02, ty, tz), (1.18, ty, tz), 0.34, 0.14, 20, mat=tmat, bucket="plate")
        for bx in (-1.05, -0.20, 0.65):
            kb.cylinder((bx - 0.045, ty, tz), (bx + 0.045, ty, tz), 0.365, 0.365, 24,
                        mat="loc_trim_arch", bucket="fine", trim_band=5)

    # Heavy centrifugal booster pump volute + finned electric drive motor (front-left)
    kb.chamfer_box(-1.52, 0.18, 0.26, -0.05, 0.96, 0.46, 0.05, "ic_steel_heavy", bucket="frame")
    # Finned drive motor barrel
    kb.cylinder((-1.42, 0.56, 0.78), (-0.64, 0.56, 0.78), 0.28, 0.28, 18, mat="ic_steel_primary", bucket="plate")
    for fi in range(7):
        fx = -1.34 + fi * 0.10
        kb.cylinder((fx - 0.018, 0.56, 0.78), (fx + 0.018, 0.56, 0.78), 0.315, 0.315, 18, mat="ic_steel_heavy", bucket="fine")
    # Drive shaft coupling + volute scroll casing
    kb.cylinder((-0.64, 0.56, 0.78), (-0.36, 0.56, 0.78), 0.10, 0.10, 12, mat="ic_chrome_piston", bucket="fine")
    kb.cylinder((-0.36, 0.56, 0.78), (-0.08, 0.56, 0.78), 0.36, 0.32, 20, mat="ic_accent_paint", bucket="frame")

    # Overhead manifold pipe header + 3 red spoked valve wheels + 3 brass pressure gauges!
    kb.pipe_run([(-0.22, 0.56, 1.08), (-0.22, 0.56, 1.72), (1.10, 0.56, 1.72), (1.10, 0.56, 0.46)], 0.085, 12, "ic_pipe_metal")
    kb.pipe_run([(-0.22, 0.56, 1.48), (-0.22, -0.14, 1.48), (-0.22, -0.14, 1.66)], 0.07, 10, "ic_pipe_metal")
    kb.pipe_run([(0.44, 0.56, 1.72), (0.44, -0.12, 1.72), (0.44, -0.12, 0.92)], 0.07, 10, "ic_steel_primary")
    for vx in (-0.02, 0.44, 0.88):
        kb.handwheel_valve((vx, 0.64, 1.72), (0.0, 1.0, 0.0), radius=0.14)
        kb.pressure_gauge((vx, 0.64, 1.94), (0.0, 1.0, 0.0), radius=0.068)

    # NEMA waterproof electrical control cabinet on right end + telemetry LEDs + braided flex cable
    kb.chamfer_box(1.16, 0.12, 0.28, 1.78, 0.94, 1.68, 0.06, "ic_cladding_shell", bucket="plate")
    kb.box(1.24, 0.92, 1.12, 1.70, 0.97, 1.52, "ic_screen_dark", bucket="fine")
    kb.box(1.28, 0.95, 1.24, 1.64, 0.985, 1.46, "loc_emissive_cyan", bucket="raw")
    kb.box(1.28, 0.94, 0.92, 1.46, 0.98, 1.02, "loc_emissive_amber", bucket="raw")
    kb.pipe_run([(1.18, 0.54, 0.72), (0.98, 0.82, 0.52), (-0.68, 0.86, 0.68)], 0.035, 8, "ic_rubber_matte", bucket="fine", collars=False)

    kb.add_collider_box(-1.95, -1.15, 0.0, 1.95, 1.15, 2.06)
    kb.add_socket("skid_base", (0.0, 0.0, 0.0), (0, 0, -1), "prop")
    kb.add_socket("pipe_in",   (-1.90, 0.56, 0.78), (-1, 0, 0), "pipe")
    kb.add_socket("pipe_out",  ( 1.10, 0.56, 0.46), ( 0, 0, -1), "pipe")


# ===========================================================================
# KIT 3: COMPOUND DECKS, FREIGHT & LANDING KIT (6 PARTS)
# ===========================================================================

@ind_component("Compound Decks & Freight", "12x12m Compound Deck Slab", "12x12m heavy concrete deck tile with -4m retaining skirt & expansion joints")
def ic_deck_slab_12m(kb: IndCompBuilder):
    hw = 6.00  # 12x12m tile
    skirt_z = -4.00

    # Deep battered concrete retaining foundation skirt plunging to -4.0m
    ring_top = [(-hw, -hw, -0.26), (hw, -hw, -0.26), (hw, hw, -0.26), (-hw, hw, -0.26)]
    ring_bot = [(-hw - 0.55, -hw - 0.55, skirt_z), (hw + 0.55, -hw - 0.55, skirt_z),
                (hw + 0.55, hw + 0.55, skirt_z), (-hw - 0.55, hw + 0.55, skirt_z)]
    kb.loft_rings([ring_bot, ring_top], mat="ic_concrete_dark", bucket="chunky")

    # 3x3 chamfered heavy poured concrete slab tiles with crisp expansion joint channels (top Z=0.0!)
    tile_w = 4.00
    gap = 0.045
    for ix in range(3):
        for iy in range(3):
            x0 = -hw + ix * tile_w + gap
            x1 = -hw + (ix + 1) * tile_w - gap
            y0 = -hw + iy * tile_w + gap
            y1 = -hw + (iy + 1) * tile_w - gap
            kb.box(x0, y0, -0.28, x1, y1, 0.0, "ic_concrete_heavy", bucket="chunky")

    # Dark steel recessed expansion joint inlay strips & corner drainage grates
    for pos in (-2.0, 2.0):
        kb.box(-hw, pos - gap, -0.14, hw, pos + gap, -0.015, "ic_steel_heavy", bucket="fine")
        kb.box(pos - gap, -hw, -0.14, pos + gap, hw, -0.015, "ic_steel_heavy", bucket="fine")
    for sx in (-4.4, 4.4):
        for sy in (-4.4, 4.4):
            kb.box(sx - 0.34, sy - 0.34, -0.05, sx + 0.34, sy + 0.34, 0.008, "loc_trim_arch", bucket="fine", trim_band=6)

    # Heavy steel retaining edge coping curb + battered concrete skirt buttress piers
    for sy in (-1.0, 1.0):
        kb.box(-hw, min(sy * (hw - 0.22), sy * (hw + 0.06)), -0.34, hw, max(sy * (hw - 0.22), sy * (hw + 0.06)), -0.01, "ic_steel_heavy", bucket="frame")
        for bx in (-4.0, 0.0, 4.0):
            if sy > 0:
                kb.prism_yz([(hw - 0.1, -0.32), (hw + 0.32, -0.45), (hw + 0.82, skirt_z), (hw - 0.1, skirt_z)],
                            bx - 0.34, bx + 0.34, "ic_concrete_heavy", bucket="chunky")
            else:
                kb.prism_yz([(-hw + 0.1, skirt_z), (-hw - 0.82, skirt_z), (-hw - 0.32, -0.45), (-hw + 0.1, -0.32)],
                            bx - 0.34, bx + 0.34, "ic_concrete_heavy", bucket="chunky")

    kb.add_collider_box(-hw, -hw, skirt_z, hw, hw, 0.0)
    kb.add_socket("deck_center", (0.0, 0.0, 0.0), (0, 0, 1), "deck")
    kb.add_socket("edge_n", (0.0,  hw, 0.0), (0,  1, 0), "deck_edge")
    kb.add_socket("edge_s", (0.0, -hw, 0.0), (0, -1, 0), "deck_edge")
    kb.add_socket("edge_e", ( hw, 0.0, 0.0), ( 1, 0, 0), "deck_edge")
    kb.add_socket("edge_w", (-hw, 0.0, 0.0), (-1, 0, 0), "deck_edge")


@ind_component("Compound Decks & Freight", "12x12m Grated Trench Deck", "12x12m deck tile with central recessed pipe/cable trench & steel grating")
def ic_deck_trench_12m(kb: IndCompBuilder):
    hw = 6.00
    tw = 1.28  # 2.56m wide central trench along X
    skirt_z = -4.00
    trench_z = -0.78

    # Deep foundation retaining skirt beneath deck
    ring_top = [(-hw, -hw, trench_z), (hw, -hw, trench_z), (hw, hw, trench_z), (-hw, hw, trench_z)]
    ring_bot = [(-hw - 0.55, -hw - 0.55, skirt_z), (hw + 0.55, -hw - 0.55, skirt_z),
                (hw + 0.55, hw + 0.55, skirt_z), (-hw - 0.55, hw + 0.55, skirt_z)]
    kb.loft_rings([ring_bot, ring_top], mat="ic_concrete_dark", bucket="chunky")

    # North & South concrete deck slabs flanking central utility trench (top Z=0.0)
    for sy in (-1.0, 1.0):
        y0, y1 = (tw, hw) if sy > 0 else (-hw, -tw)
        for ix in range(3):
            x0 = -hw + ix * 4.0 + 0.04
            x1 = -hw + (ix + 1) * 4.0 - 0.04
            kb.box(x0, y0, trench_z, x1, y1, 0.0, "ic_concrete_heavy", bucket="chunky")
        # Heavy steel L-angle trench rim curb + yellow hazard safety stripe edge
        ry = sy * tw
        kb.box(-hw, min(ry, ry + sy * 0.24), -0.14, hw, max(ry, ry + sy * 0.24), 0.015, "ic_steel_heavy", bucket="frame")
        kb.box(-hw, min(ry + sy * 0.24, ry + sy * 0.52), -0.02, hw, max(ry + sy * 0.24, ry + sy * 0.52), 0.012,
               "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.0, 0.48))

    # Recessed dark concrete trench floor & 3 physical subterranean utility pipes + cable tray!
    kb.box(-hw, -tw, trench_z - 0.08, hw, tw, trench_z + 0.04, "ic_concrete_dark", bucket="chunky")
    for py, rad, pmat in ((-0.74, 0.17, "ic_pipe_metal"), (-0.18, 0.14, "ic_cladding_shell"), (0.34, 0.11, "ic_accent_paint")):
        kb.cylinder((-hw, py, trench_z + 0.28), (hw, py, trench_z + 0.28), rad, rad, 14, mat=pmat, bucket="frame")
        for sx in (-4.5, -1.5, 1.5, 4.5):
            kb.box(sx - 0.06, py - rad * 1.2, trench_z + 0.02, sx + 0.06, py + rad * 1.2, trench_z + 0.28, "ic_steel_heavy", bucket="fine")
            kb.cylinder((sx - 0.05, py, trench_z + 0.28), (sx + 0.05, py, trench_z + 0.28), rad * 1.22, rad * 1.22, 12,
                        mat="loc_trim_arch", bucket="fine", trim_band=5)
    # Cable tray + bundled power cables on +Y side of trench
    kb.box(-hw, 0.62, trench_z + 0.20, hw, 1.06, trench_z + 0.26, "ic_steel_heavy", bucket="fine")
    for cy in (0.72, 0.84, 0.96):
        kb.cylinder((-hw, cy, trench_z + 0.30), (hw, cy, trench_z + 0.30), 0.038, 0.038, 8, "ic_rubber_matte", bucket="fine")

    # Cross bearing I-beams & modular removable perforated steel grating panels covering trench (leave small inspection gap!)
    for i in range(6):
        xa = -hw + i * 2.0 + 0.05
        xb = xa + 1.90
        kb.box(xa - 0.05, -tw, -0.14, xa + 0.05, tw, -0.04, "ic_steel_heavy", bucket="frame")
        if i != 3:  # bay 3 left half-open as a visually readable inspected utility bay with valve!
            kb.box(xa, -tw + 0.04, -0.055, xb, tw - 0.04, 0.0, "loc_trim_arch", bucket="plate", trim_band=6)
        else:
            kb.box(xa, -tw + 0.04, -0.055, xa + 0.88, tw - 0.04, 0.0, "loc_trim_arch", bucket="plate", trim_band=6)
            kb.handwheel_valve((xa + 1.38, -0.18, trench_z + 0.48), (0.0, 0.0, 1.0), radius=0.17)

    kb.add_collider_box(-hw, -hw, skirt_z, hw, hw, 0.0)
    kb.add_socket("deck_center", (0.0, 0.0, 0.0), (0, 0, 1), "deck")
    kb.add_socket("trench_west", (-hw, 0.0, 0.0), (-1, 0, 0), "trench")
    kb.add_socket("trench_east", ( hw, 0.0, 0.0), ( 1, 0, 0), "trench")


@ind_component("Compound Decks & Freight", "12x12m Starship Touchdown Pad", "12x12m starship pad with octagonal reticle, corner brackets, approach chevrons & blast grate")
def ic_starport_pad_12m(kb: IndCompBuilder):
    hw = 6.00
    skirt_z = -4.00

    # Deep battered retaining skirt (-4.0m to -0.26m)
    ring_top = [(-hw, -hw, -0.26), (hw, -hw, -0.26), (hw, hw, -0.26), (-hw, hw, -0.26)]
    ring_bot = [(-hw - 0.55, -hw - 0.55, skirt_z), (hw + 0.55, -hw - 0.55, skirt_z),
                (hw + 0.55, hw + 0.55, skirt_z), (-hw - 0.55, hw + 0.55, skirt_z)]
    kb.loft_rings([ring_bot, ring_top], mat="ic_concrete_dark", bucket="chunky")

    # Heavy dark reinforced blast-rated pad slab (top Z=0.0)
    kb.box(-hw, -hw, -0.28, hw, hw, 0.0, "ic_concrete_dark", bucket="chunky")
    kb.chamfer_box(-hw + 0.24, -hw + 0.24, -0.05, hw - 0.24, hw - 0.24, 0.012, 1.35, "ic_steel_heavy", bucket="plate")

    # Central recessed octagonal starship thruster exhaust blast-deflector grate (NO 'H'!)
    kb.chamfer_box(-1.85, -1.85, -0.02, 1.85, 1.85, 0.024, 0.56, "ic_steel_primary", bucket="frame")
    kb.chamfer_box(-1.55, -1.55, -0.01, 1.55, 1.55, 0.028, 0.46, "loc_trim_arch", bucket="plate", trim_band=6)
    # Crosshair alignment bars framing central thruster grate
    for sx in (-1.0, 1.0):
        kb.box(min(sx * 1.95, sx * 3.45), -0.14, 0.008, max(sx * 1.95, sx * 3.45), 0.14, 0.026, "ic_safety_yellow", bucket="fine")
        kb.box(-0.14, min(sx * 1.95, sx * 3.45), 0.008, 0.14, max(sx * 1.95, sx * 3.45), 0.026, "ic_safety_yellow", bucket="fine")

    # Geometric octagonal alignment reticle segments around center (radius ~3.8m)
    oct_r = 3.85
    for i in range(8):
        a0 = math.tau * i / 8.0 + math.pi / 8.0
        a1 = math.tau * (i + 1) / 8.0 + math.pi / 8.0
        p0 = (math.cos(a0) * oct_r, math.sin(a0) * oct_r, 0.022)
        p1 = (math.cos(a1) * oct_r, math.sin(a1) * oct_r, 0.022)
        # Leave clean corner gap so it reads as a crisp technical sci-fi reticle!
        v0 = Vector(p0)
        v1 = Vector(p1)
        kb.strut_box(tuple(v0.lerp(v1, 0.12)), tuple(v0.lerp(v1, 0.88)), 0.24, 0.018, "ic_safety_yellow", bucket="fine")

    # 4 bold corner starship landing-gear touchdown brackets + flush perimeter guide light bars!
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cx, cy = sx * 4.95, sy * 4.95
            kb.box(min(cx, cx - sx * 1.45), min(cy, cy - sy * 0.26), 0.008,
                   max(cx, cx - sx * 1.45), max(cy, cy - sy * 0.26), 0.026, "ic_safety_yellow", bucket="fine")
            kb.box(min(cx, cx - sx * 0.26), min(cy, cy - sy * 1.45), 0.008,
                   max(cx, cx - sx * 0.26), max(cy, cy - sy * 1.45), 0.026, "ic_safety_yellow", bucket="fine")
            # Corner armored recessed deck beacon housing
            bx, by = sx * 5.42, sy * 5.42
            kb.chamfer_box(bx - 0.28, by - 0.28, 0.0, bx + 0.28, by + 0.28, 0.14, 0.08, "ic_steel_heavy", bucket="frame")
            kb.cylinder((bx, by, 0.12), (bx, by, 0.24), 0.11, 0.09, 12, "loc_emissive_amber", bucket="raw")

    # 3 bold directional approach chevrons (>>>) pointing along +Y landing vector!
    for ci, cy in enumerate((-5.05, -4.35, -3.65)):
        kb.strut_box((-0.95, cy - 0.34, 0.022), (0.0, cy + 0.18, 0.022), 0.22, 0.018, "ic_safety_yellow", bucket="fine")
        kb.strut_box(( 0.95, cy - 0.34, 0.022), (0.0, cy + 0.18, 0.022), 0.22, 0.018, "ic_safety_yellow", bucket="fine")

    # Flush glowing approach guide light bars on all 4 cardinal edges + PAD A stencil plaque!
    for sy in (-5.58, 5.58):
        kb.box(-1.65, sy - 0.11, 0.005, 1.65, sy + 0.11, 0.032, "loc_emissive_cyan", bucket="raw")
    for sx in (-5.58, 5.58):
        kb.box(sx - 0.11, -1.65, 0.005, sx + 0.11, 1.65, 0.032, "loc_emissive_amber", bucket="raw")
    kb.box(-1.25, 4.15, 0.006, 1.25, 5.05, 0.028, "loc_trim_arch", bucket="fine", trim_band=8, trim_u=(0.34, 0.49))

    kb.add_collider_box(-hw, -hw, skirt_z, hw, hw, 0.02)
    kb.add_socket("pad_center", (0.0, 0.0, 0.0), (0, 0, 1), "pad")
    kb.add_socket("edge_n", (0.0,  hw, 0.0), (0,  1, 0), "deck_edge")
    kb.add_socket("edge_s", (0.0, -hw, 0.0), (0, -1, 0), "deck_edge")
    kb.add_socket("edge_e", ( hw, 0.0, 0.0), ( 1, 0, 0), "deck_edge")
    kb.add_socket("edge_w", (-hw, 0.0, 0.0), (-1, 0, 0), "deck_edge")


@ind_component("Compound Decks & Freight", "Hydraulic Jet-Blast Shield", "Heavy louvered hydraulic jet-blast deflector wall with hazard stripes")
def ic_pad_blast_shield(kb: IndCompBuilder):
    hw = 3.00  # 6.0m wide deflector bay

    # Grounded concrete & dark-steel anchor foundation pad
    kb.chamfer_box(-hw - 0.14, -1.35, -0.60, hw + 0.14, 1.25, 0.24, 0.14, "ic_concrete_heavy", bucket="chunky")
    kb.box(-hw, 0.82, 0.14, hw, 1.26, 0.36, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.0, 0.48))

    # Main 45-degree sloped heavy ribbed steel jet-blast deflector shield (faces +Y toward pad)
    kb.prism_yz([
        (0.76, 0.26), (0.98, 0.26), (-0.72, 2.72), (-0.98, 2.72),
    ], -hw, hw, "ic_steel_primary", bucket="plate")

    # Heavy side armor wing cheek plates & top blast lip cap
    for sx in (-hw, hw - 0.20):
        kb.prism_yz([(0.70, 0.22), (1.06, 0.22), (-0.64, 2.78), (-1.06, 2.78)], sx, sx + 0.20, "ic_steel_heavy", bucket="chunky")
    kb.box(-hw, -1.04, 2.66, hw, -0.64, 2.86, "ic_accent_paint", bucket="frame")

    # 6 physical stepped steel exhaust-deflecting louver baffles along the sloped face!
    for i in range(6):
        t = (i + 0.5) / 6.0
        by = 0.86 - t * 1.62
        bz = 0.38 + t * 2.20
        kb.prism_yz([
            (by + 0.16, bz - 0.08), (by + 0.24, bz - 0.04), (by - 0.04, bz + 0.14), (by - 0.10, bz + 0.10),
        ], -hw + 0.22, hw - 0.22, "ic_steel_heavy", bucket="frame")

    # Stencil hazard plaque & corner pad approach amber strobe beacons
    kb.box(-0.90, 0.12, 1.48, 0.90, 0.34, 1.92, "loc_trim_arch", bucket="fine", trim_band=8, trim_u=(0.34, 0.49))
    for sx in (-hw + 0.10, hw - 0.10):
        kb.cylinder((sx, -0.84, 2.84), (sx, -0.84, 3.04), 0.09, 0.075, 10, "loc_emissive_amber", bucket="raw")

    # 4 rear structural A-buttress ribs + twin heavy hydraulic elevation cylinders!
    for bx in (-2.25, -0.75, 0.75, 2.25):
        kb.prism_yz([(-1.22, 0.22), (-0.86, 0.22), (-0.72, 2.48), (-1.04, 2.48)], bx - 0.09, bx + 0.09, "ic_steel_heavy", bucket="frame")
    for hx in (-1.52, 1.52):
        kb.chamfer_box(hx - 0.20, -1.24, 0.22, hx + 0.20, -0.82, 0.44, 0.05, "ic_steel_heavy", bucket="frame")
        kb.hydraulic_piston((hx, -1.04, 0.36), (hx, -0.34, 1.98), r_barrel=0.105)

    kb.add_collider_box(-hw - 0.14, -1.35, -0.60, hw + 0.14, 1.26, 3.04)
    kb.add_socket("shield_base", (0.0, 0.0, 0.0), (0, 0, -1), "pad_edge")


@ind_component("Compound Decks & Freight", "6m Corrugated ISO Container", "Corrugated 6m ISO freight container with twist-locks, cam bars & decals")
def ic_iso_container_6m(kb: IndCompBuilder):
    hl = 3.02   # 6.04m standard 20ft ISO container
    hw = 1.22   # 2.44m width
    h = 2.59    # 2.59m height

    # Core structural recessed steel shell
    kb.box(-hl + 0.08, -hw + 0.07, 0.12, hl - 0.08, hw - 0.07, h - 0.08, "ic_cargo_paint", bucket="plate")

    # Heavy perimeter structural rails (top/bottom longitudinal & end frames)
    for sy in (-hw, hw - 0.14):
        kb.box(-hl, sy, 0.0, hl, sy + 0.14, 0.16, "ic_steel_heavy", bucket="frame")
        kb.box(-hl, sy, h - 0.14, hl, sy + 0.14, h, "ic_steel_heavy", bucket="frame")
    for sx in (-hl, hl - 0.16):
        kb.box(sx, -hw, 0.0, sx + 0.16, hw, 0.16, "ic_steel_heavy", bucket="frame")
        kb.box(sx, -hw, h - 0.14, sx + 0.16, hw, h, "ic_steel_heavy", bucket="frame")

    # 8 cast ISO corner twist-lock blocks + vertical corner structural posts
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cx = sx * (hl - 0.10)
            cy = sy * (hw - 0.10)
            kb.box(cx - 0.10, cy - 0.10, 0.0, cx + 0.10, cy + 0.10, h, "ic_steel_heavy", bucket="frame")
            for cz in (0.0, h - 0.22):
                kb.chamfer_box(cx - 0.12, cy - 0.12, cz, cx + 0.12, cy + 0.12, cz + 0.22, 0.025, "ic_steel_primary", bucket="fine")

    # 15 deeply corrugated physical vertical ribs along both +Y and -Y sides + roof ribs!
    n_ribs = 15
    for i in range(n_ribs):
        rx = -hl + 0.34 + i * ((2.0 * hl - 0.68) / (n_ribs - 1))
        for sy in (-1.0, 1.0):
            y0, y1 = min(sy * (hw - 0.08), sy * hw), max(sy * (hw - 0.08), sy * hw)
            kb.box(rx - 0.085, y0, 0.18, rx + 0.085, y1, h - 0.16, "ic_cargo_paint", bucket="frame")
        # Corrugated roof ribs
        kb.box(rx - 0.09, -hw + 0.16, h - 0.08, rx + 0.09, hw - 0.16, h + 0.015, "ic_cargo_paint", bucket="fine")

    # Forklift pockets in lower sill
    for fx in (-1.05, 1.05):
        kb.box(fx - 0.22, -hw - 0.01, 0.02, fx + 0.22, hw + 0.01, 0.14, "ic_concrete_dark", bucket="fine")

    # End double cargo doors on +X face with 4 vertical chrome cam-lock bars & latches!
    kb.box(hl - 0.08, -hw + 0.16, 0.18, hl - 0.01, -0.02, h - 0.16, "ic_cargo_paint", bucket="plate")
    kb.box(hl - 0.08,  0.02, 0.18, hl - 0.01, hw - 0.16, h - 0.16, "ic_cargo_paint", bucket="plate")
    for dy in (-0.78, -0.26, 0.26, 0.78):
        kb.cylinder((hl + 0.025, dy, 0.18), (hl + 0.025, dy, h - 0.18), 0.024, 0.024, 8, "ic_chrome_piston", bucket="fine")
        for hz in (0.45, 1.25, 2.05):
            kb.box(hl - 0.02, dy - 0.05, hz - 0.04, hl + 0.055, dy + 0.05, hz + 0.04, "ic_steel_heavy", bucket="fine")
        kb.box(hl + 0.02, dy - 0.02, 0.92, hl + 0.075, dy + 0.22, 0.99, "ic_steel_heavy", bucket="fine")

    # Crisp cargo stencil decals & safety corner stripes on both long sides
    for sy in (-1.0, 1.0):
        y0, y1 = min(sy * (hw - 0.005), sy * (hw + 0.018)), max(sy * (hw - 0.005), sy * (hw + 0.018))
        kb.box(-1.85, y0, 1.48, -0.45, y1, 2.04, "loc_trim_arch", bucket="fine", trim_band=8, trim_u=(0.68, 0.85))
        kb.box( 0.85, y0, 1.56,  2.15, y1, 2.04, "loc_trim_arch", bucket="fine", trim_band=8, trim_u=(0.01, 0.16))

    kb.add_collider_box(-hl, -hw, 0.0, hl, hw, h)
    kb.add_socket("cont_bottom", (0.0, 0.0, 0.0), (0, 0, -1), "cargo")
    kb.add_socket("cont_top",    (0.0, 0.0, h),   (0, 0,  1), "cargo")


@ind_component("Compound Decks & Freight", "Portal Gantry Crane Bay", "Heavy industrial portal gantry crane with I-beam trolley, hoist hook & strobes")
def ic_gantry_crane_bay(kb: IndCompBuilder):
    span_x = 5.60  # 11.2m clear portal span!
    foot_y = 2.45
    h = 7.80

    # Twin rail bogie sill trucks with steel wheels & yellow/black hazard bumpers
    for sx in (-span_x, span_x):
        kb.chamfer_box(sx - 0.42, -foot_y - 0.42, 0.24, sx + 0.42, foot_y + 0.42, 0.72, 0.08, "ic_steel_heavy", bucket="chunky")
        for sy in (-foot_y - 0.42, foot_y + 0.34):
            kb.box(sx - 0.44, sy, 0.26, sx + 0.44, sy + 0.12, 0.68, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.0, 0.48))
        for wy in (-foot_y, -foot_y + 0.78, foot_y - 0.78, foot_y):
            kb.cylinder((sx - 0.22, wy, 0.26), (sx + 0.22, wy, 0.26), 0.26, 0.26, 16, "ic_steel_primary", bucket="frame")
            kb.cylinder((sx - 0.28, wy, 0.26), (sx + 0.28, wy, 0.26), 0.10, 0.10, 10, "ic_chrome_piston", bucket="fine")
        # 4 battered A-frame boxed steel portal legs converging to top saddle beam
        kb.ibeam((sx, -foot_y, 0.68), (sx, -0.74, h - 0.50), width=0.38, depth=0.46, mat="ic_safety_yellow")
        kb.ibeam((sx,  foot_y, 0.68), (sx,  0.74, h - 0.50), width=0.38, depth=0.46, mat="ic_safety_yellow")
        # Horizontal tie beam & side ladder
        kb.ibeam((sx, -1.65, h * 0.48), (sx, 1.65, h * 0.48), width=0.22, depth=0.28, mat="ic_steel_heavy")
        kb.chamfer_box(sx - 0.46, -1.10, h - 0.68, sx + 0.46, 1.10, h + 0.42, 0.08, "ic_steel_heavy", bucket="chunky")
        # Warning strobe beacons on portal shoulders
        kb.cylinder((sx, -0.96, h + 0.42), (sx, -0.96, h + 0.64), 0.085, 0.07, 10, "loc_emissive_amber", bucket="raw")
        kb.cylinder((sx,  0.96, h + 0.42), (sx,  0.96, h + 0.64), 0.085, 0.07, 10, "loc_emissive_amber", bucket="raw")

    # Twin deep overhead plate-box I-beam bridge girders spanning X (-span_x-1.2 .. +span_x+1.2)
    gx_end = span_x + 1.15
    for sy in (-0.64, 0.64):
        kb.box(-gx_end, sy - 0.20, h - 0.48, gx_end, sy + 0.20, h + 0.56, "ic_safety_yellow", bucket="plate")
        kb.box(-gx_end, sy - 0.28, h - 0.52, gx_end, sy + 0.28, h - 0.36, "ic_steel_heavy", bucket="frame")
        kb.box(-gx_end, sy - 0.28, h + 0.46, gx_end, sy + 0.28, h + 0.62, "ic_steel_heavy", bucket="frame")
        # Vertical web stiffener ribs every 1.4m along girders
        for ix in range(9):
            rx = -5.6 + ix * 1.4
            kb.box(rx - 0.04, sy - 0.25, h - 0.40, rx + 0.04, sy + 0.25, h + 0.50, "ic_steel_heavy", bucket="fine")

    # Top maintenance catwalk + safety railing running alongside +Y bridge girder
    kb.box(-span_x + 0.5, 0.88, h + 0.16, span_x - 0.5, 1.62, h + 0.26, "loc_trim_arch", bucket="plate", trim_band=6)
    for rx in (-4.8, -2.4, 0.0, 2.4, 4.8):
        kb.cylinder((rx, 1.58, h + 0.24), (rx, 1.58, h + 1.32), 0.025, 0.025, 8, "ic_steel_heavy", bucket="fine")
    kb.cylinder((-4.8, 1.58, h + 1.32), (4.8, 1.58, h + 1.32), 0.028, 0.028, 8, "ic_safety_yellow", bucket="fine")
    kb.cylinder((-4.8, 1.58, h + 0.82), (4.8, 1.58, h + 0.82), 0.022, 0.022, 8, "ic_safety_yellow", bucket="fine")

    # Wheeled overhead hoist trolley + electric drum motor + 4 wire ropes + heavy hook block!
    tx = -1.25  # parked asymmetrically for lived-in industrial realism
    kb.chamfer_box(tx - 0.88, -0.82, h + 0.56, tx + 0.88, 0.82, h + 1.24, 0.08, "ic_steel_heavy", bucket="frame")
    kb.cylinder((tx - 0.65, 0.0, h + 0.92), (tx + 0.65, 0.0, h + 0.92), 0.30, 0.30, 18, "ic_accent_paint", bucket="frame")
    # 4 steel hoist wire ropes descending to weighted hazard block & forged hook
    block_z = 4.65
    for rx in (-0.24, 0.24):
        for ry in (-0.18, 0.18):
            kb.cylinder((tx + rx, ry, h + 0.60), (tx + rx, ry, block_z + 0.45), 0.020, 0.020, 6, "ic_chrome_piston", bucket="fine")
    kb.chamfer_box(tx - 0.38, -0.28, block_z, tx + 0.38, 0.28, block_z + 0.52, 0.06, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.0, 0.48))
    kb.cylinder((tx, 0.0, block_z), (tx, 0.0, block_z - 0.36), 0.075, 0.06, 10, "ic_steel_heavy", bucket="fine")
    kb.box(tx - 0.09, -0.10, block_z - 0.56, tx + 0.34, 0.10, block_z - 0.34, "ic_steel_heavy", bucket="fine")

    # Walkable/driveable portal collision (legs + top bridge clear underneath!)
    kb.add_collider_box(-span_x - 0.48, -foot_y - 0.46, 0.0, -span_x + 0.48, foot_y + 0.46, h + 0.56)
    kb.add_collider_box( span_x - 0.48, -foot_y - 0.46, 0.0,  span_x + 0.48, foot_y + 0.46, h + 0.56)
    kb.add_collider_box(-gx_end, -1.10, h - 0.52, gx_end, 1.64, h + 1.32)
    kb.add_socket("gantry_center", (0.0, 0.0, 0.0), (0, 0, -1), "gantry")


@ind_component("Compound Decks & Freight", "11m Yard Floodlight Mast", "11m lattice yard floodlight tower with twin LED arrays & electrical cabinet")
def ic_floodlight_mast(kb: IndCompBuilder):
    h = 10.60

    # Octagonal concrete anchor pier (-1.2m skirt) + bolted base flange + 4 corner safety bollards
    kb.chamfer_box(-0.88, -0.88, -1.20, 0.88, 0.88, 0.42, 0.24, "ic_concrete_heavy", bucket="chunky")
    kb.chamfer_box(-0.62, -0.62, 0.40, 0.62, 0.62, 0.54, 0.12, "ic_steel_heavy", bucket="frame")
    kb.bolt_ring_z(0.0, 0.0, 0.53, 0.48, count=8, bolt_r=0.026, bolt_h=0.036)
    for sx in (-0.98, 0.98):
        for sy in (-0.98, 0.98):
            kb.cylinder((sx, sy, 0.0), (sx, sy, 0.86), 0.072, 0.068, 10, "ic_safety_yellow", bucket="fine")

    # Tapered 4-legged open X-braced steel lattice mast (Z=0.50 .. 10.10)
    tiers = 8
    z_bot, z_top = 0.50, h - 0.40
    dz = (z_top - z_bot) / tiers

    def half_w(z):
        t = (z - z_bot) / (z_top - z_bot)
        return 0.48 * (1.0 - t) + 0.22 * t

    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            kb.cylinder((sx * half_w(z_bot), sy * half_w(z_bot), z_bot),
                        (sx * half_w(z_top), sy * half_w(z_top), z_top), 0.048, 0.036, 8, "ic_steel_heavy", bucket="frame")

    for ti in range(tiers):
        za = z_bot + ti * dz
        zb = za + dz
        wa, wb = half_w(za), half_w(zb)
        ca = [(-wa, -wa), (wa, -wa), (wa, wa), (-wa, wa)]
        cb = [(-wb, -wb), (wb, -wb), (wb, wb), (-wb, wb)]
        for i in range(4):
            j = (i + 1) % 4
            kb.cylinder((cb[i][0], cb[i][1], zb), (cb[j][0], cb[j][1], zb), 0.024, 0.024, 6, "ic_steel_primary", bucket="fine")
            kb.cylinder((ca[i][0], ca[i][1], za), (cb[j][0], cb[j][1], zb), 0.020, 0.020, 6, "ic_steel_primary", bucket="fine")
            kb.cylinder((ca[j][0], ca[j][1], za), (cb[i][0], cb[i][1], zb), 0.020, 0.020, 6, "ic_steel_primary", bucket="fine")

    # Waterproof electrical junction/transformer cabinet mounted on mast at Z=1.15..2.05
    kb.chamfer_box(-0.36, 0.36, 1.15, 0.36, 0.74, 2.05, 0.05, "ic_cladding_shell", bucket="plate")
    kb.box(-0.28, 0.72, 1.72, 0.28, 0.76, 1.92, "loc_trim_arch", bucket="fine", trim_band=0, trim_u=(0.0, 0.48))
    kb.cylinder((0.26, 0.46, 2.05), (0.20, 0.26, z_top), 0.026, 0.026, 8, "ic_rubber_matte", bucket="fine")

    # Top steel crossbar & twin angled multi-LED industrial floodlight arrays facing +Y!
    kb.box(-1.26, -0.18, z_top - 0.08, 1.26, 0.18, z_top + 0.16, "ic_steel_heavy", bucket="frame")
    for fx in (-0.68, 0.68):
        kb.push_xform(Matrix.Translation((fx, 0.24, z_top + 0.12)) @ Matrix.Rotation(math.radians(-26.0), 4, "X"))
        # Finned heatsink lamp housing + glare hood visor + emissive LED array
        kb.chamfer_box(-0.46, -0.18, -0.26, 0.46, 0.14, 0.26, 0.04, "ic_steel_heavy", bucket="frame")
        for rx in (-0.32, -0.16, 0.0, 0.16, 0.32):
            kb.box(rx - 0.02, -0.24, -0.22, rx + 0.02, -0.16, 0.22, "ic_steel_primary", bucket="fine")
        kb.box(-0.42, 0.12, -0.20, 0.42, 0.16, 0.20, "ic_flood_led", bucket="raw")
        kb.prism_yz([(0.10, 0.22), (0.38, 0.16), (0.38, 0.24), (0.10, 0.28)], -0.46, 0.46, "ic_steel_heavy", bucket="fine")
        kb.pop_xform()

    # Top obstruction beacon mast
    kb.cylinder((0.0, 0.0, z_top + 0.16), (0.0, 0.0, h + 0.42), 0.026, 0.020, 8, "ic_steel_heavy", bucket="fine")
    kb.cylinder((0.0, 0.0, h + 0.36), (0.0, 0.0, h + 0.54), 0.065, 0.05, 10, "loc_emissive_beacon", bucket="raw")

    kb.add_collider_box(-1.05, -1.05, -1.2, 1.05, 1.05, h + 0.54)
    kb.add_socket("mast_base", (0.0, 0.0, 0.0), (0, 0, -1), "prop")


# ===========================================================================
# KIT 4: HIGH-DETAIL INTERIOR OPERATIONS & INDUSTRIAL PROP KIT (6 PARTS)
# ===========================================================================

@ind_component("Interior Ops & Props", "Ergonomic Operator Chair", "Sculpted 5-star caster ergonomic operator chair with contoured cushion & arms")
def ic_int_ergo_chair(kb: IndCompBuilder):
    # 5-star cast alloy caster base + 5 twin-wheel hooded casters
    kb.cylinder((0.0, 0.0, 0.07), (0.0, 0.0, 0.15), 0.068, 0.056, 12, "ic_steel_heavy", bucket="fine")
    for i in range(5):
        ang = math.tau * i / 5.0
        ca, sa = math.cos(ang), math.sin(ang)
        kb.strut_box((ca * 0.04, sa * 0.04, 0.12), (ca * 0.32, sa * 0.32, 0.075), 0.042, 0.036, "ic_steel_primary", bucket="fine")
        # Twin caster wheels
        wx, wy = ca * 0.32, sa * 0.32
        kb.cylinder((wx, wy, 0.04), (wx, wy, 0.08), 0.022, 0.022, 8, "ic_chrome_piston", bucket="fine")
        kb.cylinder((wx - sa * 0.025, wy + ca * 0.025, 0.028), (wx + sa * 0.025, wy - ca * 0.025, 0.028),
                    0.028, 0.028, 10, "ic_rubber_matte", bucket="fine")

    # Telescopic pneumatic gas-lift column + under-seat tilt housing & adjustment lever
    kb.cylinder((0.0, 0.0, 0.14), (0.0, 0.0, 0.42), 0.034, 0.026, 12, "ic_chrome_piston", bucket="fine")
    kb.chamfer_box(-0.14, -0.14, 0.39, 0.14, 0.14, 0.46, 0.025, "ic_steel_heavy", bucket="fine")
    kb.cylinder((0.12, 0.0, 0.42), (0.28, -0.02, 0.40), 0.010, 0.010, 6, "ic_steel_heavy", bucket="fine")

    # Contoured multi-layered upholstered seat pan (faces +Y)
    kb.chamfer_box(-0.25, -0.24, 0.45, 0.25, 0.24, 0.49, 0.05, "ic_steel_heavy", bucket="fine")
    kb.chamfer_box(-0.24, -0.22, 0.48, 0.24, 0.25, 0.55, 0.06, "ic_rubber_matte", bucket="plate")
    kb.chamfer_box(-0.20, -0.18, 0.54, 0.20, 0.22, 0.57, 0.04, "ic_accent_paint", bucket="fine")

    # Sculpted curved ergonomic spine frame + lumbar backrest + contoured headrest
    kb.prism_yz([(-0.18, 0.42), (-0.28, 0.46), (-0.31, 0.96), (-0.25, 0.96), (-0.22, 0.50), (-0.14, 0.46)],
                -0.065, 0.065, "ic_steel_primary", bucket="frame")
    kb.prism_yz([(-0.25, 0.56), (-0.18, 0.56), (-0.22, 0.98), (-0.29, 0.98)], -0.22, 0.22, "ic_rubber_matte", bucket="plate")
    kb.prism_yz([(-0.24, 0.64), (-0.165, 0.66), (-0.185, 0.80), (-0.25, 0.80)], -0.18, 0.18, "ic_accent_paint", bucket="fine")
    kb.chamfer_box(-0.14, -0.29, 1.00, 0.14, -0.20, 1.14, 0.03, "ic_rubber_matte", bucket="fine")

    # Left & right T-armrests with sculpted forearm pads
    for sx in (-1.0, 1.0):
        ax = sx * 0.27
        kb.box(min(sx * 0.14, ax), -0.05, 0.45, max(sx * 0.14, ax), 0.03, 0.48, "ic_steel_heavy", bucket="fine")
        kb.box(ax - 0.022, -0.04, 0.46, ax + 0.022, 0.03, 0.70, "ic_steel_heavy", bucket="fine")
        kb.chamfer_box(ax - 0.042, -0.14, 0.69, ax + 0.042, 0.16, 0.735, 0.015, "ic_rubber_matte", bucket="fine")

    kb.add_collider_box(-0.34, -0.34, 0.0, 0.34, 0.34, 1.15)
    kb.add_socket("chair_base", (0.0, 0.0, 0.0), (0, 0, -1), "prop")


@ind_component("Interior Ops & Props", "Command Control Desk", "Bevelled angled control console bay with keyboard, dual VESA monitors & cable loom")
def ic_int_command_desk(kb: IndCompBuilder):
    hw = 1.12  # 2.24m wide operator workstation

    # Heavy angled dark-steel cantilevered side pedestals + perforated rear modesty panel
    for sx in (-1.0, 1.0):
        px = sx * (hw - 0.14)
        kb.prism_yz([
            (-0.48, 0.0), (0.36, 0.0), (0.42, 0.12), (0.42, 0.74), (-0.48, 0.74),
        ], px - 0.10, px + 0.10, "ic_steel_heavy", bucket="frame")
    kb.box(-hw + 0.22, -0.44, 0.14, hw - 0.22, -0.36, 0.72, "loc_trim_arch", bucket="frame", trim_band=1)

    # Multi-tier bevelled composite worktop (operator sits on +Y side!)
    kb.prism_yz([
        (-0.52, 0.72), (0.48, 0.72), (0.50, 0.79), (0.24, 0.83), (-0.52, 0.88),
    ], -hw, hw, "ic_cladding_shell", bucket="plate")
    # Dark padded ergonomic wrist rest edge
    kb.box(-hw + 0.06, 0.42, 0.77, hw - 0.06, 0.51, 0.815, "ic_rubber_matte", bucket="fine")

    # Recessed mechanical keyboard deck + rotary trackball + illuminated switch bank
    kb.box(-0.56, 0.12, 0.80, 0.34, 0.38, 0.835, "ic_steel_heavy", bucket="fine")
    kb.box(-0.50, 0.16, 0.83, 0.14, 0.34, 0.848, "ic_rubber_matte", bucket="fine")
    kb.box(-0.48, 0.18, 0.845, 0.10, 0.24, 0.854, "loc_emissive_cyan", bucket="raw")
    # Trackball well + status toggle strip on right
    kb.cylinder((0.56, 0.25, 0.81), (0.56, 0.25, 0.865), 0.048, 0.036, 12, "ic_accent_paint", bucket="fine")
    kb.box(0.72, 0.14, 0.81, 0.96, 0.36, 0.85, "ic_steel_heavy", bucket="fine")
    kb.box(0.76, 0.28, 0.845, 0.92, 0.33, 0.86, "loc_emissive_amber", bucket="raw")

    # Articulated dual-arm VESA monitor stand holding 2 angled crisp framed widescreen displays!
    kb.cylinder((0.0, -0.34, 0.86), (0.0, -0.34, 1.24), 0.042, 0.038, 12, "ic_steel_heavy", bucket="fine")
    kb.box(-0.08, -0.40, 0.86, 0.08, -0.28, 0.92, "ic_steel_primary", bucket="fine")
    for sx, yaw_deg in ((-0.46, 12.0), (0.46, -12.0)):
        kb.strut_box((0.0, -0.34, 1.16), (sx, -0.24, 1.16), 0.036, 0.042, "ic_steel_heavy", bucket="fine")
        kb.push_xform(Matrix.Translation((sx, -0.20, 1.16)) @ Matrix.Rotation(math.radians(yaw_deg), 4, "Z"))
        kb.chamfer_box(-0.42, -0.04, -0.22, 0.42, 0.03, 0.24, 0.02, "ic_steel_heavy", bucket="fine")
        kb.box(-0.38, 0.02, -0.18, 0.38, 0.038, 0.20, "ic_screen_dark", bucket="raw")
        # Crisp glowing telemetry UI bars inside screen bezel
        kb.box(-0.34, 0.036, 0.12, 0.34, 0.043, 0.16, "loc_emissive_cyan", bucket="raw")
        kb.box(-0.34, 0.036, -0.12, -0.04, 0.043, 0.08, "loc_emissive_cyan", bucket="raw")
        kb.box( 0.04, 0.036, -0.12,  0.34, 0.043, 0.02, "loc_emissive_amber", bucket="raw")
        kb.pop_xform()

    # Under-desk UPS battery unit & neat floor cable loom channel
    kb.chamfer_box(-hw + 0.26, -0.36, 0.02, -hw + 0.62, 0.18, 0.46, 0.03, "ic_steel_primary", bucket="frame")
    kb.box(-hw + 0.32, 0.17, 0.36, -hw + 0.44, 0.20, 0.40, "loc_emissive_cyan", bucket="raw")
    kb.pipe_run([(-hw + 0.44, -0.36, 0.22), (0.0, -0.46, 0.04), (0.0, -0.78, 0.04)], 0.032, 8, "ic_rubber_matte", bucket="fine", collars=False)

    kb.add_collider_box(-hw, -0.54, 0.0, hw, 0.52, 1.42)
    kb.add_socket("desk_base", (0.0, 0.0, 0.0), (0, 0, -1), "prop")
    kb.add_socket("chair_slot", (0.0, 0.85, 0.0), (0, 1, 0), "interact")


@ind_component("Interior Ops & Props", "Tactical Holomap Table", "Octagonal tactical holomap pedestal with optical lenses & glowing 3D hologram")
def ic_int_holomap_table(kb: IndCompBuilder):
    # Heavy stepped octagonal steel pedestal base with recessed glowing foot-kick strip
    kb.chamfer_box(-1.08, -1.08, 0.0, 1.08, 1.08, 0.14, 0.42, "ic_steel_heavy", bucket="chunky")
    kb.chamfer_box(-0.92, -0.92, 0.12, 0.92, 0.92, 0.20, 0.36, "loc_emissive_cyan", bucket="raw")
    kb.chamfer_box(-0.84, -0.84, 0.18, 0.84, 0.84, 0.78, 0.32, "ic_steel_primary", bucket="plate")

    # Overhanging chamfered octagonal tactical console rim (Z=0.76..0.98m)
    kb.chamfer_box(-1.24, -1.24, 0.76, 1.24, 1.24, 0.98, 0.48, "ic_cladding_shell", bucket="plate")
    kb.chamfer_box(-1.18, -1.18, 0.96, 1.18, 1.18, 1.02, 0.46, "ic_steel_heavy", bucket="frame")

    # 4 angled operator touch-panel aprons on cardinal sides
    for i in range(4):
        kb.push_xform(Matrix.Rotation(i * math.pi * 0.5, 4, "Z"))
        kb.prism_yz([(0.92, 0.86), (1.30, 0.82), (1.28, 0.96), (0.92, 1.01)], -0.44, 0.44, "ic_steel_heavy", bucket="frame")
        kb.box(-0.34, 1.04, 0.94, 0.34, 1.22, 0.985, "loc_emissive_cyan", bucket="raw")
        kb.pop_xform()

    # Recessed optical emitter projector well + concentric brass/steel lens rings
    kb.smooth_cylinder_z(0.0, 0.0, 0.92, 1.04, 0.86, 0.86, segs=32, mat="ic_screen_dark", bucket="raw")
    kb.hollow_tube((0.0, 0.0, 0.96), (0.0, 0.0, 1.07), 0.90, 0.82, 32, "ic_steel_heavy", bucket="frame")
    kb.hollow_tube((0.0, 0.0, 0.98), (0.0, 0.0, 1.05), 0.56, 0.50, 24, "ic_brass_fitting", bucket="fine")
    kb.smooth_cylinder_z(0.0, 0.0, 0.98, 1.06, 0.24, 0.20, segs=20, mat="ic_holo_emitter", bucket="raw")
    for i in range(4):
        ang = i * math.pi * 0.5 + math.pi * 0.25
        px, py = math.cos(ang) * 0.76, math.sin(ang) * 0.76
        kb.cylinder((px, py, 1.00), (px * 0.86, py * 0.86, 1.14), 0.055, 0.04, 10, "ic_brass_fitting", bucket="fine")

    # Floating translucent 3D holographic terrain / outpost site projection + orbital rings!
    kb.hollow_tube((0.0, 0.0, 1.20), (0.0, 0.0, 1.23), 0.72, 0.69, 32, "ic_holo_emitter", bucket="raw")
    kb.hollow_tube((0.0, 0.0, 1.38), (0.0, 0.0, 1.40), 0.54, 0.52, 28, "ic_holo_emitter", bucket="raw")
    # Stepped glowing 3D outpost terrain + miniature derrick/silo holographic markers
    kb.smooth_cylinder_z(0.0, 0.0, 1.18, 1.24, 0.58, 0.46, segs=18, mat="ic_holo_emitter", bucket="raw")
    kb.smooth_cylinder_z(-0.14, 0.08, 1.24, 1.34, 0.30, 0.20, segs=14, mat="ic_holo_emitter", bucket="raw")
    kb.box(-0.24, 0.02, 1.32, -0.06, 0.16, 1.56, "ic_holo_emitter", bucket="raw")
    kb.cylinder((0.20, -0.12, 1.24), (0.20, -0.12, 1.52), 0.07, 0.04, 10, "ic_holo_emitter", bucket="raw")
    kb.cylinder((0.26, 0.14, 1.24), (0.26, 0.14, 1.44), 0.09, 0.09, 12, "ic_holo_emitter", bucket="raw")

    kb.add_collider_box(-1.30, -1.30, 0.0, 1.30, 1.30, 1.06)
    kb.add_socket("table_base", (0.0, 0.0, 0.0), (0, 0, -1), "prop")


@ind_component("Interior Ops & Props", "6-Blade Industrial Server Rack", "6-blade vented industrial server rack with status LEDs & overhead wire tray")
def ic_int_server_rack(kb: IndCompBuilder):
    hw = 0.44  # 0.88m wide rack
    hd = 0.50  # 1.00m deep
    h = 2.18

    # Heavy bolted steel outer rack cabinet frame + 4 leveling feet
    for sx in (-hw + 0.08, hw - 0.08):
        for sy in (-hd + 0.08, hd - 0.08):
            kb.cylinder((sx, sy, 0.0), (sx, sy, 0.08), 0.045, 0.036, 10, "ic_steel_heavy", bucket="fine")
    kb.chamfer_box(-hw, -hd, 0.06, hw, hd - 0.04, h, 0.04, "ic_steel_heavy", bucket="frame")
    # Side cooling louver panels
    for sx in (-1.0, 1.0):
        kb.box(min(sx * (hw - 0.01), sx * (hw + 0.02)), -0.34, 0.30, max(sx * (hw - 0.01), sx * (hw + 0.02)), 0.34, h - 0.24,
               "loc_trim_arch", bucket="fine", trim_band=1)

    # 6 individually bevelled rack-mount blade chassis with handles, vents & status LEDs!
    for i in range(6):
        z0 = 0.18 + i * 0.31
        z1 = z0 + 0.27
        kb.box(-hw + 0.05, hd - 0.08, z0, hw - 0.05, hd + 0.015, z1, "ic_steel_primary", bucket="fine")
        # Front intake vent grille strip
        kb.box(-hw + 0.12, hd + 0.005, z0 + 0.04, 0.16, hd + 0.028, z1 - 0.04, "loc_trim_arch", bucket="fine", trim_band=1)
        # Dual rack pull-handles on left & right ears
        for sx in (-hw + 0.08, hw - 0.08):
            kb.box(sx - 0.015, hd + 0.01, z0 + 0.04, sx + 0.015, hd + 0.055, z1 - 0.04, "ic_chrome_piston", bucket="fine")
        # Status LED activity strips (cyan healthy + occasional amber disk IO!)
        led_mat = "loc_emissive_amber" if i in (1, 4) else "loc_emissive_cyan"
        kb.box(0.20, hd + 0.01, z0 + 0.16, 0.32, hd + 0.03, z0 + 0.21, led_mat, bucket="raw")
        kb.box(0.20, hd + 0.01, z0 + 0.07, 0.28, hd + 0.03, z0 + 0.11, "loc_emissive_cyan", bucket="raw")

    # Top cable gland hood & overhead wire ladder tray segment
    kb.chamfer_box(-0.28, -0.28, h, 0.28, 0.24, h + 0.14, 0.04, "ic_steel_primary", bucket="fine")
    kb.box(-hw - 0.12, -0.24, h + 0.14, hw + 0.12, 0.18, h + 0.20, "loc_trim_arch", bucket="fine", trim_band=6)
    for cy in (-0.12, 0.0, 0.10):
        kb.cylinder((-hw - 0.12, cy, h + 0.23), (hw + 0.12, cy, h + 0.23), 0.026, 0.026, 8, "ic_rubber_matte", bucket="fine")

    kb.add_collider_box(-hw, -hd, 0.0, hw, hd + 0.06, h + 0.26)
    kb.add_socket("rack_base", (0.0, 0.0, 0.0), (0, 0, -1), "prop")
    kb.add_socket("rack_left", (-hw, 0.0, 0.0), (-1, 0, 0), "rack_row")
    kb.add_socket("rack_right", (hw, 0.0, 0.0), ( 1, 0, 0), "rack_row")


@ind_component("Interior Ops & Props", "Engineering Workbench & Tools", "Heavy steel workbench with vise, oscilloscope, parts bins & tool pegboard")
def ic_int_workbench_tools(kb: IndCompBuilder):
    hw = 1.08  # 2.16m wide workbench
    hd = 0.44  # 0.88m deep
    desk_z = 0.90

    # Braced square-tube steel frame legs + lower storage shelf
    for sx in (-hw + 0.06, hw - 0.06):
        for sy in (-hd + 0.06, hd - 0.06):
            kb.box(sx - 0.04, sy - 0.04, 0.0, sx + 0.04, sy + 0.04, desk_z, "ic_steel_heavy", bucket="frame")
        kb.box(sx - 0.035, -hd + 0.06, 0.22, sx + 0.035, hd - 0.06, 0.28, "ic_steel_heavy", bucket="frame")
    # Lower steel deck shelf + under-bench tool drawer cabinet on right
    kb.box(-hw + 0.06, -hd + 0.06, 0.22, hw - 0.06, hd - 0.06, 0.28, "ic_steel_primary", bucket="plate")
    kb.chamfer_box(0.28, -hd + 0.06, 0.28, hw - 0.08, hd - 0.06, desk_z - 0.04, 0.03, "ic_accent_paint", bucket="plate")
    for di in range(3):
        dz = 0.34 + di * 0.17
        kb.box(0.32, hd - 0.07, dz, hw - 0.12, hd - 0.03, dz + 0.14, "ic_steel_heavy", bucket="fine")
        kb.box(0.56, hd - 0.04, dz + 0.06, 0.78, hd + 0.01, dz + 0.09, "ic_chrome_piston", bucket="fine")

    # Heavy laminated steel-edged butcher/alloy worktop
    kb.box(-hw, -hd, desk_z - 0.06, hw, hd, desk_z, "ic_cladding_shell", bucket="plate")
    kb.box(-hw - 0.01, hd - 0.03, desk_z - 0.065, hw + 0.01, hd + 0.015, desk_z + 0.005, "ic_steel_heavy", bucket="fine")

    # Cast-iron bench vise bolted to front-left corner (jaws + lead screw + T-handle!)
    vx, vy = -0.82, 0.34
    kb.chamfer_box(vx - 0.11, vy - 0.16, desk_z, vx + 0.11, vy + 0.04, desk_z + 0.14, 0.02, "ic_valve_red", bucket="fine")
    kb.box(vx - 0.10, vy + 0.06, desk_z + 0.02, vx + 0.10, vy + 0.13, desk_z + 0.15, "ic_valve_red", bucket="fine")
    kb.cylinder((vx, vy + 0.13, desk_z + 0.07), (vx, vy + 0.22, desk_z + 0.07), 0.022, 0.022, 8, "ic_chrome_piston", bucket="fine")
    kb.cylinder((vx - 0.10, vy + 0.21, desk_z + 0.07), (vx + 0.10, vy + 0.21, desk_z + 0.07), 0.012, 0.012, 6, "ic_chrome_piston", bucket="fine")

    # Benchtop diagnostic oscilloscope w/ glowing waveform screen & rotary dial knobs
    kb.chamfer_box(-0.36, -0.34, desk_z, 0.18, -0.02, desk_z + 0.30, 0.025, "ic_steel_primary", bucket="frame")
    kb.box(-0.30, -0.03, desk_z + 0.06, -0.04, 0.00, desk_z + 0.24, "ic_screen_dark", bucket="raw")
    kb.box(-0.27, -0.005, desk_z + 0.13, -0.07, 0.008, desk_z + 0.17, "loc_emissive_cyan", bucket="raw")
    for kz in (desk_z + 0.09, desk_z + 0.17, desk_z + 0.24):
        kb.cylinder((0.08, -0.02, kz), (0.08, 0.02, kz), 0.022, 0.020, 10, "ic_steel_heavy", bucket="fine")

    # Stacked modular alloy parts bins on right rear
    for bi in range(4):
        bx = 0.36 + bi * 0.17
        kb.box(bx, -0.36, desk_z, bx + 0.14, -0.14, desk_z + 0.12, "ic_safety_yellow" if bi % 2 == 0 else "ic_accent_paint", bucket="fine")

    # Rear vertical tool pegboard back-panel + hanging wrench/driver silhouettes + overhead task light!
    for sx in (-hw + 0.06, hw - 0.06):
        kb.box(sx - 0.035, -hd + 0.02, desk_z, sx + 0.035, -hd + 0.09, 1.88, "ic_steel_heavy", bucket="frame")
    kb.box(-hw + 0.06, -hd + 0.03, desk_z + 0.12, hw - 0.06, -hd + 0.07, 1.68, "loc_trim_arch", bucket="plate", trim_band=6)
    # Mounted wrenches & calipers hanging on pegboard
    for ti, tx in enumerate((-0.72, -0.54, -0.38, -0.22, 0.24, 0.44, 0.66)):
        tl = 0.24 + (ti % 3) * 0.07
        kb.box(tx - 0.018, -hd + 0.07, 1.48 - tl, tx + 0.018, -hd + 0.095, 1.48, "ic_chrome_piston", bucket="fine")
        kb.box(tx - 0.036, -hd + 0.07, 1.44, tx + 0.036, -hd + 0.10, 1.52, "ic_steel_heavy", bucket="fine")
    # Overhead hooded warm LED task light bar
    kb.prism_yz([(-hd + 0.02, 1.74), (-hd + 0.34, 1.72), (-hd + 0.34, 1.84), (-hd + 0.02, 1.88)],
                -hw + 0.04, hw - 0.04, "ic_steel_heavy", bucket="frame")
    kb.box(-hw + 0.14, -hd + 0.10, 1.71, hw - 0.14, -hd + 0.26, 1.75, "loc_emissive_warm", bucket="raw")

    kb.add_collider_box(-hw, -hd, 0.0, hw, hd + 0.22, 1.88)
    kb.add_socket("bench_base", (0.0, 0.0, 0.0), (0, 0, -1), "prop")


@ind_component("Interior Ops & Props", "Industrial Cargo Pallet", "Slatted pallet with sealed alloy crates, pressurized gas cylinders & cargo straps")
def ic_int_storage_pallet(kb: IndCompBuilder):
    hw = 0.74  # 1.48m wide
    hd = 0.62  # 1.24m deep

    # Heavy slatted steel/composite forklift pallet base (Z=0..0.15m)
    for sx in (-hw + 0.08, 0.0, hw - 0.08):
        kb.box(sx - 0.06, -hd, 0.0, sx + 0.06, hd, 0.11, "ic_steel_heavy", bucket="frame")
    for i in range(6):
        sy = -hd + 0.08 + i * ((2.0 * hd - 0.16) / 5.0)
        kb.box(-hw, sy - 0.075, 0.10, hw, sy + 0.075, 0.15, "ic_steel_primary", bucket="frame")

    # Stacked chamfered military-industrial alloy transit crates on left half
    # Lower large crate
    kb.chamfer_box(-0.68, -0.54, 0.15, 0.12, 0.52, 0.76, 0.06, "ic_cargo_paint", bucket="plate")
    kb.box(-0.70, -0.56, 0.68, 0.14, 0.54, 0.78, "ic_steel_heavy", bucket="frame")
    kb.box(-0.68, 0.51, 0.34, 0.08, 0.55, 0.56, "loc_trim_arch", bucket="fine", trim_band=8, trim_u=(0.68, 0.85))
    # Upper compact crate rotated slightly for natural staging!
    kb.push_xform(Matrix.Translation((-0.28, -0.02, 0.76)) @ Matrix.Rotation(math.radians(8.0), 4, "Z"))
    kb.chamfer_box(-0.34, -0.32, 0.0, 0.34, 0.32, 0.44, 0.05, "ic_accent_paint", bucket="plate")
    for lx in (-0.22, 0.22):
        kb.box(lx - 0.03, 0.31, 0.28, lx + 0.03, 0.35, 0.40, "ic_chrome_piston", bucket="fine")
    kb.pop_xform()

    # Twin vertical pressurized industrial gas cylinders strapped in right corner rack
    kb.box(0.18, -0.52, 0.15, 0.68, 0.52, 0.22, "ic_steel_heavy", bucket="frame")
    for cy, cmat in ((-0.24, "ic_cladding_shell"), (0.24, "ic_safety_yellow")):
        kb.smooth_cylinder_z(0.44, cy, 0.20, 1.12, 0.17, 0.17, segs=20, mat=cmat, bucket="plate")
        kb.smooth_cylinder_z(0.44, cy, 1.12, 1.28, 0.17, 0.075, segs=20, mat=cmat, bucket="plate")
        kb.cylinder((0.44, cy, 1.26), (0.44, cy, 1.38), 0.042, 0.042, 10, "ic_brass_fitting", bucket="fine")
        kb.hollow_tube((0.44, cy, 1.24), (0.44, cy, 1.40), 0.11, 0.085, 14, "ic_steel_heavy", bucket="fine")

    # Physical tensioned cargo lashing straps + ratchet buckles wrapping the entire pallet load!
    for sy in (-0.30, 0.28):
        kb.box(-0.71, sy - 0.028, 0.14, -0.67, sy + 0.028, 0.78, "ic_safety_yellow", bucket="fine")
        kb.box( 0.62, sy - 0.028, 0.14,  0.66, sy + 0.028, 0.80, "ic_safety_yellow", bucket="fine")
        kb.box(-0.70, sy - 0.028, 0.76,  0.65, sy + 0.028, 0.80, "ic_safety_yellow", bucket="fine")
        kb.box( 0.16, sy - 0.045, 0.75,  0.28, sy + 0.045, 0.83, "ic_chrome_piston", bucket="fine")

    kb.add_collider_box(-hw, -hd, 0.0, hw, hd, 1.42)
    kb.add_socket("pallet_base", (0.0, 0.0, 0.0), (0, 0, -1), "prop")


# ---------------------------------------------------------------------------
# Build & Export Pipeline
# ---------------------------------------------------------------------------
def build_component(name: str, load_textures: bool = True):
    """Builds one registered Tier-1 industrial component into the active Blender scene."""
    spec = IND_COMPONENTS[name]
    kb = IndCompBuilder(name)
    spec["build"](kb)
    obj, col_obj = kb.finish(load_textures=load_textures)
    return obj, col_obj, kb.sockets


def export_all_components(out_dir: str = IND_MOD_OUT_DIR, load_textures: bool = False) -> dict[str, Any]:
    """Exports all 26 Tier-1 industrial components (.glb + _c.glb) + ind_components.json."""
    t0 = time.time()
    os.makedirs(out_dir, exist_ok=True)
    catalogue: dict[str, Any] = {
        "kit": "industrial_modular_tier1",
        "part_count": len(IND_COMPONENTS),
        "paired_atomic_count": 28,
        "total_modular_surface_parts": len(IND_COMPONENTS) + 28,
        "grid_m": GRID_M,
        "grid_h": GRID_H,
        "materials": {k: v["ue_mi"] for k, v in IC_MATERIAL_SPECS.items()},
        "parts": {},
    }

    print(f"[ind_components] Building & exporting {len(IND_COMPONENTS)} Tier-1 industrial components -> {out_dir}", flush=True)
    total_tris = 0
    for name, spec in IND_COMPONENTS.items():
        clear_scene()
        obj, col_obj, sockets = build_component(name, load_textures=load_textures)

        glb_path = os.path.join(out_dir, f"{name}.glb")
        export_glb(obj, glb_path)

        col_tris = 0
        col_file = None
        if col_obj is not None:
            col_obj.data.calc_loop_triangles()
            col_tris = len(col_obj.data.loop_triangles)
            col_file = f"{name}_c.glb"
            export_glb(col_obj, os.path.join(out_dir, col_file))

        bb = [Vector(c) for c in obj.bound_box]
        bmin = [round(min(v[i] for v in bb), 4) for i in range(3)]
        bmax = [round(max(v[i] for v in bb), 4) for i in range(3)]
        tris = len(obj.data.loop_triangles)
        total_tris += tris
        mats = [m.name for m in obj.data.materials if m is not None]

        catalogue["parts"][name] = {
            "category": spec["category"],
            "label": spec["label"],
            "description": spec["description"],
            "file": f"{name}.glb",
            "collision_file": col_file,
            "triangles": tris,
            "collision_triangles": col_tris,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "materials": mats,
            "sockets": sockets,
        }
        print(f"  {name:26s} | {tris:5d} tris | col {col_tris:3d} tris | {len(mats):2d} mats | {len(sockets)} sockets", flush=True)

    catalogue["total_library_triangles"] = total_tris
    cat_path = os.path.join(out_dir, "ind_components.json")
    with open(cat_path, "w", encoding="utf-8") as f:
        json.dump(catalogue, f, indent=2)
    print(f"[ind_components] Wrote {cat_path} ({len(IND_COMPONENTS)} parts, {total_tris:,} tris) in {time.time() - t0:.1f}s", flush=True)
    return catalogue


if __name__ == "__main__":
    export_all_components(load_textures=False)

"""Tier-1 Modular Orbital Station Component Library (28 Granular High-Detail Atomic Parts).

Addresses Pillar 2C-Station deep modularization: instead of 5 monolithic station chunks,
every orbital station is composed from 28 crisp, bevelled, high-detail Tier-1 atomic
components that snap together into dozens of sub-assemblies AND radically different
orbital stations (Civic Hub, Ring-Refinery, Frontier Relay Outpost, etc.).

Design & Material Standards:
  - Semantic material slots (sc_hull_primary, sc_hull_secondary, sc_hull_accent,
    sc_truss_steel, sc_dark_frame, sc_radiator_panel, sc_cryo_alloy, sc_heat_bell,
    sc_viewport_glass, sc_panoramic_glass, sc_trim_sheet, sc_trim_radiator,
    sc_interior_deck, sc_interior_wall, sc_glow_primary, sc_glow_secondary,
    sc_glow_thermal, sc_glow_beacon) -> 100% re-themeable per faction/planet!
  - Real 2K Tier-0 PBR maps (loc_white_cladding, loc_industrial_steel, loc_curtain_glass,
    loc_trim_arch, loc_interior_finish) + baked 'Wear' vertex color attribute wired
    directly into edge-chipping (Wear.R) & crevice grime (Wear.G) + multi-scale satin-matte
    micro-roughness (zero flat plastic!).
  - Every component has explicit snap sockets, simple convex collision hull (<name>_c.glb),
    weighted normals, crisp bevels, bolts, gussets, and local origin near (0,0,0).
  - Landing pads & hangar decks are 100% sci-fi starship styled (geometric octagonal
    reticles, corner touchdown brackets, directional chevrons, clamp pits — ZERO 'H'!).

28 Registered Components:
  A. Structural Hull & Core (7):
     1. sc_core_octa_hub         2. sc_core_viewport_bay     3. sc_core_armor_cap
     4. sc_axial_spine_truss     5. sc_pressure_collar       6. sc_command_bridge_pod
     7. sc_external_greeble_pack
  B. Habitation Ring (5):
     8. sc_ring_hab_bay_15deg    9. sc_ring_armor_rib       10. sc_ring_spoke_truss
    11. sc_ring_dock_blister    12. sc_counter_ring_arc
  C. Docking, Hangar & Cargo (6):
    13. sc_arm_truss_span       14. sc_hangar_frame_bay     15. sc_hangar_portal_door
    16. sc_landing_pad_ext      17. sc_docking_umbilical    18. sc_orbital_crane
  D. Power, Thermal, Cryo & Comms (6):
    19. sc_radiator_vane_panel  20. sc_radiator_truss_root  21. sc_cryo_tank_quad
    22. sc_reactor_drum         23. sc_comms_spire_mast     24. sc_attitude_thruster_pod
  E. Walkable Station Interior (4):
    25. sc_int_galleria_floor_wedge  26. sc_int_core_pillar_ring
    27. sc_int_mezzanine_arc         28. sc_int_shopfront_bay
"""

from __future__ import annotations

import json
import math
import os
import sys
from typing import Callable, Dict, List, Optional, Sequence, Tuple

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit.geom import (  # noqa: E402
    TEX_DIR,
    _load_image_cached,
    load_trim_bands,
)

# ---------------------------------------------------------------------------
# Semantic 2K PBR Station Material System (Satin-Matte + Wear Edge/Crevice!)
# ---------------------------------------------------------------------------

DEFAULT_SC_MATERIAL_SPECS: Dict[str, dict] = {
    "sc_hull_primary": {
        "tex_set": "loc_white_cladding",
        "uv_scale": 0.16,
        "tint": (0.85, 0.88, 0.92),
        "rough_min": 0.38,
        "rough_max": 0.56,
        "metal_min": 0.10,
        "metal_max": 0.24,
        "normal_strength": 0.95,
        "wear_edge": 0.24,
        "wear_grime": 0.28,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocWhiteCladding",
    },
    "sc_hull_secondary": {
        "tex_set": "loc_industrial_steel",
        "uv_scale": 0.16,
        "tint": (0.48, 0.54, 0.62),
        "rough_min": 0.38,
        "rough_max": 0.56,
        "metal_min": 0.50,
        "metal_max": 0.78,
        "normal_strength": 1.05,
        "wear_edge": 0.30,
        "wear_grime": 0.34,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "sc_hull_accent": {
        "tex_set": "loc_white_cladding",
        "uv_scale": 0.18,
        "tint": (0.24, 0.42, 0.60),
        "rough_min": 0.42,
        "rough_max": 0.60,
        "metal_min": 0.14,
        "metal_max": 0.28,
        "normal_strength": 0.85,
        "wear_edge": 0.36,
        "wear_grime": 0.30,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocWhiteCladding",
    },
    "sc_truss_steel": {
        "tex_set": "loc_industrial_steel",
        "uv_scale": 0.28,
        "tint": (0.56, 0.61, 0.68),
        "rough_min": 0.42,
        "rough_max": 0.60,
        "metal_min": 0.55,
        "metal_max": 0.82,
        "normal_strength": 0.90,
        "wear_edge": 0.26,
        "wear_grime": 0.36,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "sc_dark_frame": {
        "tex_set": "loc_industrial_steel",
        "uv_scale": 0.24,
        "tint": (0.30, 0.34, 0.40),
        "rough_min": 0.44,
        "rough_max": 0.62,
        "metal_min": 0.48,
        "metal_max": 0.74,
        "normal_strength": 0.95,
        "wear_edge": 0.32,
        "wear_grime": 0.38,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "sc_radiator_panel": {
        "tex_set": "loc_industrial_steel",
        "uv_scale": 0.22,
        "tint": (0.24, 0.27, 0.33),
        "rough_min": 0.40,
        "rough_max": 0.56,
        "metal_min": 0.38,
        "metal_max": 0.58,
        "normal_strength": 1.05,
        "wear_edge": 0.22,
        "wear_grime": 0.32,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "sc_cryo_alloy": {
        "tex_set": "loc_white_cladding",
        "uv_scale": 0.20,
        "tint": (0.82, 0.85, 0.89),
        "rough_min": 0.28,
        "rough_max": 0.44,
        "metal_min": 0.72,
        "metal_max": 0.88,
        "normal_strength": 0.70,
        "wear_edge": 0.20,
        "wear_grime": 0.26,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocWhiteCladding",
    },
    "sc_heat_bell": {
        "tex_set": "loc_industrial_steel",
        "uv_scale": 0.32,
        "tint": (0.32, 0.35, 0.46),
        "rough_min": 0.30,
        "rough_max": 0.46,
        "metal_min": 0.80,
        "metal_max": 0.92,
        "normal_strength": 0.75,
        "wear_edge": 0.28,
        "wear_grime": 0.40,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "sc_viewport_glass": {
        "tex_set": "loc_curtain_glass",
        "uv_scale": 0.14,
        "tint": (0.92, 0.97, 1.04),
        "rough_min": 0.08,
        "rough_max": 0.16,
        "metal_min": 0.15,
        "metal_max": 0.28,
        "emissive": (1.00, 0.94, 0.84),
        "emi_strength": 4.2,
        "normal_strength": 0.85,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocCurtainGlass",
    },
    "sc_panoramic_glass": {
        "tex_set": None,
        "uv_scale": 1.0,
        "tint": (0.14, 0.28, 0.38),
        "rough_min": 0.03,
        "rough_max": 0.04,
        "metal_min": 0.02,
        "metal_max": 0.02,
        "alpha": 0.09,
        "ior": 1.32,
        "glass_shadow_bypass": True,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocCurtainGlass",
    },
    "sc_trim_sheet": {
        "tex_set": "loc_trim_arch",
        "uv_scale": 1.0,
        "tint": (0.96, 0.96, 0.96),
        "rough_min": 0.42,
        "rough_max": 0.58,
        "metal_min": 0.40,
        "metal_max": 0.64,
        "emissive": (0.95, 0.98, 1.00),
        "emi_strength": 5.0,
        "normal_strength": 0.95,
        "wear_edge": 0.22,
        "wear_grime": 0.30,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocTrimArch",
    },
    "sc_trim_radiator": {
        "tex_set": "loc_trim_arch",
        "uv_scale": 1.0,
        "tint": (0.94, 0.92, 0.90),
        "rough_min": 0.38,
        "rough_max": 0.52,
        "metal_min": 0.45,
        "metal_max": 0.65,
        "emissive": (1.00, 0.62, 0.18),
        "emi_strength": 11.5,
        "normal_strength": 0.95,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocTrimArch",
    },
    "sc_interior_deck": {
        "tex_set": "loc_interior_finish",
        "uv_scale": 0.26,
        "tint": (0.86, 0.88, 0.90),
        "rough_min": 0.42,
        "rough_max": 0.58,
        "metal_min": 0.06,
        "metal_max": 0.14,
        "normal_strength": 0.80,
        "wear_edge": 0.14,
        "wear_grime": 0.22,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocInteriorFinish",
    },
    "sc_interior_wall": {
        "tex_set": "loc_white_cladding",
        "uv_scale": 0.24,
        "tint": (0.90, 0.91, 0.92),
        "rough_min": 0.46,
        "rough_max": 0.62,
        "metal_min": 0.04,
        "metal_max": 0.10,
        "normal_strength": 0.72,
        "wear_edge": 0.12,
        "wear_grime": 0.20,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocWhiteCladding",
    },
    "sc_glow_primary": {
        "tex_set": None,
        "uv_scale": 1.0,
        "tint": (0.18, 0.88, 1.00),
        "rough_min": 0.22,
        "rough_max": 0.22,
        "metal_min": 0.0,
        "metal_max": 0.0,
        "emissive": (0.18, 0.88, 1.00),
        "emi_strength": 8.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocEmissive_Cyan",
    },
    "sc_glow_secondary": {
        "tex_set": None,
        "uv_scale": 1.0,
        "tint": (1.00, 0.88, 0.66),
        "rough_min": 0.22,
        "rough_max": 0.22,
        "metal_min": 0.0,
        "metal_max": 0.0,
        "emissive": (1.00, 0.86, 0.60),
        "emi_strength": 6.5,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocEmissive_Warm",
    },
    "sc_glow_thermal": {
        "tex_set": None,
        "uv_scale": 1.0,
        "tint": (1.00, 0.54, 0.12),
        "rough_min": 0.24,
        "rough_max": 0.24,
        "metal_min": 0.0,
        "metal_max": 0.0,
        "emissive": (1.00, 0.50, 0.10),
        "emi_strength": 10.5,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocEmissive_Amber",
    },
    "sc_glow_beacon": {
        "tex_set": None,
        "uv_scale": 1.0,
        "tint": (1.00, 0.16, 0.08),
        "rough_min": 0.20,
        "rough_max": 0.20,
        "metal_min": 0.0,
        "metal_max": 0.0,
        "emissive": (1.00, 0.14, 0.06),
        "emi_strength": 13.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocEmissive_Beacon",
    },
}


def ensure_sc_material(
    slot_name: str,
    theme_prefix: str = "",
    overrides: Optional[Dict[str, dict]] = None,
    load_textures: bool = True,
) -> bpy.types.Material:
    """Creates or returns a satin-matte 2K PBR Cycles material with Wear edge-chipping & crevice grime."""
    mat_name = f"{theme_prefix}{slot_name}" if theme_prefix else slot_name
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    spec = dict(DEFAULT_SC_MATERIAL_SPECS[slot_name])
    if overrides and slot_name in overrides:
        spec.update(overrides[slot_name])

    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    tint = spec["tint"]
    alpha = spec.get("alpha", 1.0)
    r_min = spec.get("rough_min", 0.42)
    r_max = spec.get("rough_max", 0.56)
    m_min = spec.get("metal_min", 0.0)
    m_max = spec.get("metal_max", 0.0)

    mat.diffuse_color = (tint[0], tint[1], tint[2], alpha)
    mat.metallic = (m_min + m_max) * 0.5
    mat.roughness = (r_min + r_max) * 0.5

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)

    bsdf.inputs["Base Color"].default_value = (tint[0], tint[1], tint[2], 1.0)
    bsdf.inputs["Metallic"].default_value = m_max
    bsdf.inputs["Roughness"].default_value = (r_min + r_max) * 0.5
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.42
    if "ior" in spec and "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = spec["ior"]
    if alpha < 0.99:
        bsdf.inputs["Alpha"].default_value = alpha
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.24
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.14
            bsdf.inputs["Coat Roughness"].default_value = 0.03
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"

    if spec.get("glass_shadow_bypass", False):
        lp = nt.nodes.new("ShaderNodeLightPath")
        lp.location = (180, 260)
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        transp.location = (180, 140)
        mix_sh = nt.nodes.new("ShaderNodeMixShader")
        mix_sh.location = (440, 60)
        nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
        nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
        nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
        nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    else:
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_set = spec.get("tex_set")
    if load_textures and tex_set is not None:
        col_path = os.path.join(TEX_DIR, f"{tex_set}_col.png")
        nor_path = os.path.join(TEX_DIR, f"{tex_set}_nor.png")
        orm_path = os.path.join(TEX_DIR, f"{tex_set}_orm.png")
        emi_path = os.path.join(TEX_DIR, f"{tex_set}_emi.png")

        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-1180, 0)
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.location = (-980, 0)
        sc = spec.get("uv_scale", 1.0)
        mp.inputs["Scale"].default_value = (sc, sc, 1.0)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

        # Vertex Color 'Wear' (R=convex edge wear, G=concave crevice grime)
        wear_edge = spec.get("wear_edge", 0.0)
        wear_grime = spec.get("wear_grime", 0.0)
        sep_w = None
        if wear_edge > 0.0 or wear_grime > 0.0:
            vcol = nt.nodes.new("ShaderNodeVertexColor")
            vcol.layer_name = "Wear"
            vcol.location = (-960, 480)
            sep_w = nt.nodes.new("ShaderNodeSeparateColor")
            sep_w.location = (-740, 480)
            nt.links.new(vcol.outputs["Color"], sep_w.inputs["Color"])

        # Base Color chain: 2K albedo * tint -> crevice grime darken -> convex edge chipping highlight
        if os.path.exists(col_path):
            n_col = nt.nodes.new("ShaderNodeTexImage")
            n_col.location = (-680, 260)
            n_col.image = _load_image_cached(col_path, "sRGB")
            nt.links.new(mp.outputs["Vector"], n_col.inputs["Vector"])

            color_out = n_col.outputs["Color"]
            if tint != (1.0, 1.0, 1.0):
                mix_t = nt.nodes.new("ShaderNodeMix")
                mix_t.data_type = "RGBA"
                mix_t.blend_type = "MULTIPLY"
                mix_t.location = (-420, 260)
                mix_t.inputs["Factor"].default_value = 1.0
                mix_t.inputs["B"].default_value = (tint[0], tint[1], tint[2], 1.0)
                nt.links.new(color_out, mix_t.inputs["A"])
                color_out = mix_t.outputs["Result"]

            if sep_w is not None and wear_grime > 0.0:
                mul_g = nt.nodes.new("ShaderNodeMath")
                mul_g.operation = "MULTIPLY"
                mul_g.location = (-440, 440)
                mul_g.inputs[1].default_value = wear_grime
                nt.links.new(sep_w.outputs["Green"], mul_g.inputs[0])

                mix_gr = nt.nodes.new("ShaderNodeMix")
                mix_gr.data_type = "RGBA"
                mix_gr.blend_type = "MULTIPLY"
                mix_gr.location = (-220, 320)
                mix_gr.inputs["B"].default_value = (0.28, 0.25, 0.22, 1.0)
                nt.links.new(mul_g.outputs["Value"], mix_gr.inputs["Factor"])
                nt.links.new(color_out, mix_gr.inputs["A"])
                color_out = mix_gr.outputs["Result"]

            if sep_w is not None and wear_edge > 0.0:
                mul_e = nt.nodes.new("ShaderNodeMath")
                mul_e.operation = "MULTIPLY"
                mul_e.location = (-240, 520)
                mul_e.inputs[1].default_value = wear_edge
                nt.links.new(sep_w.outputs["Red"], mul_e.inputs[0])

                mix_ed = nt.nodes.new("ShaderNodeMix")
                mix_ed.data_type = "RGBA"
                mix_ed.blend_type = "MIX"
                mix_ed.location = (-20, 320)
                mix_ed.inputs["B"].default_value = (0.76, 0.79, 0.84, 1.0)
                nt.links.new(mul_e.outputs["Value"], mix_ed.inputs["Factor"])
                nt.links.new(color_out, mix_ed.inputs["A"])
                color_out = mix_ed.outputs["Result"]

            nt.links.new(color_out, bsdf.inputs["Base Color"])

        # ORM Roughness (satin-matte clamped + subtle procedural micro-variation) & Metallic
        if os.path.exists(orm_path):
            n_orm = nt.nodes.new("ShaderNodeTexImage")
            n_orm.location = (-680, -40)
            n_orm.image = _load_image_cached(orm_path, "Non-Color")
            nt.links.new(mp.outputs["Vector"], n_orm.inputs["Vector"])
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            sep.location = (-440, -40)
            nt.links.new(n_orm.outputs["Color"], sep.inputs["Color"])

            rmap = nt.nodes.new("ShaderNodeMapRange")
            rmap.location = (-220, 40)
            rmap.inputs["From Min"].default_value = 0.0
            rmap.inputs["From Max"].default_value = 1.0
            rmap.inputs["To Min"].default_value = r_min
            rmap.inputs["To Max"].default_value = r_max
            nt.links.new(sep.outputs["Green"], rmap.inputs["Value"])

            # Subtle multi-scale procedural surface micro-roughness so big plates never look plastic
            if r_max >= 0.25:
                noise = nt.nodes.new("ShaderNodeTexNoise")
                noise.location = (-440, 140)
                noise.inputs["Scale"].default_value = 0.35
                noise.inputs["Detail"].default_value = 5.0
                noise.inputs["Roughness"].default_value = 0.58
                nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

                nmap_r = nt.nodes.new("ShaderNodeMapRange")
                nmap_r.location = (-220, 180)
                nmap_r.inputs["To Min"].default_value = -0.05
                nmap_r.inputs["To Max"].default_value = 0.05
                nt.links.new(noise.outputs["Fac"], nmap_r.inputs["Value"])

                r_add = nt.nodes.new("ShaderNodeMath")
                r_add.operation = "ADD"
                r_add.use_clamp = True
                r_add.location = (-20, 80)
                nt.links.new(rmap.outputs["Result"], r_add.inputs[0])
                nt.links.new(nmap_r.outputs["Result"], r_add.inputs[1])
                nt.links.new(r_add.outputs["Value"], bsdf.inputs["Roughness"])
            else:
                nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

            mmap = nt.nodes.new("ShaderNodeMapRange")
            mmap.location = (-220, -140)
            mmap.inputs["To Min"].default_value = m_min
            mmap.inputs["To Max"].default_value = m_max
            nt.links.new(sep.outputs["Blue"], mmap.inputs["Value"])
            nt.links.new(mmap.outputs["Result"], bsdf.inputs["Metallic"])

        # DirectX -> OpenGL Normal Map (invert G cleanly)
        if os.path.exists(nor_path):
            n_nor = nt.nodes.new("ShaderNodeTexImage")
            n_nor.location = (-680, -340)
            n_nor.image = _load_image_cached(nor_path, "Non-Color")
            nt.links.new(mp.outputs["Vector"], n_nor.inputs["Vector"])
            sep_n = nt.nodes.new("ShaderNodeSeparateColor")
            sep_n.location = (-420, -340)
            nt.links.new(n_nor.outputs["Color"], sep_n.inputs["Color"])
            inv_g = nt.nodes.new("ShaderNodeMath")
            inv_g.operation = "SUBTRACT"
            inv_g.location = (-240, -360)
            inv_g.inputs[0].default_value = 1.0
            nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])
            comb_n = nt.nodes.new("ShaderNodeCombineColor")
            comb_n.location = (-80, -340)
            nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
            nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
            nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.location = (80, -340)
            nmap.inputs["Strength"].default_value = spec.get("normal_strength", 0.90)
            nt.links.new(comb_n.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

        if spec.get("emissive") is not None and os.path.exists(emi_path):
            n_emi = nt.nodes.new("ShaderNodeTexImage")
            n_emi.location = (-680, -600)
            n_emi.image = _load_image_cached(emi_path, "sRGB")
            nt.links.new(mp.outputs["Vector"], n_emi.inputs["Vector"])
            em = spec["emissive"]
            if em != (1.0, 1.0, 1.0):
                mix_e = nt.nodes.new("ShaderNodeMix")
                mix_e.data_type = "RGBA"
                mix_e.blend_type = "MULTIPLY"
                mix_e.location = (-360, -600)
                mix_e.inputs["Factor"].default_value = 1.0
                mix_e.inputs["B"].default_value = (em[0], em[1], em[2], 1.0)
                nt.links.new(n_emi.outputs["Color"], mix_e.inputs["A"])
                nt.links.new(mix_e.outputs["Result"], bsdf.inputs["Emission Color"])
            else:
                nt.links.new(n_emi.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = spec.get("emi_strength", 4.5)
    elif spec.get("emissive") is not None:
        em = spec["emissive"]
        bsdf.inputs["Emission Color"].default_value = (em[0], em[1], em[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = spec.get("emi_strength", 6.0)

    return mat


# ---------------------------------------------------------------------------
# High-Detail Hard-Surface ComponentBuilder
# ---------------------------------------------------------------------------

class ComponentBuilder:
    """Builds a single Tier-1 granular orbital station component with bevels, trim/arc UVs, Wear & collision."""

    def __init__(self, name: str):
        self.name = name
        self.bm = bmesh.new()
        self.col_bm = bmesh.new()
        self.uv_layer = self.bm.loops.layers.uv.verify()
        self.tb_layer = self.bm.faces.layers.int.new("trim_band")
        self.u0_layer = self.bm.faces.layers.float.new("trim_u0")
        self.u1_layer = self.bm.faces.layers.float.new("trim_u1")
        self.cuv_layer = self.bm.faces.layers.int.new("custom_uv")
        self.mat_map: Dict[str, int] = {}
        self.mat_list: List[str] = []
        self.sockets: List[dict] = []
        self.bands = load_trim_bands()

    def _mat_idx(self, mat_name: str) -> int:
        idx = self.mat_map.get(mat_name)
        if idx is None:
            idx = len(self.mat_list)
            self.mat_map[mat_name] = idx
            self.mat_list.append(mat_name)
        return idx

    def _tag_faces(
        self,
        faces: Sequence[bmesh.types.BMFace],
        mat_name: str,
        smooth: bool = False,
        trim_band: int = -1,
        trim_u: Tuple[float, float] = (0.0, 1.0),
        custom_uv: bool = False,
    ) -> None:
        mi = self._mat_idx(mat_name)
        tb = int(trim_band)
        u0, u1 = float(trim_u[0]), float(trim_u[1])
        cuv = 1 if custom_uv else 0
        for f in faces:
            if f.is_valid:
                f.material_index = mi
                f.smooth = smooth
                f[self.tb_layer] = tb
                f[self.u0_layer] = u0
                f[self.u1_layer] = u1
                f[self.cuv_layer] = cuv

    @staticmethod
    def _xform(
        center: Tuple[float, float, float],
        rot_deg: Optional[Tuple[float, float, float]] = None,
    ) -> Matrix:
        m = Matrix.Translation(Vector(center))
        if rot_deg is not None:
            e = Euler((math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])), "XYZ")
            m = m @ e.to_matrix().to_4x4()
        return m

    def add_socket(
        self,
        name: str,
        pos: Tuple[float, float, float],
        normal: Tuple[float, float, float] = (0.0, 1.0, 0.0),
        kind: str = "snap",
    ) -> None:
        n = Vector(normal)
        if n.length > 1e-6:
            n.normalize()
        self.sockets.append({
            "name": name,
            "pos": [round(pos[0], 3), round(pos[1], 3), round(pos[2], 3)],
            "normal": [round(n.x, 3), round(n.y, 3), round(n.z, 3)],
            "kind": kind,
        })

    def add_col_box(
        self,
        center: Tuple[float, float, float],
        size: Tuple[float, float, float],
        rot_deg: Optional[Tuple[float, float, float]] = None,
    ) -> None:
        sx, sy, sz = size
        if sx <= 1e-4 or sy <= 1e-4 or sz <= 1e-4:
            return
        m = self._xform(center, rot_deg) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        bmesh.ops.create_cube(self.col_bm, size=1.0, matrix=m)

    def box(
        self,
        center: Tuple[float, float, float],
        size: Tuple[float, float, float],
        mat: str,
        rot_deg: Optional[Tuple[float, float, float]] = None,
        bevel: float = 0.0,
        bevel_segs: int = 1,
        collide: bool = False,
        trim_band: int = -1,
        trim_u: Tuple[float, float] = (0.0, 1.0),
    ) -> None:
        sx, sy, sz = size
        if sx <= 1e-4 or sy <= 1e-4 or sz <= 1e-4:
            return
        m = self._xform(center, rot_deg) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        ret = bmesh.ops.create_cube(self.bm, size=1.0, matrix=m)
        verts = ret["verts"]
        faces = list({f for v in verts for f in v.link_faces})
        if bevel > 0.0:
            edges = list({e for f in faces for e in f.edges})
            bev = bmesh.ops.bevel(
                self.bm,
                geom=edges,
                offset=min(bevel, min(sx, sy, sz) * 0.36),
                segments=bevel_segs,
                affect="EDGES",
                clamp_overlap=True,
            )
            faces = list(set(faces) | set(bev["faces"]))
        self._tag_faces(faces, mat, smooth=False, trim_band=trim_band, trim_u=trim_u)
        if collide:
            self.add_col_box(center, size, rot_deg)

    def box_bounds(
        self,
        x0: float, y0: float, z0: float,
        x1: float, y1: float, z1: float,
        mat: str,
        bevel: float = 0.0,
        bevel_segs: int = 1,
        collide: bool = False,
        trim_band: int = -1,
        trim_u: Tuple[float, float] = (0.0, 1.0),
    ) -> None:
        if x0 > x1:
            x0, x1 = x1, x0
        if y0 > y1:
            y0, y1 = y1, y0
        if z0 > z1:
            z0, z1 = z1, z0
        self.box(
            ((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5),
            (x1 - x0, y1 - y0, z1 - z0),
            mat,
            bevel=bevel,
            bevel_segs=bevel_segs,
            collide=collide,
            trim_band=trim_band,
            trim_u=trim_u,
        )

    def chamfer_box(
        self,
        center: Tuple[float, float, float],
        size: Tuple[float, float, float],
        cut: float,
        mat: str,
        trim_band: int = -1,
        trim_u: Tuple[float, float] = (0.0, 1.0),
    ) -> None:
        cx, cy, cz = center
        hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
        c = min(cut, hx * 0.85, hy * 0.85)
        poly = [
            (cx - hx + c, cy - hy), (cx + hx - c, cy - hy),
            (cx + hx, cy - hy + c), (cx + hx, cy + hy - c),
            (cx + hx - c, cy + hy), (cx - hx + c, cy + hy),
            (cx - hx, cy + hy - c), (cx - hx, cy - hy + c),
        ]
        r0 = [(x, y, cz - hz) for x, y in poly]
        r1 = [(x, y, cz + hz) for x, y in poly]
        self.prism_loft([r0, r1], mat, cap_start=True, cap_end=True, smooth=False, trim_band=trim_band, trim_u=trim_u)

    def prism_loft(
        self,
        rings: Sequence[Sequence[Tuple[float, float, float]]],
        mat: str,
        cap_start: bool = True,
        cap_end: bool = True,
        closed_ring: bool = True,
        smooth: bool = False,
        trim_band: int = -1,
        trim_u: Tuple[float, float] = (0.0, 1.0),
        arc_uv: bool = False,
        uv_u_scale: float = 1.0,
        uv_v_scale: float = 1.0,
    ) -> None:
        if len(rings) < 2:
            return
        n = len(rings[0])
        m = len(rings)
        v_rings = [[self.bm.verts.new(Vector(p)) for p in ring] for ring in rings]
        created: List[bmesh.types.BMFace] = []

        u_dist = [0.0] * m
        v_dist = [0.0] * (n + 1)
        if arc_uv:
            for i in range(1, m):
                c0 = sum((Vector(p) for p in rings[i - 1]), Vector()) / n
                c1 = sum((Vector(p) for p in rings[i]), Vector()) / n
                u_dist[i] = u_dist[i - 1] + (c1 - c0).length
            r_mid = rings[m // 2]
            span_n = n if closed_ring else n - 1
            for j in range(span_n):
                p0 = Vector(r_mid[j])
                p1 = Vector(r_mid[(j + 1) % n])
                v_dist[j + 1] = v_dist[j] + (p1 - p0).length

        v0_band, v1_band = 0.0, 1.0
        if 0 <= trim_band < len(self.bands):
            v0_band, v1_band = self.bands[trim_band]["v_blender_safe"]

        span = n if closed_ring else n - 1
        for i in range(m - 1):
            r0, r1 = v_rings[i], v_rings[i + 1]
            for j in range(span):
                jn = (j + 1) % n
                try:
                    f = self.bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
                    created.append(f)
                    if arc_uv:
                        ua = u_dist[i] * uv_u_scale
                        ub = u_dist[i + 1] * uv_u_scale
                        if 0 <= trim_band < len(self.bands):
                            if trim_u != (0.0, 1.0):
                                total_u = max(u_dist[-1], 1e-4)
                                ua = trim_u[0] + (u_dist[i] / total_u) * (trim_u[1] - trim_u[0])
                                ub = trim_u[0] + (u_dist[i + 1] / total_u) * (trim_u[1] - trim_u[0])
                            else:
                                ua = u_dist[i] * 0.16 * uv_u_scale
                                ub = u_dist[i + 1] * 0.16 * uv_u_scale
                            total_v = max(v_dist[span], 1e-4)
                            va = v0_band + (v_dist[j] / total_v) * (v1_band - v0_band)
                            vb = v0_band + (v_dist[j + 1] / total_v) * (v1_band - v0_band)
                        else:
                            va = v_dist[j] * uv_v_scale
                            vb = v_dist[j + 1] * uv_v_scale
                        uvs = ((ua, va), (ua, vb), (ub, vb), (ub, va))
                        for loop, uv in zip(f.loops, uvs):
                            loop[self.uv_layer].uv = uv
                except ValueError:
                    pass

        caps: List[bmesh.types.BMFace] = []
        if cap_start and closed_ring and n >= 3:
            try:
                caps.append(self.bm.faces.new(list(reversed(v_rings[0]))))
            except ValueError:
                pass
        if cap_end and closed_ring and n >= 3:
            try:
                caps.append(self.bm.faces.new(v_rings[-1]))
            except ValueError:
                pass

        all_faces = created + caps
        if all_faces:
            bmesh.ops.recalc_face_normals(self.bm, faces=all_faces)
            self._tag_faces(created, mat, smooth=smooth, trim_band=trim_band, trim_u=trim_u, custom_uv=arc_uv)
            self._tag_faces(caps, mat, smooth=False, trim_band=trim_band, trim_u=trim_u, custom_uv=False)

    def arc_loft(
        self,
        r_ref: float,
        arc_deg: float,
        prof_rz: Sequence[Tuple[float, float]],
        steps: int,
        mat: str,
        cap_ends: bool = True,
        closed_prof: bool = True,
        smooth: bool = True,
        trim_band: int = -1,
        trim_u: Tuple[float, float] = (0.0, 1.0),
        arc_uv: bool = True,
        uv_u_scale: float = 1.0,
        uv_v_scale: float = 1.0,
        a0_deg: Optional[float] = None,
        a1_deg: Optional[float] = None,
    ) -> None:
        """Lofts a 2D (radius, z) profile along a circular arc centered locally around (0, -r_ref, 0).

        At alpha=0, radial outward is +Y and tangent is +X, so local (0,0,0) sits right on the arc midpoint!
        """
        start_d = -arc_deg * 0.5 if a0_deg is None else a0_deg
        end_d = arc_deg * 0.5 if a1_deg is None else a1_deg
        rings = []
        for i in range(steps + 1):
            a = math.radians(start_d + (end_d - start_d) * (i / steps))
            sa, ca = math.sin(a), math.cos(a)
            rings.append([(r * sa, r * ca - r_ref, z) for r, z in prof_rz])
        self.prism_loft(
            rings,
            mat,
            cap_start=cap_ends,
            cap_end=cap_ends,
            closed_ring=closed_prof,
            smooth=smooth,
            trim_band=trim_band,
            trim_u=trim_u,
            arc_uv=arc_uv,
            uv_u_scale=uv_u_scale,
            uv_v_scale=uv_v_scale,
        )

    def cylinder(
        self,
        p0: Tuple[float, float, float],
        p1: Tuple[float, float, float],
        r0: float,
        r1: float,
        segs: int,
        mat: str,
        cap: bool = True,
        smooth: bool = True,
        trim_band: int = -1,
        trim_u: Tuple[float, float] = (0.0, 1.0),
        radial_uv: bool = False,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        axis = v1 - v0
        length = axis.length
        if length < 1e-5:
            return
        if radial_uv or trim_band >= 0:
            d = axis.normalized()
            ref = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.92 else Vector((1.0, 0.0, 0.0))
            e1 = d.cross(ref).normalized()
            e2 = d.cross(e1).normalized()
            vr0, vr1 = [], []
            for i in range(segs):
                ang = 2.0 * math.pi * i / segs
                ca, sa = math.cos(ang), math.sin(ang)
                vr0.append(self.bm.verts.new(v0 + (e1 * ca + e2 * sa) * r0))
                vr1.append(self.bm.verts.new(v1 + (e1 * ca + e2 * sa) * r1))
            sides = []
            circum = 2.0 * math.pi * max(r0, r1)
            v0_b, v1_b = 0.0, length
            if 0 <= trim_band < len(self.bands):
                v0_b, v1_b = self.bands[trim_band]["v_blender_safe"]
            for i in range(segs):
                jn = (i + 1) % segs
                try:
                    f = self.bm.faces.new((vr0[i], vr0[jn], vr1[jn], vr1[i]))
                    sides.append(f)
                    if 0 <= trim_band < len(self.bands):
                        if trim_u != (0.0, 1.0):
                            ua = trim_u[0] + (i / segs) * (trim_u[1] - trim_u[0])
                            ub = trim_u[0] + ((i + 1) / segs) * (trim_u[1] - trim_u[0])
                        else:
                            ua = (i / segs) * circum * 0.16
                            ub = ((i + 1) / segs) * circum * 0.16
                        uvs = ((ua, v0_b), (ub, v0_b), (ub, v1_b), (ua, v1_b))
                    else:
                        ua = (i / segs) * circum
                        ub = ((i + 1) / segs) * circum
                        uvs = ((ua, 0.0), (ub, 0.0), (ub, length), (ua, length))
                    for loop, uv in zip(f.loops, uvs):
                        loop[self.uv_layer].uv = uv
                except ValueError:
                    pass
            caps = []
            if cap and segs >= 3:
                try:
                    caps.append(self.bm.faces.new(list(reversed(vr0))))
                except ValueError:
                    pass
                try:
                    caps.append(self.bm.faces.new(vr1))
                except ValueError:
                    pass
            bmesh.ops.recalc_face_normals(self.bm, faces=sides + caps)
            self._tag_faces(sides, mat, smooth=smooth, trim_band=trim_band, trim_u=trim_u, custom_uv=True)
            self._tag_faces(caps, mat, smooth=False, trim_band=-1, custom_uv=False)
            return

        quat = Vector((0.0, 0.0, 1.0)).rotation_difference(axis.normalized())
        mid = (v0 + v1) * 0.5
        m = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
        ret = bmesh.ops.create_cone(
            self.bm,
            cap_ends=cap,
            cap_tris=False,
            segments=segs,
            radius1=r0,
            radius2=r1,
            depth=length,
            matrix=m,
        )
        faces = list({f for v in ret["verts"] for f in v.link_faces})
        side_faces = [f for f in faces if len(f.verts) == 4]
        cap_faces = [f for f in faces if len(f.verts) != 4]
        self._tag_faces(side_faces, mat, smooth=smooth)
        self._tag_faces(cap_faces, mat, smooth=False)

    def hollow_ring(
        self,
        center: Tuple[float, float, float],
        r_out: float,
        r_in: float,
        z_bot: float,
        z_top: float,
        segs: int,
        mat: str,
        chamfer: float = 0.0,
        smooth: bool = True,
        trim_band: int = -1,
    ) -> None:
        cx, cy, cz = center
        if chamfer > 0.0:
            c = min(chamfer, (r_out - r_in) * 0.35, (z_top - z_bot) * 0.35)
            prof = [
                (r_in + c, z_bot), (r_out - c, z_bot), (r_out, z_bot + c),
                (r_out, z_top - c), (r_out - c, z_top), (r_in + c, z_top),
                (r_in, z_top - c), (r_in, z_bot + c),
            ]
        else:
            prof = [(r_in, z_bot), (r_out, z_bot), (r_out, z_top), (r_in, z_top)]
        rings = []
        for i in range(segs + 1):
            ang = 2.0 * math.pi * i / segs
            ca, sa = math.cos(ang), math.sin(ang)
            rings.append([(cx + r * ca, cy + r * sa, cz + z) for r, z in prof])
        self.prism_loft(rings, mat, cap_start=False, cap_end=False, smooth=smooth, trim_band=trim_band, arc_uv=(trim_band >= 0))

    def sphere(
        self,
        center: Tuple[float, float, float],
        radius: float,
        u_segs: int,
        v_segs: int,
        mat: str,
        smooth: bool = True,
    ) -> None:
        m = Matrix.Translation(Vector(center))
        ret = bmesh.ops.create_uvsphere(self.bm, u_segments=u_segs, v_segments=v_segs, radius=radius, matrix=m)
        faces = list({f for v in ret["verts"] for f in v.link_faces})
        self._tag_faces(faces, mat, smooth=smooth)

    def bolt_ring(
        self,
        center: Tuple[float, float, float],
        axis: Tuple[float, float, float],
        radius: float,
        count: int,
        bolt_r: float = 0.14,
        bolt_h: float = 0.18,
        mat: str = "sc_truss_steel",
    ) -> None:
        c = Vector(center)
        d = Vector(axis).normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        e1 = d.cross(ref).normalized()
        e2 = d.cross(e1).normalized()
        for i in range(count):
            ang = 2.0 * math.pi * i / count
            p = c + (e1 * math.cos(ang) + e2 * math.sin(ang)) * radius
            self.cylinder(tuple(p - d * (bolt_h * 0.5)), tuple(p + d * (bolt_h * 0.5)), bolt_r, bolt_r, 6, mat, smooth=False)

    def pipe_run(
        self,
        points: Sequence[Tuple[float, float, float]],
        radius: float,
        mat: str = "sc_truss_steel",
        collar_mat: str = "sc_dark_frame",
        segs: int = 10,
        collars: bool = True,
    ) -> None:
        pts = [Vector(p) for p in points]
        for i in range(len(pts) - 1):
            seg = pts[i + 1] - pts[i]
            if seg.length < 1e-4:
                continue
            self.cylinder(tuple(pts[i]), tuple(pts[i + 1]), radius, radius, segs, mat, smooth=True)
            if collars and seg.length > radius * 5.0:
                d = seg.normalized()
                for frac in (0.16, 0.50, 0.84):
                    c = pts[i].lerp(pts[i + 1], frac)
                    self.cylinder(tuple(c - d * (radius * 0.55)), tuple(c + d * (radius * 0.55)), radius * 1.28, radius * 1.28, segs, collar_mat, smooth=False)
        for p in pts[1:-1]:
            self.sphere(tuple(p), radius * 1.18, 10, 6, collar_mat, smooth=True)

    def parabolic_dish(
        self,
        center: Tuple[float, float, float],
        aim_dir: Tuple[float, float, float],
        radius: float,
        depth: float,
        mat: str = "sc_hull_primary",
        segs: int = 20,
        rings_n: int = 4,
    ) -> None:
        c = Vector(center)
        d = Vector(aim_dir).normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        e1 = d.cross(ref).normalized()
        e2 = d.cross(e1).normalized()
        thick = max(0.14, radius * 0.055)
        front_r, back_r = [], []
        for rk in range(1, rings_n + 1):
            t = rk / rings_n
            rad = radius * t
            z_off = depth * (t * t)
            rf, rb = [], []
            for i in range(segs):
                ang = 2.0 * math.pi * i / segs
                radial = e1 * math.cos(ang) + e2 * math.sin(ang)
                rf.append(tuple(c + radial * rad + d * z_off))
                rb.append(tuple(c + radial * rad + d * (z_off - thick)))
            front_r.append(rf)
            back_r.append(rb)
        self.prism_loft(back_r + list(reversed(front_r)), mat, cap_start=True, cap_end=True, smooth=True)
        # Rear stiffening hub & feed horn tripod
        self.cylinder(tuple(c - d * (thick * 3.0)), tuple(c), radius * 0.28, radius * 0.34, 10, "sc_dark_frame", smooth=False)
        horn_tip = c + d * (depth * 1.48)
        self.cylinder(tuple(c), tuple(horn_tip), radius * 0.07, radius * 0.035, 10, "sc_dark_frame")
        self.cylinder(tuple(horn_tip), tuple(horn_tip + d * (radius * 0.14)), radius * 0.11, radius * 0.07, 10, "sc_glow_primary")
        for k in range(3):
            ang = 2.0 * math.pi * k / 3.0
            rim_p = c + (e1 * math.cos(ang) + e2 * math.sin(ang)) * (radius * 0.84) + d * (depth * 0.70)
            self.cylinder(tuple(rim_p), tuple(horn_tip), radius * 0.028, radius * 0.022, 6, "sc_truss_steel", smooth=False)

    def truss_beam(
        self,
        p0: Tuple[float, float, float],
        p1: Tuple[float, float, float],
        width: float,
        height: float,
        bays: int,
        mat: str = "sc_truss_steel",
        gusset_mat: str = "sc_hull_secondary",
        chord_r: float = 0.32,
        brace_r: float = 0.16,
        node_collars: bool = True,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        axis = v1 - v0
        length = axis.length
        if length < 1e-4 or bays < 1:
            return
        fwd = axis.normalized()
        up_ref = Vector((0.0, 0.0, 1.0)) if abs(fwd.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        right = fwd.cross(up_ref).normalized()
        up = right.cross(fwd).normalized()

        hw, hh = width * 0.5, height * 0.5
        corners = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]

        def pt(t: float, cx: float, cy: float) -> Tuple[float, float, float]:
            v = v0 + fwd * (t * length) + right * cx + up * cy
            return (v.x, v.y, v.z)

        for cx, cy in corners:
            self.cylinder(pt(0.0, cx, cy), pt(1.0, cx, cy), chord_r, chord_r, 8, mat, smooth=False)

        for i in range(bays + 1):
            t = i / bays
            for k in range(4):
                c0, c1 = corners[k], corners[(k + 1) % 4]
                self.cylinder(pt(t, c0[0], c0[1]), pt(t, c1[0], c1[1]), brace_r, brace_r, 6, mat, smooth=False)
                if node_collars:
                    p_node = Vector(pt(t, c0[0], c0[1]))
                    self.cylinder(
                        tuple(p_node - fwd * (chord_r * 1.15)),
                        tuple(p_node + fwd * (chord_r * 1.15)),
                        chord_r * 1.42,
                        chord_r * 1.42,
                        8,
                        gusset_mat,
                        smooth=False,
                    )
            if i < bays:
                t_next = (i + 1) / bays
                for k in range(4):
                    c0, c1 = corners[k], corners[(k + 1) % 4]
                    if (i + k) % 2 == 0:
                        self.cylinder(pt(t, c0[0], c0[1]), pt(t_next, c1[0], c1[1]), brace_r * 0.85, brace_r * 0.85, 6, mat, smooth=False)
                    else:
                        self.cylinder(pt(t, c1[0], c1[1]), pt(t_next, c0[0], c0[1]), brace_r * 0.85, brace_r * 0.85, 6, mat, smooth=False)

    def _project_box_and_trim_uvs(self, bm: bmesh.types.BMesh) -> None:
        uv_layer = bm.loops.layers.uv.verify()
        tb_layer = bm.faces.layers.int.get("trim_band")
        u0_layer = bm.faces.layers.float.get("trim_u0")
        u1_layer = bm.faces.layers.float.get("trim_u1")
        cuv_layer = bm.faces.layers.int.get("custom_uv")

        for f in bm.faces:
            if cuv_layer is not None and f[cuv_layer] == 1:
                continue
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            tb = f[tb_layer] if tb_layer is not None else -1

            if 0 <= tb < len(self.bands):
                v0, v1 = self.bands[tb]["v_blender_safe"]
                tu0 = f[u0_layer] if u0_layer is not None else 0.0
                tu1 = f[u1_layer] if u1_layer is not None else 1.0
                coords = [l.vert.co for l in f.loops]
                if az >= ax and az >= ay:
                    us = [c.x for c in coords]
                    vs = [c.y for c in coords]
                elif ax >= ay:
                    us = [c.y for c in coords]
                    vs = [c.z for c in coords]
                else:
                    us = [c.x for c in coords]
                    vs = [c.z for c in coords]
                min_u, max_u = min(us), max(us)
                min_v, max_v = min(vs), max(vs)
                du = max(max_u - min_u, 1e-4)
                dv = max(max_v - min_v, 1e-4)
                tall_vertical = (dv > du * 1.8) and (tu0 == 0.0 and tu1 == 1.0) and (tb in (0, 1, 3, 9))
                for l, cu, cv in zip(f.loops, us, vs):
                    if tall_vertical:
                        nu = (cv - min_v) * 0.22
                        nv = (cu - min_u) / du
                        l[uv_layer].uv = (nu, v0 + nv * (v1 - v0))
                    else:
                        nu = (cu - min_u) / du
                        nv = (cv - min_v) / dv
                        if tu0 == 0.0 and tu1 == 1.0:
                            u_val = cu * 0.20
                        else:
                            u_val = tu0 + nu * (tu1 - tu0)
                        l[uv_layer].uv = (u_val, v0 + nv * (v1 - v0))
            else:
                for l in f.loops:
                    c = l.vert.co
                    if az >= ax and az >= ay:
                        l[uv_layer].uv = (c.x, c.y)
                    elif ax >= ay:
                        l[uv_layer].uv = (c.y * (1.0 if n.x >= 0 else -1.0), c.z)
                    else:
                        l[uv_layer].uv = (c.x * (1.0 if n.y >= 0 else -1.0), c.z)

    @staticmethod
    def _bake_wear_vertex_colors(mesh: bpy.types.Mesh) -> None:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        n_verts = len(bm.verts)
        wear_r = np.zeros(n_verts, dtype=np.float32)
        wear_g = np.zeros(n_verts, dtype=np.float32)

        for v in bm.verts:
            convex = 0.0
            concave = 0.0
            for e in v.link_edges:
                if len(e.link_faces) == 2:
                    f0, f1 = e.link_faces[0], e.link_faces[1]
                    dot_n = max(-1.0, min(1.0, f0.normal.dot(f1.normal)))
                    if dot_n < 0.96:
                        ang = math.acos(dot_n)
                        if ang > 0.24:
                            delta = f1.calc_center_median() - f0.calc_center_median()
                            val = min(1.0, (ang - 0.24) / 1.12)
                            if f0.normal.dot(delta) < 0.0:
                                if val > convex:
                                    convex = val
                            else:
                                if val > concave:
                                    concave = val
            wear_r[v.index] = convex
            wear_g[v.index] = concave
        bm.free()

        col_attr = mesh.color_attributes.get("Wear")
        if col_attr is None:
            col_attr = mesh.color_attributes.new("Wear", "BYTE_COLOR", "CORNER")
        loop_verts = np.empty(len(mesh.loops), dtype=np.int32)
        mesh.loops.foreach_get("vertex_index", loop_verts)
        rgba = np.ones((len(mesh.loops), 4), dtype=np.float32)
        rgba[:, 0] = wear_r[loop_verts]
        rgba[:, 1] = wear_g[loop_verts]
        rgba[:, 2] = 0.0
        col_attr.data.foreach_set("color", rgba.reshape(-1))

    def finish(self, load_textures: bool = True) -> Tuple[bpy.types.Object, bpy.types.Object, dict]:
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        self._project_box_and_trim_uvs(self.bm)

        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        for mname in self.mat_list:
            mesh.materials.append(ensure_sc_material(mname, load_textures=load_textures))
        mesh.update()

        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        mesh.set_sharp_from_angle(angle=math.radians(38.0))
        mod = obj.modifiers.new("WEIGHTED_NORMAL", "WEIGHTED_NORMAL")
        mod.keep_sharp = True
        mod.weight = 65
        mod.mode = "FACE_AREA"
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
        self._bake_wear_vertex_colors(obj.data)

        # Build simple convex collision object
        if len(self.col_bm.faces) == 0:
            xs = [v.co.x for v in obj.data.vertices]
            ys = [v.co.y for v in obj.data.vertices]
            zs = [v.co.z for v in obj.data.vertices]
            if xs:
                self.add_col_box(
                    ((min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, (min(zs) + max(zs)) * 0.5),
                    (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)),
                )
        bmesh.ops.recalc_face_normals(self.col_bm, faces=self.col_bm.faces)
        col_mesh = bpy.data.meshes.new(f"{self.name}_c")
        self.col_bm.to_mesh(col_mesh)
        self.col_bm.free()
        col_mesh.update()
        col_obj = bpy.data.objects.new(f"{self.name}_c", col_mesh)
        bpy.context.scene.collection.objects.link(col_obj)

        obj.data.calc_loop_triangles()
        col_obj.data.calc_loop_triangles()

        verts = obj.data.vertices
        xs = [v.co.x for v in verts]
        ys = [v.co.y for v in verts]
        zs = [v.co.z for v in verts]
        bmin = [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)]
        bmax = [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)]
        dims = [round(bmax[i] - bmin[i], 3) for i in range(3)]

        meta = {
            "name": self.name,
            "dimensions_m": dims,
            "bounds": {"min": bmin, "max": bmax},
            "triangles": len(obj.data.loop_triangles),
            "collision_triangles": len(col_obj.data.loop_triangles),
            "materials": [m.name for m in obj.data.materials if m is not None],
            "sockets": self.sockets,
        }
        return obj, col_obj, meta


# ---------------------------------------------------------------------------
# Component Registry
# ---------------------------------------------------------------------------

STATION_COMPONENTS: Dict[str, dict] = {}


def station_component(category: str, label: str, description: str) -> Callable:
    def deco(fn: Callable[[ComponentBuilder], None]) -> Callable[[ComponentBuilder], None]:
        STATION_COMPONENTS[fn.__name__] = {
            "name": fn.__name__,
            "category": category,
            "label": label,
            "description": description,
            "build": fn,
        }
        return fn
    return deco


# ===========================================================================
# CATEGORY A: STRUCTURAL HULL & CORE COMPONENTS (7 PARTS)
# ===========================================================================

@station_component("Hull & Core", "Octa Core Hub", "28x28x16m bevelled octagonal pressurized node with 8 radial + 2 axial docking collars")
def sc_core_octa_hub(b: ComponentBuilder) -> None:
    # Stepped chamfered octagonal core drum (Z in [-8, +8], R = 14m)
    oct_levels = [
        (11.6, -8.0), (13.4, -6.8), (13.6, -4.4), (12.8, -4.0),
        (12.8,  4.0), (13.6,  4.4), (13.4,  6.8), (11.6,  8.0),
    ]
    rings = []
    for rad, z in oct_levels:
        rings.append([
            (rad * math.cos(math.radians(22.5 + 45.0 * i)), rad * math.sin(math.radians(22.5 + 45.0 * i)), z)
            for i in range(8)
        ])
    b.prism_loft(rings, "sc_hull_primary", cap_start=True, cap_end=True, smooth=False)

    # Upper & lower dark structural armor compression belts + faction accent bands
    for sz in (-1.0, 1.0):
        b.hollow_ring((0, 0, sz * 5.6), 13.9, 12.6, -0.75, 0.75, 16, "sc_hull_secondary", chamfer=0.18, smooth=False)
        b.hollow_ring((0, 0, sz * 6.8), 13.6, 12.4, -0.35, 0.35, 16, "sc_hull_accent", chamfer=0.08, smooth=False)
        # Axial docking collars at Z = +/- 8.0m
        b.hollow_ring((0, 0, sz * 7.8), 7.8, 5.2, -0.95, 0.95, 24, "sc_dark_frame", chamfer=0.22)
        b.hollow_ring((0, 0, sz * 8.4), 6.4, 5.3, -0.45, 0.45, 24, "sc_trim_sheet", trim_band=5)
        b.bolt_ring((0, 0, sz * 8.6), (0, 0, sz), 7.1, 16, bolt_r=0.22, bolt_h=0.35)
        b.add_socket(f"axial_{'top' if sz > 0 else 'bot'}", (0.0, 0.0, sz * 8.8), (0.0, 0.0, sz), "axial_core")

    # 8 radial bolted docking collar ports + corner vertical armor buttress ribs
    for i in range(8):
        ang_d = 45.0 * i
        ang = math.radians(ang_d)
        ca, sa = math.cos(ang), math.sin(ang)
        p_in = (ca * 11.4, sa * 11.4, 0.0)
        p_out = (ca * 14.0, sa * 14.0, 0.0)
        b.cylinder(p_in, p_out, 4.4, 4.0, 16, "sc_dark_frame", smooth=False)
        b.cylinder((ca * 13.5, sa * 13.5, 0.0), (ca * 14.3, sa * 14.3, 0.0), 3.6, 3.6, 16, "sc_trim_sheet", trim_band=5)
        b.cylinder((ca * 14.1, sa * 14.1, 0.0), (ca * 14.4, sa * 14.4, 0.0), 2.8, 2.8, 16, "sc_hull_secondary", smooth=False)
        b.bolt_ring((ca * 13.9, sa * 13.9, 0.0), (ca, sa, 0.0), 3.9, 10, bolt_r=0.16, bolt_h=0.28)
        # Flanking status light bars & structural gusset brackets
        for sz in (-4.4, 4.4):
            b.box((ca * 13.2, sa * 13.2, sz), (1.8, 2.2, 0.45), "sc_glow_primary", rot_deg=(0, 0, ang_d))
        b.add_socket(f"radial_{i}", (ca * 14.2, sa * 14.2, 0.0), (ca, sa, 0.0), "radial_port")

        # Corner buttress fin at +22.5 deg
        c_ang = math.radians(ang_d + 22.5)
        cca, csa = math.cos(c_ang), math.sin(c_ang)
        b.box((cca * 13.3, csa * 13.3, 0.0), (2.2, 1.4, 12.6), "sc_hull_secondary", rot_deg=(0, 0, ang_d + 22.5), bevel=0.18)
        b.box((cca * 14.0, csa * 14.0, 0.0), (0.8, 0.55, 8.2), "sc_dark_frame", rot_deg=(0, 0, ang_d + 22.5), bevel=0.06)
        # Vertical pressure pipe running along corner buttress
        b.pipe_run([(cca * 14.3, csa * 14.3, -5.2), (cca * 14.3, csa * 14.3, 5.2)], 0.24, "sc_truss_steel")

    b.add_col_box((0, 0, 0), (28.0, 28.0, 16.0))


@station_component("Hull & Core", "Core Viewport Bay (45 deg)", "45-deg canted panoramic Galleria observation bay — 8 form a full 360-deg core")
def sc_core_viewport_bay(b: ComponentBuilder) -> None:
    # Arc centered locally at (0, -32, 0), R_in = 28m, R_out = 36m, Z in [0, 16m]
    R_REF = 32.0
    ARC = 45.0

    # Lower armored deck plinth & outer walkway ledge (Z = 0..2.8m)
    lower_prof = [
        (28.0, 0.0), (35.8, 0.0), (36.4, 0.9), (36.2, 2.4),
        (34.6, 2.8), (32.4, 2.8), (32.4, 1.1), (28.0, 1.1),
    ]
    b.arc_loft(R_REF, ARC, lower_prof, 10, "sc_hull_primary", smooth=False)
    # Recessed lower armored fascia band + glowing trim line
    b.arc_loft(R_REF, ARC, [(36.15, 0.9), (36.55, 1.0), (36.55, 2.2), (36.15, 2.3)], 10, "sc_hull_secondary", smooth=False)
    b.arc_loft(R_REF, ARC, [(36.48, 2.15), (36.70, 2.15), (36.70, 2.48), (36.48, 2.48)], 10, "sc_glow_primary", smooth=False)

    # Upper overhanging armored cornice brow (Z = 13.0..16.0m)
    upper_prof = [
        (28.0, 14.8), (34.0, 14.8), (35.4, 13.2), (36.4, 13.4),
        (36.2, 15.6), (34.8, 16.0), (28.0, 16.0),
    ]
    b.arc_loft(R_REF, ARC, upper_prof, 10, "sc_hull_primary", smooth=False)
    b.arc_loft(R_REF, ARC, [(36.1, 13.8), (36.6, 13.9), (36.6, 15.1), (36.1, 15.2)], 10, "sc_hull_accent", smooth=False)
    # Interior ceiling soffit light strip & trim kickplate
    b.arc_loft(R_REF, ARC, [(31.8, 1.1), (32.45, 1.1), (32.45, 1.45), (31.8, 1.45)], 8, "sc_trim_sheet", trim_band=7)
    b.arc_loft(R_REF, ARC, [(33.1, 14.4), (33.6, 14.4), (33.6, 14.75), (33.1, 14.75)], 8, "sc_glow_secondary")

    # Canted panoramic armored window glass (shadow-ray bypassed!) from Z=2.6..13.5m
    glass_prof = [(33.0, 2.65), (33.25, 2.65), (34.75, 13.45), (34.50, 13.45)]
    b.arc_loft(R_REF, ARC - 1.2, glass_prof, 10, "sc_panoramic_glass", cap_ends=False, smooth=True)

    # Mid-height horizontal exterior mullion rail + protective catwalk grating
    b.arc_loft(R_REF, ARC, [(33.3, 7.6), (34.4, 7.6), (34.5, 8.2), (33.4, 8.2)], 10, "sc_dark_frame", smooth=False)
    b.arc_loft(R_REF, ARC, [(34.5, 2.4), (36.0, 2.4), (36.0, 2.62), (34.5, 2.62)], 8, "sc_trim_sheet", trim_band=6)

    # Heavy angled vertical structural exoskeleton ribs (4 mullions + 2 massive edge piers)
    for frac, w_rib, mat_r in ((-0.5, 1.65, "sc_hull_secondary"), (-0.17, 0.72, "sc_dark_frame"), (0.17, 0.72, "sc_dark_frame"), (0.5, 1.65, "sc_hull_secondary")):
        a = math.radians(frac * ARC)
        sa, ca = math.sin(a), math.cos(a)
        tx, ty = ca * (w_rib * 0.5), -sa * (w_rib * 0.5)
        # Canted rib polygon in (r, z)
        rib_rz = [(32.2, 0.2), (36.8, 0.2), (37.2, 2.4), (35.4, 13.4), (36.9, 15.8), (32.4, 15.8), (32.2, 13.8), (33.9, 13.2), (32.6, 2.6)]
        ring_l = [(r * sa - tx, r * ca - R_REF - ty, z) for r, z in rib_rz]
        ring_r = [(r * sa + tx, r * ca - R_REF + ty, z) for r, z in rib_rz]
        b.prism_loft([ring_l, ring_r], mat_r, cap_start=True, cap_end=True, smooth=False)
        if w_rib > 1.0:
            # Exterior vertical status light inlay on heavy edge piers
            p_mid = (36.5 * sa, 36.5 * ca - R_REF, 8.0)
            b.box(p_mid, (0.35, 0.55, 7.4), "sc_glow_primary", rot_deg=(0, 0, -frac * ARC))

    b.add_col_box((0.0, 0.0, 1.2), (24.0, 8.0, 2.4))
    b.add_col_box((0.0, 0.0, 15.0), (24.0, 8.0, 2.0))
    b.add_socket("arc_left", (-R_REF * math.sin(math.radians(22.5)), R_REF * math.cos(math.radians(22.5)) - R_REF, 8.0), (-1, 0, 0), "arc_seam")
    b.add_socket("arc_right", (R_REF * math.sin(math.radians(22.5)), R_REF * math.cos(math.radians(22.5)) - R_REF, 8.0), (1, 0, 0), "arc_seam")
    b.add_socket("top_ring", (0.0, 0.0, 16.0), (0, 0, 1), "core_cap")


@station_component("Hull & Core", "Core Polar Armor Cap", "Ribbed chamfered polar bulkhead (R=36->18m) with thruster vents & central airlock")
def sc_core_armor_cap(b: ComponentBuilder) -> None:
    N = 24
    # Multi-stepped tapered armored dome (Z = 0..14m)
    profile = [
        (36.0, 0.0), (36.2, 2.2), (34.4, 3.6), (31.6, 5.2),
        (28.2, 8.4), (23.4, 11.4), (18.2, 13.2), (14.0, 14.0),
    ]
    rings = [
        [(r * math.cos(2 * math.pi * i / N), r * math.sin(2 * math.pi * i / N), z) for i in range(N)]
        for r, z in profile
    ]
    b.prism_loft(rings, "sc_hull_primary", cap_start=True, cap_end=True, smooth=True)

    # Stepped dark armor ring collars + illuminated perimeter ring + faction accent stripe
    b.hollow_ring((0, 0, 1.6), 36.6, 35.0, -0.75, 0.75, 24, "sc_hull_secondary", chamfer=0.2)
    b.hollow_ring((0, 0, 3.8), 34.8, 33.2, -0.42, 0.42, 24, "sc_glow_primary")
    b.hollow_ring((0, 0, 7.4), 29.8, 28.0, -0.85, 0.85, 24, "sc_hull_accent", chamfer=0.2)
    b.hollow_ring((0, 0, 11.4), 23.8, 21.8, -0.65, 0.65, 24, "sc_dark_frame", chamfer=0.16)

    # 8 heavy radial armored spine ribs + recessed thruster vent pods + sensor hatches
    for i in range(8):
        ang_d = 45.0 * i
        ang = math.radians(ang_d)
        ca, sa = math.cos(ang), math.sin(ang)
        # Tapered radial armor rib running up the cap slope
        tx, ty = -sa * 0.95, ca * 0.95
        rib_rz = [(15.2, 13.4), (24.0, 12.2), (32.4, 6.2), (36.8, 2.6), (36.8, 0.2), (34.2, 0.2), (15.2, 11.8)]
        rl = [(r * ca - tx, r * sa - ty, z) for r, z in rib_rz]
        rr = [(r * ca + tx, r * sa + ty, z) for r, z in rib_rz]
        b.prism_loft([rl, rr], "sc_hull_secondary", smooth=False)
        # Recessed vent louver box between ribs
        m_ang = math.radians(ang_d + 22.5)
        mca, msa = math.cos(m_ang), math.sin(m_ang)
        b.box((mca * 28.5, msa * 28.5, 7.6), (3.8, 4.6, 2.6), "sc_dark_frame", rot_deg=(0, -32, ang_d + 22.5), bevel=0.18)
        b.box((mca * 29.4, msa * 29.4, 8.0), (1.2, 3.4, 1.8), "sc_trim_sheet", rot_deg=(0, -32, ang_d + 22.5), trim_band=1)
        # Outer hull hatch plate
        b.box((mca * 21.2, msa * 21.2, 11.8), (3.2, 2.8, 1.4), "sc_hull_primary", rot_deg=(0, -22, ang_d + 22.5), bevel=0.14)

    # Central polar axial docking collar & bolted airlock hatch (Z = 14.0..15.8m)
    b.hollow_ring((0, 0, 14.5), 11.2, 7.4, -0.95, 0.95, 24, "sc_dark_frame", chamfer=0.25)
    b.hollow_ring((0, 0, 15.2), 9.6, 7.8, -0.35, 0.35, 24, "sc_trim_sheet", trim_band=5)
    b.bolt_ring((0, 0, 15.5), (0, 0, 1), 10.3, 18, bolt_r=0.24, bolt_h=0.38)
    b.cylinder((0, 0, 13.6), (0, 0, 14.6), 7.2, 7.2, 24, "sc_hull_secondary", smooth=False)

    b.add_col_box((0, 0, 7.0), (68.0, 68.0, 14.0))
    b.add_socket("base_mount", (0, 0, 0), (0, 0, -1), "core_cap")
    b.add_socket("polar_axial", (0, 0, 15.5), (0, 0, 1), "axial_core")


@station_component("Hull & Core", "Axial Spine Truss (16m)", "10x10x16m open cross-braced structural backbone spine with transfer tube & coolant pipes")
def sc_axial_spine_truss(b: ComponentBuilder) -> None:
    # 4-chord heavy cross-braced structural truss (Z = -8..+8m)
    b.truss_beam((0, 0, -8.0), (0, 0, 8.0), width=8.6, height=8.6, bays=4, mat="sc_truss_steel", gusset_mat="sc_hull_secondary", chord_r=0.42, brace_r=0.20)

    # Central pressurized cylindrical transfer tube with ribbed expansion bellows
    b.cylinder((0, 0, -8.0), (0, 0, 8.0), 2.55, 2.55, 20, "sc_hull_primary", smooth=True, radial_uv=True)
    for z_ring in (-6.0, -2.0, 2.0, 6.0):
        b.hollow_ring((0, 0, z_ring), 3.05, 2.50, -0.38, 0.38, 20, "sc_dark_frame", chamfer=0.08)
    for z_bel in (-0.6, 0.0, 0.6):
        b.hollow_ring((0, 0, z_bel), 2.92, 2.52, -0.18, 0.18, 20, "sc_trim_sheet", trim_band=5)

    # Top & bottom heavy octagonal bolted bulkhead end flanges
    for sz in (-1.0, 1.0):
        b.chamfer_box((0, 0, sz * 7.65), (9.8, 9.8, 0.72), 1.8, "sc_hull_secondary")
        b.bolt_ring((0, 0, sz * 7.95), (0, 0, sz), 4.1, 12, bolt_r=0.18, bolt_h=0.28)

    # 4 vertical insulated coolant/propellant standpipes + corner status markers
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.pipe_run([(sx * 3.1, sy * 3.1, -7.6), (sx * 3.1, sy * 3.1, 7.6)], 0.32, "sc_cryo_alloy", "sc_dark_frame")
            b.box((sx * 4.45, sy * 4.45, 0.0), (0.36, 0.36, 3.2), "sc_glow_primary")

    b.add_col_box((0, 0, 0), (9.8, 9.8, 16.0))
    b.add_socket("axial_bot", (0, 0, -8.0), (0, 0, -1), "axial_spine")
    b.add_socket("axial_top", (0, 0,  8.0), (0, 0,  1), "axial_spine")


@station_component("Hull & Core", "Pressure Coupling Collar", "Bolted airlock & module coupling ring (R=6.2m) with rubber seal, lugs & docking lights")
def sc_pressure_collar(b: ComponentBuilder) -> None:
    # Oriented axially along Z (-1.6..+1.6m)
    b.hollow_ring((0, 0, 0.0), 6.1, 4.1, -1.55, 1.55, 28, "sc_hull_secondary", chamfer=0.26)
    b.hollow_ring((0, 0, 0.0), 6.35, 5.4, -0.58, 0.58, 28, "sc_hull_primary", chamfer=0.14)
    # Dark rubber pressure-seal gaskets at both coupling faces
    for sz in (-1.0, 1.0):
        b.hollow_ring((0, 0, sz * 1.48), 5.35, 4.25, -0.18, 0.18, 28, "sc_dark_frame", chamfer=0.05)
        b.hollow_ring((0, 0, sz * 1.25), 5.85, 5.35, -0.20, 0.20, 28, "sc_trim_sheet", trim_band=5)
        b.bolt_ring((0, 0, sz * 1.56), (0, 0, sz), 5.6, 16, bolt_r=0.14, bolt_h=0.22)

    # 8 heavy radial clamping lugs + alignment guides + indicator lights
    for i in range(8):
        ang_d = 45.0 * i
        ang = math.radians(ang_d)
        ca, sa = math.cos(ang), math.sin(ang)
        b.box((ca * 6.25, sa * 6.25, 0.0), (0.95, 1.25, 2.55), "sc_dark_frame", rot_deg=(0, 0, ang_d), bevel=0.10)
        b.box((ca * 6.55, sa * 6.55, 0.0), (0.45, 0.65, 1.40), "sc_hull_accent", rot_deg=(0, 0, ang_d), bevel=0.05)
        if i % 2 == 0:
            b.box((ca * 6.72, sa * 6.72, 0.85), (0.22, 0.35, 0.28), "sc_glow_primary", rot_deg=(0, 0, ang_d))
            b.box((ca * 6.72, sa * 6.72, -0.85), (0.22, 0.35, 0.28), "sc_glow_secondary", rot_deg=(0, 0, ang_d))

    # Recessed interior pressurized bulkhead rim & viewing porthole detail
    b.hollow_ring((0, 0, 0.0), 4.25, 3.85, -0.45, 0.45, 24, "sc_trim_sheet", trim_band=0)
    b.add_col_box((0, 0, 0), (13.0, 13.0, 3.2))
    b.add_socket("collar_bot", (0, 0, -1.6), (0, 0, -1), "collar")
    b.add_socket("collar_top", (0, 0,  1.6), (0, 0,  1), "collar")


@station_component("Hull & Core", "Command Bridge Pod", "16x14x10m armored traffic-control cupola with canted multi-pane windows & sensor optics")
def sc_command_bridge_pod(b: ComponentBuilder) -> None:
    # Lower armored mounting plinth (Z = 0..2.8m)
    b.chamfer_box((0, 0, 1.4), (15.6, 13.6, 2.8), 2.4, "sc_hull_secondary")
    b.chamfer_box((0, 0, 0.45), (16.2, 14.2, 0.9), 2.6, "sc_dark_frame")
    # Recessed side cooling louvers
    for sx in (-1.0, 1.0):
        b.box((sx * 7.85, 0.0, 1.6), (0.45, 7.6, 1.4), "sc_trim_sheet", trim_band=1)
        b.box((sx * 7.65, 0.0, 3.1), (0.95, 8.8, 0.55), "sc_hull_accent", bevel=0.08)

    # Canted octagonal flight-control observation deck (Z = 2.8..6.8m)
    oct_bot = [(6.6 * math.cos(math.radians(22.5 + 45 * i)), 5.8 * math.sin(math.radians(22.5 + 45 * i)), 2.8) for i in range(8)]
    oct_top = [(7.4 * math.cos(math.radians(22.5 + 45 * i)), 6.6 * math.sin(math.radians(22.5 + 45 * i)), 6.6) for i in range(8)]
    b.prism_loft([oct_bot, oct_top], "sc_viewport_glass", cap_start=False, cap_end=False, smooth=False, arc_uv=True, uv_u_scale=0.18, uv_v_scale=0.22)

    # Heavy external canted corner mullions around the viewport cupola
    for i in range(8):
        ang = math.radians(22.5 + 45.0 * i)
        ca, sa = math.cos(ang), math.sin(ang)
        p0 = (6.8 * ca, 6.0 * sa, 2.6)
        p1 = (7.6 * ca, 6.8 * sa, 6.8)
        b.cylinder(p0, p1, 0.42, 0.42, 8, "sc_dark_frame", smooth=False)

    # Overhanging armored roof cowl + recessed navigation ring (Z = 6.6..9.0m)
    b.chamfer_box((0, 0, 7.4), (15.8, 13.8, 1.7), 2.8, "sc_hull_primary")
    b.chamfer_box((0, 0, 8.55), (12.4, 10.6, 0.9), 2.2, "sc_hull_secondary")
    b.box((0, 6.95, 7.45), (9.2, 0.38, 0.42), "sc_glow_primary")

    # Dorsal optics turret, dual comms whips & corner aviation strobes
    b.cylinder((0, 1.2, 9.0), (0, 1.2, 10.2), 1.9, 1.5, 16, "sc_dark_frame")
    b.cylinder((0, 2.2, 9.6), (0, 3.1, 9.6), 0.55, 0.42, 12, "sc_glow_primary")
    b.parabolic_dish((-3.4, -1.6, 9.4), (-0.4, 0.85, 0.35), 1.65, 0.52, "sc_hull_primary", segs=16)
    for sx in (-4.4, 4.4):
        b.cylinder((sx, -2.8, 8.8), (sx, -2.8, 13.4), 0.14, 0.04, 8, "sc_truss_steel")
        b.sphere((sx, -2.8, 13.55), 0.22, 10, 6, "sc_glow_beacon")

    b.add_col_box((0, 0, 4.8), (16.0, 14.0, 9.6))
    b.add_socket("base_mount", (0, 0, 0), (0, 0, -1), "deck_mount")


@station_component("Hull & Core", "Hull Machinery Greeble Pack", "8x4x6m recessed hull equipment bay: heat-exchanger coils, cryo canisters & armor grates")
def sc_external_greeble_pack(b: ComponentBuilder) -> None:
    # Heavy recessed armored backing frame (X in [-4,4], Y in [-2,2], Z in [-3,3])
    b.box((0, -1.45, 0), (8.0, 1.1, 6.0), "sc_hull_secondary", bevel=0.14)
    # Perimeter protective armor rim creating deep recessed machinery well
    b.box((0, 0.2,  2.65), (8.2, 3.6, 0.72), "sc_hull_primary", bevel=0.10)
    b.box((0, 0.2, -2.65), (8.2, 3.6, 0.72), "sc_hull_primary", bevel=0.10)
    b.box((-3.65, 0.2, 0), (0.72, 3.6, 4.8), "sc_hull_primary", bevel=0.10)
    b.box(( 3.65, 0.2, 0), (0.72, 3.6, 4.8), "sc_hull_primary", bevel=0.10)
    # Recessed accent stripe & stencil plate
    b.box((0, 1.85, 2.65), (6.4, 0.25, 0.32), "sc_hull_accent", bevel=0.04)
    b.box((-2.2, 1.92, -2.65), (2.4, 0.14, 0.42), "sc_trim_sheet", trim_band=8, trim_u=(0.0, 0.45))

    # Left bay: 3 pressurized horizontal gas canisters strapped with dark bolted collars
    for iz, cz in enumerate((-1.4, 0.0, 1.4)):
        b.cylinder((-3.0, 0.15, cz), (-0.4, 0.15, cz), 0.56, 0.56, 16, "sc_cryo_alloy", smooth=True)
        b.sphere((-3.0, 0.15, cz), 0.56, 14, 8, "sc_cryo_alloy")
        b.sphere((-0.4, 0.15, cz), 0.56, 14, 8, "sc_cryo_alloy")
        for cx in (-2.4, -1.0):
            b.cylinder((cx - 0.12, 0.15, cz), (cx + 0.12, 0.15, cz), 0.64, 0.64, 16, "sc_dark_frame", smooth=False)

    # Center vertical divider + diagnostic status LED strip
    b.box((0.25, 0.1, 0), (0.48, 2.6, 4.6), "sc_dark_frame", bevel=0.06)
    b.box((0.25, 1.42, 0.8), (0.24, 0.18, 1.2), "sc_glow_primary")
    b.box((0.25, 1.42, -0.7), (0.24, 0.18, 0.5), "sc_glow_secondary")

    # Right bay: Heat-exchanger coils, valve manifold & perforated protective armor grate
    for iz in range(5):
        cz = -1.6 + iz * 0.8
        b.pipe_run([(0.7, -0.5, cz), (0.7, 0.75, cz), (3.1, 0.75, cz), (3.1, -0.5, cz)], 0.16, "sc_truss_steel", collars=False)
    b.box((1.9, 1.38, 0.0), (2.5, 0.16, 4.1), "sc_trim_sheet", trim_band=6)
    # Protective diagonal safety bars across front of machinery well
    for bx in (-2.2, -1.1, 1.2, 2.5):
        b.cylinder((bx, 1.65, -2.35), (bx, 1.65, 2.35), 0.09, 0.09, 8, "sc_dark_frame")

    b.add_col_box((0, 0, 0), (8.2, 4.0, 6.0))
    b.add_socket("back_mount", (0, -2.0, 0), (0, -1, 0), "hull_greeble")


# ===========================================================================
# CATEGORY B: HABITATION RING COMPONENTS (5 PARTS)
# ===========================================================================

@station_component("Habitation Ring", "Hab Ring Bay (15 deg)", "15-deg curved multi-deck habitation & viewport bay (R=120m) — 24 snap into a full ring")
def sc_ring_hab_bay_15deg(b: ComponentBuilder) -> None:
    R_REF = 120.0
    ARC = 15.0
    # Cross-section: radial width 20m (R = 110..130m), height 14m (Z = -7..+7m)
    hull_prof = [
        (111.4, -7.0), (128.6, -7.0), (130.0, -5.0), (130.0, -3.4),
        (128.4, -3.0), (128.4,  3.0), (130.0,  3.4), (130.0,  5.0),
        (128.6,  7.0), (111.4,  7.0), (110.0,  5.0), (110.0,  3.4),
        (111.6,  3.0), (111.6, -3.0), (110.0, -3.4), (110.0, -5.0),
    ]
    b.arc_loft(R_REF, ARC, hull_prof, 8, "sc_hull_primary", smooth=False)

    # Dorsal & ventral chamfered armor spine ridges + faction identity accent strips
    b.arc_loft(R_REF, ARC, [(115.0, 7.0), (125.0, 7.0), (123.6, 8.2), (116.4, 8.2)], 8, "sc_hull_secondary", smooth=False)
    b.arc_loft(R_REF, ARC, [(117.6, 8.15), (122.4, 8.15), (122.0, 8.55), (118.0, 8.55)], 8, "sc_hull_accent", smooth=False)
    b.arc_loft(R_REF, ARC, [(116.0, -8.1), (124.0, -8.1), (125.2, -7.0), (114.8, -7.0)], 8, "sc_hull_secondary", smooth=False)

    # Multi-tier illuminated curtain-glass viewport bands on BOTH outer & inner recessed flanks!
    b.arc_loft(R_REF, ARC, [(128.45, -2.85), (129.1, -2.85), (129.1, 2.85), (128.45, 2.85)], 8, "sc_viewport_glass", smooth=True, arc_uv=True, uv_u_scale=0.16, uv_v_scale=0.22)
    b.arc_loft(R_REF, ARC, [(110.9, -2.85), (111.55, -2.85), (111.55, 2.85), (110.9, 2.85)], 8, "sc_viewport_glass", smooth=True, arc_uv=True, uv_u_scale=0.16, uv_v_scale=0.22)

    # Horizontal deck divider mullions & perimeter glowing beacon strips
    for z_m in (-0.15, 3.35, -3.35):
        b.arc_loft(R_REF, ARC, [(128.4, z_m - 0.28), (129.6, z_m - 0.28), (129.6, z_m + 0.28), (128.4, z_m + 0.28)], 8, "sc_dark_frame", smooth=False)
        b.arc_loft(R_REF, ARC, [(110.4, z_m - 0.28), (111.6, z_m - 0.28), (111.6, z_m + 0.28), (110.4, z_m + 0.28)], 8, "sc_dark_frame", smooth=False)

    b.arc_loft(R_REF, ARC, [(129.85, 4.1), (130.25, 4.1), (130.25, 4.55), (129.85, 4.55)], 8, "sc_glow_primary", smooth=False)
    b.arc_loft(R_REF, ARC, [(129.85, -4.55), (130.25, -4.55), (130.25, -4.1), (129.85, -4.1)], 8, "sc_glow_secondary", smooth=False)

    # 3 intermediate vertical window mullions + dorsal utility conduits & service hatches
    for frac in (-0.33, 0.0, 0.33):
        a = math.radians(frac * ARC)
        sa, ca = math.sin(a), math.cos(a)
        for rad in (129.3, 110.7):
            b.box((rad * sa, rad * ca - R_REF, 0.0), (0.85, 1.35, 6.8), "sc_dark_frame", rot_deg=(0, 0, -frac * ARC), bevel=0.08)
        # Ventral stabilization fin / machinery pod
        b.box((120.0 * sa, 120.0 * ca - R_REF, -8.5), (2.2, 6.2, 1.6), "sc_dark_frame", rot_deg=(0, 0, -frac * ARC), bevel=0.14)

    b.add_col_box((0.0, 0.0, 0.0), (31.4, 20.0, 15.0))
    b.add_socket("ring_left",  (-R_REF * math.sin(math.radians(7.5)), R_REF * math.cos(math.radians(7.5)) - R_REF, 0.0), (-1, 0, 0), "ring_seam")
    b.add_socket("ring_right", ( R_REF * math.sin(math.radians(7.5)), R_REF * math.cos(math.radians(7.5)) - R_REF, 0.0), ( 1, 0, 0), "ring_seam")
    b.add_socket("outer_face", (0.0, 10.0, 0.0), (0, 1, 0), "ring_blister")
    b.add_socket("inner_face", (0.0, -10.0, 0.0), (0, -1, 0), "ring_spoke")


@station_component("Habitation Ring", "Ring Armor Compression Rib", "4.5x23x16.5m heavy external compression arch & coolant conduit rib straddling ring seams")
def sc_ring_armor_rib(b: ComponentBuilder) -> None:
    # Straddles X in [-2.25, +2.25], radial Y in [-11.5, +11.5], Z in [-8.25, +8.25]
    # Massive chamfered C-clamp upper & lower transverse girders
    for sz in (-1.0, 1.0):
        b.box((0.0, 0.0, sz * 7.8), (4.2, 21.8, 2.1), "sc_hull_secondary", bevel=0.22)
        b.box((0.0, 0.0, sz * 8.95), (2.6, 14.4, 0.85), "sc_dark_frame", bevel=0.12)
        # Hazard stencil fascia on outer top/bottom brow
        b.box((0.0, 10.95, sz * 7.7), (3.2, 0.18, 0.85), "sc_trim_sheet", trim_band=0, trim_u=(0.0, 0.48))

    # Outer & inner vertical armored compression piers
    for sy in (-1.0, 1.0):
        b.box((0.0, sy * 10.8, 0.0), (4.4, 2.2, 16.2), "sc_hull_secondary", bevel=0.22)
        b.box((0.0, sy * 11.7, 0.0), (2.4, 0.95, 11.4), "sc_dark_frame", bevel=0.12)
        b.box((0.0, sy * 12.1, 0.0), (1.1, 0.35, 6.2), "sc_hull_accent", bevel=0.05)
        # Vertical glowing marker strip + radiator louver vent
        b.box((0.0, sy * 12.22, 4.4), (0.65, 0.20, 1.6), "sc_glow_primary")
        b.box((0.0, sy * 12.22, -4.4), (0.65, 0.20, 1.6), "sc_trim_sheet", trim_band=1)

    # Twin pressurized coolant trunk pipes arching over dorsal side
    for sx in (-1.35, 1.35):
        b.pipe_run([
            (sx, -11.4, -7.2), (sx, -11.4, 8.6), (sx, -6.2, 9.6),
            (sx,  6.2,  9.6), (sx,  11.4, 8.6), (sx, 11.4, -7.2),
        ], 0.34, "sc_truss_steel", "sc_dark_frame")

    # Dorsal navigation strobe mast
    b.cylinder((0.0, 7.6, 8.8), (0.0, 7.6, 11.6), 0.18, 0.07, 8, "sc_truss_steel")
    b.sphere((0.0, 7.6, 11.8), 0.28, 10, 6, "sc_glow_beacon")

    b.add_col_box((0, 0, 0), (4.5, 23.0, 17.5))
    b.add_socket("rib_center", (0, 0, 0), (0, 1, 0), "ring_rib")


@station_component("Habitation Ring", "Radial Spoke Truss (24m)", "8x24x7.5m pressurized radial transit & structural spoke connecting core hubs to rings")
def sc_ring_spoke_truss(b: ComponentBuilder) -> None:
    # Runs along Y from -12.0 to +12.0m
    b.truss_beam((0, -12.0, 0), (0, 12.0, 0), width=7.2, height=6.6, bays=6, mat="sc_truss_steel", gusset_mat="sc_hull_secondary", chord_r=0.34, brace_r=0.17)

    # Central enclosed octagonal pressurized mag-lev transit tunnel
    oct_p = [
        (-2.2, -1.5), (2.2, -1.5), (2.8, -0.7), (2.8, 0.7),
        (2.2,  1.5), (-2.2, 1.5), (-2.8, 0.7), (-2.8, -0.7),
    ]
    r0 = [(x, -12.0, z) for x, z in oct_p]
    r1 = [(x,  12.0, z) for x, z in oct_p]
    b.prism_loft([r0, r1], "sc_hull_primary", cap_start=True, cap_end=True, smooth=False)

    # Illuminated side transit observation strips along both flanks
    for sx in (-1.0, 1.0):
        b.box((sx * 2.82, 0.0, 0.0), (0.16, 20.6, 0.95), "sc_viewport_glass")
        b.box((sx * 2.86, 0.0, 1.05), (0.14, 21.0, 0.24), "sc_glow_primary")

    # End coupling collar frames & intermediate rib bulkheads
    for cy in (-11.6, -4.0, 4.0, 11.6):
        b.box((0, cy, 0), (7.8, 0.85, 7.2), "sc_hull_secondary", bevel=0.12)
        if abs(cy) > 10.0:
            b.bolt_ring((0, cy + (0.45 if cy > 0 else -0.45), 0), (0, 1 if cy > 0 else -1, 0), 3.2, 12, bolt_r=0.14, bolt_h=0.22)

    # Dorsal & ventral propellant/utility conduits
    for sx in (-1.6, 1.6):
        b.pipe_run([(sx, -11.6, 2.4), (sx, 11.6, 2.4)], 0.26, "sc_cryo_alloy", "sc_dark_frame")
        b.pipe_run([(sx, -11.6, -2.4), (sx, 11.6, -2.4)], 0.24, "sc_truss_steel", "sc_dark_frame")

    b.add_col_box((0, 0, 0), (8.0, 24.0, 7.5))
    b.add_socket("spoke_in",  (0, -12.0, 0), (0, -1, 0), "spoke_end")
    b.add_socket("spoke_out", (0,  12.0, 0), (0,  1, 0), "spoke_end")


@station_component("Habitation Ring", "Ring Shuttle Dock Blister", "14x12x11m outboard airlock & shuttle docking blister snapping onto any ring bay")
def sc_ring_dock_blister(b: ComponentBuilder) -> None:
    # Back mounts at Y = -6.0m, projects outward to Y = +6.0m
    b.chamfer_box((0, -1.2, 0), (13.6, 9.6, 10.2), 1.8, "sc_hull_primary")
    b.chamfer_box((0, -4.8, 0), (14.2, 2.4, 11.0), 1.6, "sc_hull_secondary")
    # Armor shoulder shrouds & accent striping
    for sx in (-1.0, 1.0):
        b.box((sx * 6.8, -0.8, 0.0), (1.1, 7.6, 8.8), "sc_hull_secondary", bevel=0.16)
        b.box((sx * 7.25, -0.8, 2.4), (0.35, 6.2, 1.1), "sc_hull_accent", bevel=0.06)
        b.box((sx * 7.25, -0.8, -2.0), (0.35, 5.2, 1.6), "sc_trim_sheet", trim_band=1)

    # Outboard recessed shuttle docking vestibule & hard-capture airlock collar (Y = +3.6..+6.0m)
    b.cylinder((0, 3.2, 0), (0, 5.4, 0), 3.6, 3.2, 20, "sc_dark_frame", smooth=False)
    b.cylinder((0, 5.1, 0), (0, 5.8, 0), 2.9, 2.9, 20, "sc_trim_sheet", trim_band=5)
    b.cylinder((0, 5.6, 0), (0, 6.0, 0), 2.35, 2.35, 20, "sc_hull_secondary", smooth=False)
    b.bolt_ring((0, 5.65, 0), (0, 1, 0), 3.1, 12, bolt_r=0.14, bolt_h=0.22)
    # Illuminated circular docking target halo around +Y airlock mouth (in XZ plane!)
    halo_prof = [(2.28, 5.82), (2.56, 5.82), (2.56, 6.02), (2.28, 6.02)]
    halo_rings = [
        [(r * math.cos(2 * math.pi * i / 24), y_v, r * math.sin(2 * math.pi * i / 24)) for r, y_v in halo_prof]
        for i in range(25)
    ]
    b.prism_loft(halo_rings, "sc_glow_primary", cap_start=False, cap_end=False, smooth=True)
    for sx, sz in ((-3.5, 3.2), (3.5, 3.2), (-3.5, -3.2), (3.5, -3.2)):
        b.box((sx, 4.4, sz), (1.3, 2.4, 0.9), "sc_dark_frame", bevel=0.10)
        b.box((sx, 5.62, sz), (0.95, 0.24, 0.55), "sc_glow_primary")

    # Upper observation alcove overlooking docking approach
    b.chamfer_box((0, 1.0, 5.8), (8.2, 5.4, 2.2), 0.9, "sc_hull_secondary")
    b.box((0, 3.72, 5.8), (6.0, 0.24, 1.15), "sc_viewport_glass")
    b.box((0, 3.78, 6.7), (6.4, 0.30, 0.22), "sc_glow_secondary")

    b.add_col_box((0, 0, 0), (14.2, 12.0, 11.4))
    b.add_socket("back_mount", (0, -6.0, 0), (0, -1, 0), "ring_blister")
    b.add_socket("shuttle_dock", (0, 6.0, 0), (0, 1, 0), "dock_port")


@station_component("Habitation Ring", "Counter-Ring Truss Arc (30 deg)", "30-deg slender industrial counter-ring truss arc (R=48m) with glowing perimeter trim")
def sc_counter_ring_arc(b: ComponentBuilder) -> None:
    R_REF = 48.0
    ARC = 30.0
    # Outer chamfered armor cowling & inner open structural truss chords (12 form a 96m counter-ring!)
    cowl_prof = [
        (46.2, -2.1), (50.2, -2.1), (51.0, -1.2), (51.0, 1.2),
        (50.2,  2.1), (46.2,  2.1), (45.6,  1.2), (45.6, -1.2),
    ]
    b.arc_loft(R_REF, ARC, cowl_prof, 8, "sc_hull_secondary", smooth=False)
    # Recessed glowing outer perimeter belt + inner accent line
    b.arc_loft(R_REF, ARC, [(50.9, -0.42), (51.35, -0.42), (51.35, 0.42), (50.9, 0.42)], 8, "sc_glow_primary", smooth=False)
    b.arc_loft(R_REF, ARC, [(45.35, -0.28), (45.65, -0.28), (45.65, 0.28), (45.35, 0.28)], 8, "sc_glow_secondary", smooth=False)

    # Dorsal & ventral structural clamp ribs & capacitor modules along arc
    for frac in (-0.42, -0.14, 0.14, 0.42):
        a = math.radians(frac * ARC)
        sa, ca = math.sin(a), math.cos(a)
        b.box((48.3 * sa, 48.3 * ca - R_REF, 0.0), (1.35, 6.0, 4.9), "sc_dark_frame", rot_deg=(0, 0, -frac * ARC), bevel=0.10)
        b.box((48.3 * sa, 48.3 * ca - R_REF, 2.6), (2.4, 3.2, 0.9), "sc_hull_primary", rot_deg=(0, 0, -frac * ARC), bevel=0.08)

    # Inner tie-in radial socket lug at midpoint
    b.box((0.0, -3.2, 0.0), (3.4, 2.2, 3.4), "sc_dark_frame", bevel=0.12)
    b.add_col_box((0, 0, 0), (25.0, 6.2, 5.2))
    b.add_socket("arc_left",  (-R_REF * math.sin(math.radians(15.0)), R_REF * math.cos(math.radians(15.0)) - R_REF, 0.0), (-1, 0, 0), "counter_seam")
    b.add_socket("arc_right", ( R_REF * math.sin(math.radians(15.0)), R_REF * math.cos(math.radians(15.0)) - R_REF, 0.0), ( 1, 0, 0), "counter_seam")
    b.add_socket("inner_tie", (0.0, -4.2, 0.0), (0, -1, 0), "spoke_end")


# ===========================================================================
# CATEGORY C: DOCKING, HANGAR & CARGO COMPONENTS (6 PARTS)
# ===========================================================================

@station_component("Docking & Cargo", "Docking Arm Truss Span (20m)", "10x20x8m modular space-frame docking boom with catwalk rails & fuel manifolds")
def sc_arm_truss_span(b: ComponentBuilder) -> None:
    # Runs along Y from -10 to +10m
    b.truss_beam((0, -10.0, 0), (0, 10.0, 0), width=8.6, height=6.8, bays=5, mat="sc_truss_steel", gusset_mat="sc_hull_secondary", chord_r=0.36, brace_r=0.18)

    # Top walkable steel catwalk deck (trim band 6: grating) + safety handrails
    b.box((0, 0, 3.65), (5.2, 19.6, 0.35), "sc_trim_sheet", trim_band=6)
    for sx in (-2.55, 2.55):
        b.cylinder((sx, -9.8, 4.75), (sx, 9.8, 4.75), 0.07, 0.07, 8, "sc_hull_accent")
        b.cylinder((sx, -9.8, 4.25), (sx, 9.8, 4.25), 0.05, 0.05, 8, "sc_truss_steel")
        for py in range(-9, 10, 3):
            b.cylinder((sx, float(py), 3.75), (sx, float(py), 4.82), 0.07, 0.07, 8, "sc_dark_frame")

    # Heavy end bulkhead frames & mid-span inspection arch
    for cy in (-9.6, 0.0, 9.6):
        b.box((0, cy, 0), (9.6, 0.95, 7.8), "sc_hull_secondary", bevel=0.14)
        b.box((0, cy, 0), (6.4, 1.15, 5.0), "sc_dark_frame", bevel=0.10)

    # Twin insulated fuel/propellant transfer pipes along lower flanks + glowing guidance strips
    for sx in (-1.0, 1.0):
        b.pipe_run([(sx * 3.4, -9.6, -2.0), (sx * 3.4, 9.6, -2.0)], 0.42, "sc_cryo_alloy", "sc_dark_frame")
        b.pipe_run([(sx * 3.4, -9.6,  0.4), (sx * 3.4, 9.6,  0.4)], 0.28, "sc_hull_accent", "sc_dark_frame")
        b.box((sx * 4.75, 0.0, 1.8), (0.24, 17.6, 0.32), "sc_glow_primary")

    b.add_col_box((0, 0, 0), (9.8, 20.0, 8.2))
    b.add_socket("arm_back",  (0, -10.0, 0), (0, -1, 0), "arm_span")
    b.add_socket("arm_front", (0,  10.0, 0), (0,  1, 0), "arm_span")


@station_component("Docking & Cargo", "Modular Hangar Frame Bay", "28x20x14m armored hangar slice — stack 1-3 deep for Small, Medium, or Large hangars!")
def sc_hangar_frame_bay(b: ComponentBuilder) -> None:
    # Open along Y (-10..+10m), width X = 28m (-14..+14m), Z in [0..14m]
    # Heavy structural floor slab (Z = 0..1.6m)
    b.box_bounds(-14.0, -10.0, 0.0, 14.0, 10.0, 1.6, "sc_hull_secondary", bevel=0.18, collide=True)
    # Interior recessed dark deck inlay
    b.box_bounds(-11.2, -10.0, 1.55, 11.2, 10.0, 1.72, "sc_dark_frame")

    # 100% Sci-Fi Starship Hangar Floor Markings (NO 'H'! Approach chevrons, corner brackets, clamp pits!)
    for cy in (-6.0, 0.0, 6.0):
        # Directional starship approach chevron (>>>) pointing along +Y
        for sx in (-1.0, 1.0):
            b.box((sx * 1.8, cy, 1.74), (3.8, 0.55, 0.05), "sc_glow_secondary", rot_deg=(0, 0, sx * -28.0))
    # Side flush guidance light rails + recessed deck clamp pits
    for sx in (-1.0, 1.0):
        b.box((sx * 8.6, 0.0, 1.74), (0.36, 18.8, 0.06), "sc_glow_primary")
        b.box((sx * 9.5, 0.0, 1.74), (0.75, 18.8, 0.05), "sc_trim_sheet", trim_band=0, trim_u=(0.0, 0.48))
        for py in (-5.5, 5.5):
            b.box((sx * 5.8, py, 1.75), (2.0, 2.0, 0.12), "sc_truss_steel", bevel=0.05)

    # Thick armored side walls (X = +/- 11.6..14.0m) with deep external structural ribs & interior catwalks
    for sx in (-1.0, 1.0):
        x0, x1 = (11.6, 14.0) if sx > 0 else (-14.0, -11.6)
        b.box_bounds(x0, -10.0, 1.4, x1, 10.0, 12.6, "sc_hull_primary", bevel=0.18, collide=True)
        # Exterior armored rib buttresses + cooling louver vents + accent stripe
        for ry in (-8.6, -2.8, 2.8, 8.6):
            b.box((sx * 14.15, ry, 7.0), (1.15, 1.65, 12.2), "sc_hull_secondary", bevel=0.14)
        b.box((sx * 14.1, 0.0, 10.2), (0.45, 18.4, 1.35), "sc_hull_accent", bevel=0.06)
        b.box((sx * 14.1, 0.0, 4.4), (0.42, 16.0, 2.2), "sc_trim_sheet", trim_band=1)

        # Interior elevated service catwalk gallery (Z = 6.2m) with railing & wall floodlights
        cx_in = sx * 10.4
        b.box((cx_in, 0.0, 6.2), (2.2, 19.6, 0.36), "sc_trim_sheet", trim_band=6)
        b.cylinder((sx * 9.35, -9.8, 7.25), (sx * 9.35, 9.8, 7.25), 0.06, 0.06, 8, "sc_hull_accent")
        for py in (-8.5, -4.2, 0.0, 4.2, 8.5):
            b.box((sx * 11.45, py, 7.0), (0.55, 0.95, 10.6), "sc_dark_frame", bevel=0.08)
            b.cylinder((sx * 9.35, py, 6.3), (sx * 9.35, py, 7.3), 0.06, 0.06, 8, "sc_dark_frame")
        b.box((sx * 11.2, 0.0, 9.8), (0.35, 16.8, 0.45), "sc_glow_secondary")

    # Heavy ribbed hangar roof slab (Z = 12.4..14.4m) + interior overhead gantry girders + exterior roof ribs
    b.box_bounds(-14.0, -10.0, 12.4, 14.0, 10.0, 14.2, "sc_hull_primary", bevel=0.22, collide=True)
    for ry in (-8.6, -2.8, 2.8, 8.6):
        b.box((0.0, ry, 14.55), (28.4, 1.85, 1.15), "sc_hull_secondary", bevel=0.16)
        b.box((0.0, ry, 15.16), (22.0, 0.85, 0.24), "sc_hull_accent", bevel=0.04)
        # Interior ceiling truss girder & overhead hangar work lights
        b.box((0.0, ry, 11.95), (22.6, 0.85, 0.95), "sc_dark_frame", bevel=0.08)
    for lx in (-6.4, 0.0, 6.4):
        b.box((lx, 0.0, 12.15), (1.2, 17.6, 0.25), "sc_glow_secondary")
    # Exterior dorsal HVAC / exhaust stacks
    for sx in (-7.2, 7.2):
        b.box((sx, 0.0, 14.75), (4.8, 12.4, 0.95), "sc_dark_frame", bevel=0.12)
        b.box((sx, 0.0, 15.26), (3.8, 10.8, 0.14), "sc_trim_sheet", trim_band=1)

    b.add_socket("bay_back",  (0, -10.0, 0), (0, -1, 0), "hangar_bay")
    b.add_socket("bay_front", (0,  10.0, 0), (0,  1, 0), "hangar_bay")
    b.add_socket("roof_mount", (0, 0, 15.0), (0,  0, 1), "deck_mount")


@station_component("Docking & Cargo", "Hangar Blast Portal Door", "28x4.5x14m bevelled blast-door portal with approach guidance lights & force-field emitters")
def sc_hangar_portal_door(b: ComponentBuilder) -> None:
    # Massive chamfered portal frame (X in [-14.4, +14.4], Y in [-2.2, +2.2], Z in [0, 14.6m])
    # Clear starship fly-in opening: X in [-10.8, +10.8], Z in [1.6, 11.4m]
    b.box_bounds(-14.4, -2.2, 0.0, 14.4, 2.2, 1.7, "sc_hull_secondary", bevel=0.20, collide=True)
    b.box_bounds(-14.4, -2.2, 11.4, 14.4, 2.2, 14.6, "sc_hull_primary", bevel=0.22, collide=True)
    for sx in (-1.0, 1.0):
        x0, x1 = (10.8, 14.4) if sx > 0 else (-14.4, -10.8)
        b.box_bounds(x0, -2.2, 1.6, x1, 2.2, 11.5, "sc_hull_primary", bevel=0.20, collide=True)
        # Bevelled inner corner gussets (octagonal hangar mouth silhouette!)
        gx = sx * 10.6
        b.box((gx - sx * 0.85, 0.0, 10.6), (2.4, 3.8, 2.4), "sc_hull_secondary", rot_deg=(0, sx * 45.0, 0), bevel=0.14)
        # Partially retracted hydraulic blast shutter leaves in side pockets
        b.box((sx * 10.5, 0.0, 6.5), (0.95, 1.4, 8.6), "sc_dark_frame", bevel=0.08)
        # Hazard apron vertical stripe + glowing approach beacon ladder!
        b.box((sx * 12.6, 2.24, 6.5), (1.25, 0.16, 8.8), "sc_trim_sheet", trim_band=0, trim_u=(0.0, 0.48))
        for iz in range(5):
            bz = 2.6 + iz * 2.0
            b.box((sx * 11.35, 2.26, bz), (0.55, 0.24, 1.15), "sc_glow_primary")
        # Atmospheric force-field emitter bars along inner jambs
        b.cylinder((sx * 10.65, 1.1, 1.8), (sx * 10.65, 1.1, 11.2), 0.24, 0.24, 10, "sc_glow_primary")
        b.cylinder((sx * 10.65, -1.1, 1.8), (sx * 10.65, -1.1, 11.2), 0.24, 0.24, 10, "sc_glow_secondary")

    # Top armored header fascia: hazard trim, bay stencil plate, retracted upper blast shutter & beacon strobes
    b.box((0.0, 2.22, 13.0), (20.4, 0.35, 1.45), "sc_hull_accent", bevel=0.08)
    b.box((0.0, 2.38, 13.0), (8.6, 0.14, 1.15), "sc_trim_sheet", trim_band=8, trim_u=(0.55, 0.0))
    b.box((0.0, 0.0, 11.25), (21.2, 1.5, 0.85), "sc_dark_frame", bevel=0.08)
    # Threshold flush approach light strip
    b.box((0.0, 1.55, 1.72), (19.6, 0.55, 0.08), "sc_glow_secondary")
    for sx in (-13.2, 13.2):
        b.cylinder((sx, 0.0, 14.6), (sx, 0.0, 16.4), 0.18, 0.08, 8, "sc_truss_steel")
        b.sphere((sx, 0.0, 16.55), 0.28, 10, 6, "sc_glow_beacon")

    b.add_socket("portal_back", (0, -2.2, 0), (0, -1, 0), "hangar_bay")
    b.add_socket("portal_out",  (0,  2.2, 0), (0,  1, 0), "approach")


@station_component("Docking & Cargo", "Exterior Starship Landing Pad", "32x32m sci-fi starship pad with octagonal reticle, corner brackets, chevrons & clamps (NO 'H'!)")
def sc_landing_pad_ext(b: ComponentBuilder) -> None:
    # Deep bevelled octagonal landing pad deck (Z = -4.0..0.0m, touchdown top surface at exact Z = 0.0m)
    b.chamfer_box((0, 0, -1.1), (32.0, 32.0, 2.2), 5.4, "sc_hull_primary")
    b.chamfer_box((0, 0, -0.22), (30.4, 30.4, 0.44), 5.0, "sc_hull_secondary")
    # Recessed octagonal metallic touchdown inlay ring
    b.chamfer_box((0, 0, -0.02), (24.0, 24.0, 0.06), 4.0, "sc_dark_frame")
    # Heavy ventral truss sub-frame & stabilization keel
    b.chamfer_box((0, 0, -3.1), (22.0, 22.0, 1.9), 4.0, "sc_hull_primary")
    for sx in (-1.0, 1.0):
        b.truss_beam((sx * 11.5, -11.5, -2.8), (sx * 11.5, 11.5, -2.8), 2.4, 1.8, 4, "sc_truss_steel", chord_r=0.22, brace_r=0.11)
        b.truss_beam((-11.5, sx * 11.5, -2.8), (11.5, sx * 11.5, -2.8), 2.4, 1.8, 4, "sc_truss_steel", chord_r=0.22, brace_r=0.11)

    # 100% SCI-FI STARSHIP TOUCHDOWN MARKINGS (ZERO 'H' LETTER ANYWHERE!)
    # 1. Central geometric octagonal alignment reticle + crosshair ticks
    b.hollow_ring((0, 0, 0.03), 7.6, 7.0, -0.04, 0.04, 8, "sc_glow_primary", smooth=False)
    b.hollow_ring((0, 0, 0.03), 3.6, 3.2, -0.04, 0.04, 8, "sc_glow_secondary", smooth=False)
    for ang_d in (0, 90, 180, 270):
        ang = math.radians(ang_d)
        ca, sa = math.cos(ang), math.sin(ang)
        b.box((ca * 5.4, sa * 5.4, 0.03), (2.4, 0.42, 0.06), "sc_glow_primary", rot_deg=(0, 0, ang_d))

    # 2. Four bold angled corner touchdown brackets + recessed hydraulic landing-gear clamp wells
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            # L-shaped corner touchdown bracket
            b.box((sx * 10.0, sy * 11.2, 0.03), (3.6, 0.65, 0.06), "sc_hull_accent")
            b.box((sx * 11.2, sy * 10.0, 0.03), (0.65, 3.6, 0.06), "sc_hull_accent")
            # Recessed hydraulic deck clamp well
            b.box((sx * 8.2, sy * 8.2, 0.06), (2.4, 2.4, 0.22), "sc_hull_secondary", bevel=0.06)
            b.box((sx * 8.2, sy * 8.2, 0.20), (1.3, 1.3, 0.14), "sc_truss_steel", bevel=0.04)

    # 3. Directional approach chevrons (>>>) along +Y/-Y entry lane
    for cy in (-12.2, -10.2, 10.2, 12.2):
        sign = 1.0 if cy < 0 else -1.0
        for sx in (-1.0, 1.0):
            b.box((sx * 1.45, cy, 0.03), (3.2, 0.45, 0.06), "sc_glow_secondary", rot_deg=(0, 0, sx * sign * -28.0))

    # 4. Perimeter hazard apron strips, glowing flush guidance strips & 4 raised corner approach beacon pylons
    for ang_d in (0, 90, 180, 270):
        ang = math.radians(ang_d)
        ca, sa = math.cos(ang), math.sin(ang)
        b.box((ca * 14.6, sa * 14.6, 0.03), (1.1, 16.4, 0.07), "sc_trim_sheet", rot_deg=(0, 0, ang_d), trim_band=0, trim_u=(0.0, 0.48))
        b.box((ca * 15.6, sa * 15.6, 0.25), (0.55, 14.0, 0.45), "sc_glow_primary", rot_deg=(0, 0, ang_d))

    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            px, py = sx * 13.8, sy * 13.8
            b.chamfer_box((px, py, 0.9), (2.6, 2.6, 1.8), 0.45, "sc_hull_primary")
            b.cylinder((px, py, 1.8), (px, py, 3.6), 0.22, 0.10, 8, "sc_truss_steel")
            b.sphere((px, py, 3.78), 0.34, 10, 6, "sc_glow_beacon")
            b.box((px, py, 1.1), (2.8, 0.42, 0.42), "sc_glow_primary")

    # Side refueling manifold stanchion & pad numeral stencil plate on -X edge
    b.box((-15.0, 0.0, 1.25), (1.8, 6.4, 2.5), "sc_hull_primary", bevel=0.14)
    b.box((-14.0, 0.0, 1.65), (0.16, 4.6, 1.2), "sc_trim_sheet", trim_band=8, trim_u=(0.0, 0.45))
    b.pipe_run([(-14.6, -2.4, 2.5), (-14.6, 2.4, 2.5)], 0.24, "sc_cryo_alloy")

    b.add_col_box((0, 0, -2.0), (32.0, 32.0, 4.0))
    b.add_socket("pad_center", (0, 0, 0.0), (0, 0, 1), "starship_pad")
    b.add_socket("arm_mount_n", (0, -16.0, -1.5), (0, -1, 0), "arm_span")
    b.add_socket("arm_mount_s", (0,  16.0, -1.5), (0,  1, 0), "arm_span")


@station_component("Docking & Cargo", "Articulated Docking Umbilical", "5.5x18x6m capital-ship boarding bridge with bellows corridor, scissor arms & capture collar")
def sc_docking_umbilical(b: ComponentBuilder) -> None:
    # Root slewing turret at Y = -9.0m, extends to capture collar at Y = +9.0m
    b.cylinder((0, -7.8, -2.6), (0, -7.8, 2.6), 2.75, 2.75, 16, "sc_hull_secondary", smooth=False)
    b.chamfer_box((0, -7.6, 0), (5.4, 4.4, 4.8), 0.75, "sc_hull_primary")
    b.box((0, -7.6, 2.6), (4.2, 3.2, 0.75), "sc_dark_frame", bevel=0.08)

    # Ribbed telescopic accordion boarding bellows corridor (Y = -5.5..+6.8m)
    for i in range(9):
        cy = -5.0 + i * 1.45
        rad = 1.95 if (i % 2 == 0) else 1.72
        b.chamfer_box((0, cy, 0), (rad * 2.0, 1.28, rad * 1.9), 0.55, "sc_hull_primary" if i % 2 == 0 else "sc_dark_frame")
    # Small side boarding windows along corridor
    for sx in (-1.0, 1.0):
        b.box((sx * 1.98, 0.8, 0.3), (0.14, 9.6, 0.65), "sc_viewport_glass")

    # External pantograph scissor stabilizer arms & hydraulic actuator cylinders on both flanks
    for sx in (-1.0, 1.0):
        b.cylinder((sx * 2.45, -6.2, -1.8), (sx * 2.45, 0.5, 1.8), 0.22, 0.22, 8, "sc_truss_steel")
        b.cylinder((sx * 2.45, -6.2,  1.8), (sx * 2.45, 0.5, -1.8), 0.22, 0.22, 8, "sc_truss_steel")
        b.cylinder((sx * 2.45,  0.5, -1.8), (sx * 2.45, 7.0, 1.8), 0.22, 0.22, 8, "sc_truss_steel")
        b.cylinder((sx * 2.45,  0.5,  1.8), (sx * 2.45, 7.0, -1.8), 0.22, 0.22, 8, "sc_truss_steel")
        b.cylinder((sx * 2.15, -6.0, -2.2), (sx * 2.15, 2.5, -2.2), 0.26, 0.20, 10, "sc_hull_accent")

    # Terminal pressurized soft-capture docking collar & alignment petals at Y = +7.2..+9.0m
    b.cylinder((0, 7.0, 0), (0, 8.6, 0), 2.55, 2.35, 18, "sc_dark_frame", smooth=False)
    b.cylinder((0, 8.3, 0), (0, 8.9, 0), 2.15, 2.15, 18, "sc_trim_sheet", trim_band=5)
    b.bolt_ring((0, 8.65, 0), (0, 1, 0), 2.35, 10, bolt_r=0.11, bolt_h=0.18)
    for ang_d in (45, 135, 225, 315):
        ang = math.radians(ang_d)
        ca, sa = math.cos(ang), math.sin(ang)
        b.box((ca * 2.35, 8.5, sa * 2.35), (0.45, 1.15, 0.95), "sc_hull_accent", rot_deg=(0, ang_d, 0), bevel=0.05)
        b.box((ca * 2.55, 8.95, sa * 2.55), (0.28, 0.18, 0.28), "sc_glow_primary")

    b.add_col_box((0, 0, 0), (5.6, 18.0, 6.0))
    b.add_socket("root_mount", (0, -9.0, 0), (0, -1, 0), "dock_port")
    b.add_socket("ship_dock",  (0,  9.0, 0), (0,  1, 0), "dock_port")


@station_component("Docking & Cargo", "Zero-G Orbital Cargo Crane", "9x14x12m rail-mounted exterior cargo gantry crane with articulated lattice jib & floodlights")
def sc_orbital_crane(b: ComponentBuilder) -> None:
    # Wide rail-mounted bogie base (Z = 0..2.0m)
    for sx in (-3.6, 3.6):
        b.box((sx, 0.0, 0.65), (1.45, 7.8, 1.3), "sc_dark_frame", bevel=0.12)
        for sy in (-2.8, 0.0, 2.8):
            b.cylinder((sx - 0.85, sy, 0.45), (sx + 0.85, sy, 0.45), 0.42, 0.42, 12, "sc_truss_steel", smooth=False)
    b.box((0.0, 0.0, 1.55), (8.6, 6.2, 1.15), "sc_hull_secondary", bevel=0.14)
    # Slewing turret ring & armored machinery cab (Z = 2.1..5.6m)
    b.cylinder((0, 0, 2.1), (0, 0, 2.9), 2.6, 2.6, 18, "sc_dark_frame")
    b.chamfer_box((0, -0.8, 4.3), (5.2, 6.2, 2.9), 0.7, "sc_hull_accent")
    b.box((0, -3.95, 4.3), (4.6, 0.9, 2.2), "sc_dark_frame", bevel=0.12)  # Counterweight block
    b.box((2.65, -0.6, 4.3), (0.22, 3.6, 1.5), "sc_trim_sheet", trim_band=1)
    b.box((-2.65, -0.6, 4.3), (0.22, 3.6, 1.5), "sc_trim_sheet", trim_band=0, trim_u=(0.0, 0.48))
    # Operator control blister window
    b.box((1.6, 2.25, 4.4), (1.8, 1.2, 1.5), "sc_viewport_glass")

    # Articulated lattice jib boom rising from (0, 0.5, 5.2) -> knuckle (0, 4.8, 11.2) -> tip (0, 11.4, 9.8)
    b.truss_beam((0, 0.4, 5.2), (0, 4.8, 11.4), width=2.2, height=1.8, bays=4, mat="sc_truss_steel", gusset_mat="sc_hull_accent", chord_r=0.18, brace_r=0.09)
    b.cylinder((-1.3, 4.8, 11.4), (1.3, 4.8, 11.4), 0.65, 0.65, 14, "sc_dark_frame", smooth=False)
    b.truss_beam((0, 4.8, 11.4), (0, 11.4, 9.8), width=1.8, height=1.4, bays=4, mat="sc_truss_steel", gusset_mat="sc_hull_accent", chord_r=0.15, brace_r=0.08)
    # Hydraulic lift pistons
    for sx in (-1.35, 1.35):
        b.cylinder((sx, 1.8, 3.6), (sx, 3.4, 8.2), 0.24, 0.16, 10, "sc_cryo_alloy")

    # Cargo grapple hoist trolley & dual downward floodlights at jib tip
    b.box((0, 11.2, 9.0), (2.4, 2.2, 1.2), "sc_dark_frame", bevel=0.10)
    b.box((0, 11.2, 8.32), (1.8, 1.4, 0.22), "sc_glow_secondary")
    for sx in (-0.8, 0.8):
        b.cylinder((sx, 11.2, 8.4), (sx, 11.2, 5.2), 0.08, 0.08, 8, "sc_truss_steel")
    # Magnetic cargo spreader bar & claws
    b.box((0, 11.2, 4.9), (3.6, 1.8, 0.65), "sc_hull_accent", bevel=0.08)
    for sx in (-1.55, 1.55):
        b.box((sx, 11.2, 4.2), (0.35, 1.4, 0.95), "sc_dark_frame", bevel=0.04)
    # Apex beacon
    b.sphere((0, 4.8, 12.6), 0.26, 10, 6, "sc_glow_beacon")

    b.add_col_box((0, 2.5, 6.0), (9.0, 15.0, 12.4))
    b.add_socket("rail_base", (0, 0, 0), (0, 0, -1), "deck_mount")


# ===========================================================================
# CATEGORY D: POWER, THERMAL, CRYO & COMMS COMPONENTS (6 PARTS)
# ===========================================================================

@station_component("Power & Comms", "Thermal Radiator Vane (42m)", "14x2.4x42m dark carbon thermal radiator blade with glowing edge cooling manifolds")
def sc_radiator_vane_panel(b: ComponentBuilder) -> None:
    # Origin at root center (0, 0, 0), extends upward along Z to Z = 42.0m!
    # Central heavy structural spine column
    b.box((0, 0, 21.0), (2.2, 2.1, 41.6), "sc_hull_secondary", bevel=0.16)
    b.box((0, 0, 0.9), (4.6, 2.6, 1.8), "sc_dark_frame", bevel=0.14)  # Root coupling flange
    b.box((0, 0, 41.4), (4.0, 2.2, 1.2), "sc_dark_frame", bevel=0.12)  # Tip coupling flange

    # 8 slatted dark carbon-composite thermal radiator bays flanking the central spine
    for i in range(8):
        cz = 4.0 + i * 4.85
        # Cross-spar rib frame
        b.box((0, 0, cz - 2.35), (14.2, 1.85, 0.55), "sc_hull_secondary", bevel=0.08)
        for sx in (-1.0, 1.0):
            # Recessed ribbed dark carbon radiator blade
            b.box((sx * 4.1, 0.0, cz), (5.6, 0.68, 4.25), "sc_radiator_panel", bevel=0.06)
            # Horizontal micro-fin ribs across blade face
            for fz in (-1.3, 0.0, 1.3):
                b.box((sx * 4.1, 0.0, cz + fz), (5.4, 0.92, 0.18), "sc_dark_frame")
            # Thermal edge radiator glowing strip along outer wingtip manifold!
            b.box((sx * 7.05, 0.0, cz), (0.62, 1.35, 4.35), "sc_trim_radiator", trim_band=9)
            b.box((sx * 7.38, 0.0, cz), (0.24, 0.65, 3.85), "sc_glow_thermal")
            # Diagonal structural tension brace every other bay
            if i % 2 == 0:
                b.cylinder((sx * 1.1, 0.85, cz - 2.2), (sx * 6.8, 0.85, cz + 2.2), 0.11, 0.11, 6, "sc_truss_steel")
                b.cylinder((sx * 1.1, -0.85, cz - 2.2), (sx * 6.8, -0.85, cz + 2.2), 0.11, 0.11, 6, "sc_truss_steel")

    # Full-height outer edge structural rail tubes + tip strobes
    for sx in (-7.0, 7.0):
        b.cylinder((sx, 0.0, 1.4), (sx, 0.0, 41.2), 0.28, 0.28, 10, "sc_truss_steel")
        b.sphere((sx, 0.0, 42.1), 0.34, 10, 6, "sc_glow_beacon")

    b.add_col_box((0, 0, 21.0), (14.8, 2.6, 42.0))
    b.add_socket("vane_root", (0, 0, 0.0),  (0, 0, -1), "radiator_vane")
    b.add_socket("vane_tip",  (0, 0, 42.0), (0, 0,  1), "radiator_vane")


@station_component("Power & Comms", "Radiator Gimbal Root Mount", "16x12x10m articulated radiator root mount with coolant manifolds & thermal bellows")
def sc_radiator_truss_root(b: ComponentBuilder) -> None:
    # Heavy chamfered base pedestal (Z = 0..4.2m)
    b.chamfer_box((0, 0, 2.1), (15.6, 11.6, 4.2), 2.2, "sc_hull_secondary")
    b.chamfer_box((0, 0, 0.55), (16.4, 12.4, 1.1), 2.4, "sc_dark_frame")
    # Side cooling louver banks & faction stripe
    for sy in (-1.0, 1.0):
        b.box((0, sy * 5.85, 2.2), (10.4, 0.32, 2.0), "sc_trim_sheet", trim_band=1)
        b.box((0, sy * 5.95, 3.7), (11.2, 0.38, 0.55), "sc_hull_accent")

    # Twin horizontal rotary gimbal drums + heavy actuator arms (Z = 4.2..8.6m)
    b.cylinder((-6.8, 0, 6.2), (6.8, 0, 6.2), 2.25, 2.25, 20, "sc_hull_primary", smooth=True)
    for sx in (-6.2, -2.4, 2.4, 6.2):
        b.cylinder((sx - 0.55, 0, 6.2), (sx + 0.55, 0, 6.2), 2.65, 2.65, 20, "sc_dark_frame", smooth=False)
    # Top twin radiator vane sockets at X = +/- 4.2m, Z = 9.4m (plus center at X = 0)
    b.box((0, 0, 8.6), (13.4, 5.2, 1.6), "sc_hull_secondary", bevel=0.18)
    for sx in (-4.4, 0.0, 4.4):
        b.box((sx, 0, 9.65), (3.4, 3.2, 0.75), "sc_dark_frame", bevel=0.08)
        b.bolt_ring((sx, 0, 10.0), (0, 0, 1), 1.35, 8, bolt_r=0.14, bolt_h=0.22)

    # Oversized curved coolant manifold pipes with thermal bellows & warm glow indicator
    for sx in (-5.6, 5.6):
        b.pipe_run([(sx, -4.4, 1.6), (sx, -4.4, 6.2), (sx, -2.6, 8.2)], 0.52, "sc_cryo_alloy", "sc_dark_frame")
        b.pipe_run([(sx,  4.4, 1.6), (sx,  4.4, 6.2), (sx,  2.6, 8.2)], 0.52, "sc_cryo_alloy", "sc_dark_frame")
    b.box((0, 2.68, 8.6), (10.6, 0.24, 0.42), "sc_glow_thermal")
    b.box((0, -2.68, 8.6), (10.6, 0.24, 0.42), "sc_glow_thermal")

    b.add_col_box((0, 0, 5.0), (16.4, 12.4, 10.0))
    b.add_socket("root_base", (0, 0, 0.0), (0, 0, -1), "axial_core")
    b.add_socket("vane_center", (0, 0, 10.0), (0, 0, 1), "radiator_vane")
    b.add_socket("vane_left",  (-4.4, 0, 10.0), (0, 0, 1), "radiator_vane")
    b.add_socket("vane_right", ( 4.4, 0, 10.0), (0, 0, 1), "radiator_vane")


@station_component("Power & Comms", "Cryo Tank Quad Cage (12m)", "4x 32-seg ribbed spherical cryo tanks locked in a bolted octagonal truss cage (stackable!)")
def sc_cryo_tank_quad(b: ComponentBuilder) -> None:
    # Z in [-6.0, +6.0m], footprint ~18x18m
    # Central vertical pressurized transfer conduit + top/bottom octagonal truss frames
    b.cylinder((0, 0, -6.0), (0, 0, 6.0), 2.1, 2.1, 20, "sc_hull_secondary", smooth=True)
    for sz in (-1.0, 1.0):
        b.hollow_ring((0, 0, sz * 5.65), 9.2, 7.6, -0.45, 0.45, 8, "sc_truss_steel", chamfer=0.08, smooth=False)
        b.hollow_ring((0, 0, sz * 5.65), 3.4, 2.0, -0.55, 0.55, 16, "sc_dark_frame", chamfer=0.08)
        b.bolt_ring((0, 0, sz * 6.0), (0, 0, sz), 2.75, 12, bolt_r=0.14, bolt_h=0.22)

    # 4 smooth 32-seg spherical cryogenic tanks at +/- 45 deg (R_orbit = 6.2m, R_tank = 4.1m)
    for i in range(4):
        ang_d = 45.0 + 90.0 * i
        ang = math.radians(ang_d)
        ca, sa = math.cos(ang), math.sin(ang)
        cx, cy = ca * 6.1, sa * 6.1

        b.sphere((cx, cy, 0.0), 4.05, 32, 20, "sc_cryo_alloy", smooth=True)
        # Equatorial bolted pressure collar + vertical meridian rib strap
        b.hollow_ring((cx, cy, 0.0), 4.32, 3.92, -0.42, 0.42, 24, "sc_trim_sheet", chamfer=0.06, trim_band=5)
        b.hollow_ring((cx, cy, 2.2), 3.65, 3.35, -0.22, 0.22, 24, "sc_hull_accent")
        b.hollow_ring((cx, cy, -2.2), 3.65, 3.35, -0.22, 0.22, 24, "sc_dark_frame")
        # Polar fill valves & radial transfer standpipes into center conduit
        for sz in (-1.0, 1.0):
            b.cylinder((cx, cy, sz * 3.8), (cx, cy, sz * 5.4), 0.72, 0.52, 12, "sc_dark_frame")
            b.pipe_run([(0.0, 0.0, sz * 4.8), (cx, cy, sz * 4.8)], 0.34, "sc_truss_steel", collars=False)

        # Outer vertical protective truss cage pillar + cross-bracing
        ox, oy = ca * 9.0, sa * 9.0
        b.cylinder((ox, oy, -5.8), (ox, oy, 5.8), 0.34, 0.34, 8, "sc_truss_steel", smooth=False)
        b.box((ox * 1.04, oy * 1.04, 0.0), (0.42, 0.95, 2.8), "sc_glow_primary", rot_deg=(0, 0, ang_d))

    # Diagonal perimeter truss cross-braces connecting the 4 outer cage columns
    for i in range(4):
        a0 = math.radians(45.0 + 90.0 * i)
        a1 = math.radians(45.0 + 90.0 * ((i + 1) % 4))
        p0b, p0t = (math.cos(a0) * 9.0, math.sin(a0) * 9.0, -5.6), (math.cos(a0) * 9.0, math.sin(a0) * 9.0, 5.6)
        p1b, p1t = (math.cos(a1) * 9.0, math.sin(a1) * 9.0, -5.6), (math.cos(a1) * 9.0, math.sin(a1) * 9.0, 5.6)
        b.cylinder(p0b, p1t, 0.18, 0.18, 6, "sc_truss_steel", smooth=False)
        b.cylinder(p0t, p1b, 0.18, 0.18, 6, "sc_truss_steel", smooth=False)

    b.add_col_box((0, 0, 0), (18.6, 18.6, 12.0))
    b.add_socket("stack_bot", (0, 0, -6.0), (0, 0, -1), "axial_spine")
    b.add_socket("stack_top", (0, 0,  6.0), (0, 0,  1), "axial_spine")


@station_component("Power & Comms", "Fusion Reactor Condenser Drum", "16x16x14m armored cylindrical fusion/refinery drum with plasma slits & external coolant loops")
def sc_reactor_drum(b: ComponentBuilder) -> None:
    # Z in [-7.0, +7.0m]
    # Heavy 24-seg chamfered containment barrel
    prof = [
        (6.4, -7.0), (7.6, -5.8), (7.6, -4.4), (7.0, -4.0),
        (7.0,  4.0), (7.6,  4.4), (7.6,  5.8), (6.4,  7.0),
    ]
    rings = [[(r * math.cos(2 * math.pi * i / 24), r * math.sin(2 * math.pi * i / 24), z) for i in range(24)] for r, z in prof]
    b.prism_loft(rings, "sc_hull_secondary", cap_start=True, cap_end=True, smooth=True)

    # Central glowing plasma observation bands recessed behind heavy vertical containment ribs
    for rz in (-2.0, 0.0, 2.0):
        b.hollow_ring((0, 0, rz), 7.12, 6.70, -0.45, 0.45, 24, "sc_glow_thermal")
    for rz in (-3.6, -1.0, 1.0, 3.6):
        b.hollow_ring((0, 0, rz), 7.55, 6.95, -0.34, 0.34, 24, "sc_dark_frame", chamfer=0.06)

    # Top & bottom bolted axial pressure collars + hazard bands
    for sz in (-1.0, 1.0):
        b.hollow_ring((0, 0, sz * 6.7), 6.2, 4.2, -0.55, 0.55, 24, "sc_dark_frame", chamfer=0.14)
        b.bolt_ring((0, 0, sz * 7.1), (0, 0, sz), 5.2, 16, bolt_r=0.18, bolt_h=0.28)
        b.hollow_ring((0, 0, sz * 5.2), 7.78, 7.45, -0.42, 0.42, 24, "sc_hull_accent")

    # 6 heavy external armor containment ribs + 4 massive external coolant bypass loops
    for i in range(6):
        ang_d = 60.0 * i
        ang = math.radians(ang_d)
        ca, sa = math.cos(ang), math.sin(ang)
        b.box((ca * 7.65, sa * 7.65, 0.0), (1.35, 1.45, 11.4), "sc_hull_primary", rot_deg=(0, 0, ang_d), bevel=0.14)
        b.box((ca * 8.25, sa * 8.25, 0.0), (0.42, 0.72, 7.8), "sc_dark_frame", rot_deg=(0, 0, ang_d), bevel=0.05)

    for i in range(4):
        ang = math.radians(30.0 + 90.0 * i)
        ca, sa = math.cos(ang), math.sin(ang)
        b.pipe_run([
            (ca * 7.1, sa * 7.1, -5.2), (ca * 8.7, sa * 8.7, -4.6),
            (ca * 8.7, sa * 8.7,  4.6), (ca * 7.1, sa * 7.1,  5.2),
        ], 0.52, "sc_cryo_alloy", "sc_dark_frame")

    b.add_col_box((0, 0, 0), (17.6, 17.6, 14.0))
    b.add_socket("axial_bot", (0, 0, -7.0), (0, 0, -1), "axial_core")
    b.add_socket("axial_top", (0, 0,  7.0), (0, 0,  1), "axial_core")


@station_component("Power & Comms", "Deep-Space Comms Spire (38m)", "10x10x38m tapered lattice telemetry needle with parabolic dishes, phased arrays & strobes")
def sc_comms_spire_mast(b: ComponentBuilder) -> None:
    # Base pedestal Z = 0..4.5m
    b.chamfer_box((0, 0, 2.2), (9.6, 9.6, 4.4), 1.8, "sc_hull_secondary")
    b.chamfer_box((0, 0, 0.6), (10.2, 10.2, 1.2), 2.0, "sc_dark_frame")
    b.bolt_ring((0, 0, 0.1), (0, 0, -1), 4.6, 12, bolt_r=0.16, bolt_h=0.25)

    # Tapered 4-chord triangulated lattice spire Z = 4.4..32.0m
    n_bays = 7
    z0, z1 = 4.4, 32.0
    for i in range(n_bays):
        ta = i / n_bays
        tb = (i + 1) / n_bays
        za, zb = z0 + ta * (z1 - z0), z0 + tb * (z1 - z0)
        wa = 3.4 * (1.0 - ta) + 0.75 * ta
        wb = 3.4 * (1.0 - tb) + 0.75 * tb
        ca_pts = [(-wa, -wa), (wa, -wa), (wa, wa), (-wa, wa)]
        cb_pts = [(-wb, -wb), (wb, -wb), (wb, wb), (-wb, wb)]
        for k in range(4):
            kn = (k + 1) % 4
            b.cylinder((ca_pts[k][0], ca_pts[k][1], za), (cb_pts[k][0], cb_pts[k][1], zb), 0.24 * (1 - 0.5 * ta), 0.24 * (1 - 0.5 * tb), 8, "sc_truss_steel", smooth=False)
            b.cylinder((cb_pts[k][0], cb_pts[k][1], zb), (cb_pts[kn][0], cb_pts[kn][1], zb), 0.13, 0.13, 6, "sc_truss_steel", smooth=False)
            b.cylinder((ca_pts[k][0], ca_pts[k][1], za), (cb_pts[kn][0], cb_pts[kn][1], zb), 0.11, 0.11, 6, "sc_truss_steel", smooth=False)

    # Mid-height telemetry relay ring + 4 planar phased-array radar panels (Z = 16.5m)
    b.hollow_ring((0, 0, 16.5), 4.6, 3.4, -0.65, 0.65, 16, "sc_hull_secondary", chamfer=0.12)
    b.hollow_ring((0, 0, 16.5), 4.75, 4.50, -0.22, 0.22, 16, "sc_glow_primary")
    for ang_d in (0, 90, 180, 270):
        ang = math.radians(ang_d)
        ca, sa = math.cos(ang), math.sin(ang)
        b.box((ca * 3.8, sa * 3.8, 10.2), (0.65, 3.2, 4.4), "sc_hull_primary", rot_deg=(0, 0, ang_d), bevel=0.08)
        b.box((ca * 4.18, sa * 4.18, 10.2), (0.14, 2.6, 3.6), "sc_hull_accent", rot_deg=(0, 0, ang_d))

    # 3 staggered parabolic deep-space dishes aimed outward
    b.parabolic_dish((2.6, 2.2, 21.5), (0.75, 0.60, 0.25), 3.4, 1.05, "sc_hull_primary", segs=20)
    b.parabolic_dish((-2.8, 0.8, 25.2), (-0.88, 0.35, 0.30), 2.5, 0.78, "sc_hull_primary", segs=18)
    b.parabolic_dish((0.4, -2.2, 28.4), (0.20, -0.92, 0.32), 1.9, 0.60, "sc_hull_primary", segs=16)

    # Apex telemetry needle & dual aviation strobes (Z = 32..38m)
    b.cylinder((0, 0, 31.8), (0, 0, 38.0), 0.32, 0.08, 10, "sc_truss_steel")
    b.hollow_ring((0, 0, 33.8), 1.4, 0.9, -0.25, 0.25, 12, "sc_glow_primary")
    b.sphere((0, 0, 38.2), 0.36, 12, 8, "sc_glow_beacon")

    b.add_col_box((0, 0, 19.0), (10.2, 10.2, 38.0))
    b.add_socket("spire_base", (0, 0, 0.0), (0, 0, -1), "deck_mount")


@station_component("Power & Comms", "Quad Attitude Thruster Pod", "5.5x5.5x4.2m orbital station-keeping RCS cluster with heat-blued parabolic bells")
def sc_attitude_thruster_pod(b: ComponentBuilder) -> None:
    # Armored manifold housing + mounting bolt plate (Z = 0..2.2m)
    b.chamfer_box((0, 0, 0.35), (5.4, 5.4, 0.7), 0.9, "sc_dark_frame")
    b.bolt_ring((0, 0, 0.72), (0, 0, 1), 2.35, 8, bolt_r=0.14, bolt_h=0.22)
    b.chamfer_box((0, 0, 1.45), (4.2, 4.2, 1.55), 0.75, "sc_hull_primary")
    b.chamfer_box((0, 0, 2.35), (2.8, 2.8, 0.65), 0.55, "sc_hull_accent")
    # Propellant accumulator dome on top
    b.sphere((0, 0, 2.85), 1.05, 16, 10, "sc_cryo_alloy")

    # 4 canted parabolic heat-blued thruster bells aiming outward/upward at 45 deg
    for i in range(4):
        ang_d = 45.0 + 90.0 * i
        ang = math.radians(ang_d)
        ca, sa = math.cos(ang), math.sin(ang)
        root = Vector((ca * 1.45, sa * 1.45, 1.55))
        aim = Vector((ca * 0.78, sa * 0.78, 0.62)).normalized()
        # Throat -> bell flare (2-stage lofted cone for parabolic nozzle look!)
        p1 = root + aim * 0.55
        p2 = root + aim * 1.45
        p3 = root + aim * 2.25
        b.cylinder(tuple(root), tuple(p1), 0.42, 0.32, 14, "sc_dark_frame")
        b.cylinder(tuple(p1), tuple(p2), 0.34, 0.68, 16, "sc_heat_bell")
        b.cylinder(tuple(p2), tuple(p3), 0.68, 0.88, 16, "sc_heat_bell")
        # Inner warm plasma glow disc recessed inside bell mouth
        b.cylinder(tuple(p1 + aim * 0.2), tuple(p1 + aim * 0.35), 0.36, 0.36, 12, "sc_glow_thermal")
        # Blast deflector collar & feed pipe
        b.pipe_run([(ca * 0.65, sa * 0.65, 2.65), (ca * 1.55, sa * 1.55, 2.15)], 0.14, "sc_truss_steel", collars=False)

    b.add_col_box((0, 0, 1.9), (5.8, 5.8, 3.8))
    b.add_socket("hull_mount", (0, 0, 0.0), (0, 0, -1), "hull_greeble")


# ===========================================================================
# CATEGORY E: WALKABLE STATION INTERIOR COMPONENTS (4 PARTS)
# ===========================================================================

@station_component("Station Interior", "Galleria Floor Wedge (45 deg)", "45-deg inlaid curved concourse deck wedge (R=8..28m) with glowing walkway guide strips")
def sc_int_galleria_floor_wedge(b: ComponentBuilder) -> None:
    # Centered around local (0, -18, 0) so 8 wedges snap cleanly around (0,0,0), top surface at exact Z = 0.0m!
    R_REF = 18.0
    ARC = 45.0
    # Structural sub-floor slab (Z = -1.2..-0.12m)
    b.arc_loft(R_REF, ARC, [(8.0, -1.2), (28.0, -1.2), (28.0, -0.10), (8.0, -0.10)], 8, "sc_dark_frame", smooth=False)
    # Large-format satin composite inlaid deck rings (Z = -0.10..0.0m) with crisp recessed metallic expansion seams
    for r0, r1 in ((8.2, 13.6), (14.2, 20.6), (21.2, 27.8)):
        b.arc_loft(R_REF, ARC - 0.6, [(r0, -0.10), (r1, -0.10), (r1, 0.0), (r0, 0.0)], 8, "sc_interior_deck", smooth=False, arc_uv=True, uv_u_scale=0.35, uv_v_scale=0.35)

    # Flush glowing walkway guidance rings & recessed brass/steel trim expansion grooves
    for r_glow, mat_g in ((13.9, "sc_glow_primary"), (20.9, "sc_glow_secondary")):
        b.arc_loft(R_REF, ARC, [(r_glow - 0.16, -0.04), (r_glow + 0.16, -0.04), (r_glow + 0.16, 0.015), (r_glow - 0.16, 0.015)], 8, mat_g, smooth=False)
    # Recessed outer perimeter service grate along window promenade
    b.arc_loft(R_REF, ARC, [(26.8, -0.03), (27.6, -0.03), (27.6, 0.012), (26.8, 0.012)], 8, "sc_trim_sheet", trim_band=6)

    # Radial dark expansion inlay ribs & structural sub-floor beams
    for frac in (-0.49, 0.0, 0.49):
        a = math.radians(frac * ARC)
        sa, ca = math.sin(a), math.cos(a)
        b.box((18.0 * sa, 18.0 * ca - R_REF, -0.02), (0.28, 19.6, 0.06), "sc_dark_frame", rot_deg=(0, 0, -frac * ARC))
        b.box((18.0 * sa, 18.0 * ca - R_REF, -1.55), (0.65, 19.2, 0.85), "sc_truss_steel", rot_deg=(0, 0, -frac * ARC))

    b.add_col_box((0, 0, -0.6), (20.0, 20.0, 1.2))
    b.add_socket("wedge_center", (0, 0, 0.0), (0, 0, 1), "floor")


@station_component("Station Interior", "Atrium Core Pillar & Halo Rings", "12x12x18m titanium central atrium column with 3 suspended concentric halo light rings")
def sc_int_core_pillar_ring(b: ComponentBuilder) -> None:
    # Stepped circular architectural plinth / concourse seating bench at Z = 0..1.4m
    b.cylinder((0, 0, 0.0), (0, 0, 0.85), 6.2, 5.7, 32, "sc_dark_frame", smooth=True)
    b.cylinder((0, 0, 0.85), (0, 0, 1.25), 5.6, 5.2, 32, "sc_interior_wall", smooth=True)
    b.hollow_ring((0, 0, 1.32), 5.35, 4.95, -0.08, 0.08, 32, "sc_glow_primary")

    # Ribbed weathered titanium central core drum (Z = 1.2..16.2m)
    b.cylinder((0, 0, 1.2), (0, 0, 16.2), 3.6, 3.6, 28, "sc_hull_secondary", smooth=True, radial_uv=True)
    for rz in (3.8, 7.6, 11.4, 14.8):
        b.hollow_ring((0, 0, rz), 3.92, 3.55, -0.22, 0.22, 28, "sc_dark_frame", chamfer=0.05)

    # 6 fluted vertical armor buttress fins with backlit trim reveals
    for i in range(6):
        ang_d = 60.0 * i
        ang = math.radians(ang_d)
        ca, sa = math.cos(ang), math.sin(ang)
        b.box((ca * 4.05, sa * 4.05, 8.6), (1.35, 1.05, 14.8), "sc_dark_frame", rot_deg=(0, 0, ang_d), bevel=0.10)
        b.box((ca * 4.55, sa * 4.55, 8.6), (0.42, 0.55, 13.6), "sc_hull_primary", rot_deg=(0, 0, ang_d), bevel=0.05)
        b.box((ca * 4.78, sa * 4.78, 8.6), (0.12, 0.16, 12.6), "sc_glow_primary", rot_deg=(0, 0, ang_d))
        # Recessed holographic concourse info display kiosk at eye level (Z = 2.4m)
        m_ang = math.radians(ang_d + 30.0)
        mca, msa = math.cos(m_ang), math.sin(m_ang)
        b.box((mca * 3.85, msa * 3.85, 2.45), (0.35, 1.75, 1.45), "sc_dark_frame", rot_deg=(0, 0, ang_d + 30.0), bevel=0.04)
        b.box((mca * 4.04, msa * 4.04, 2.45), (0.08, 1.45, 1.15), "sc_glow_primary", rot_deg=(0, 0, ang_d + 30.0))

    # 3 cantilevered concentric floating halo light rings suspended on slender tension rods
    halos = [
        (4.8,  6.8, "sc_glow_primary"),
        (9.4,  8.6, "sc_glow_secondary"),
        (13.2, 7.2, "sc_glow_primary"),
    ]
    for hz, hrad, hmat in halos:
        b.hollow_ring((0, 0, hz), hrad + 0.28, hrad - 0.28, -0.18, 0.18, 48, "sc_dark_frame", chamfer=0.04)
        b.hollow_ring((0, 0, hz - 0.18), hrad + 0.18, hrad - 0.18, -0.07, 0.07, 48, hmat)
        for k in range(6):
            ang = math.radians(60.0 * k + 15.0)
            ca, sa = math.cos(ang), math.sin(ang)
            b.cylinder((ca * hrad, sa * hrad, hz + 0.18), (ca * (hrad * 0.72), sa * (hrad * 0.72), 16.0), 0.045, 0.045, 6, "sc_truss_steel")

    # Capital ceiling collar crown (Z = 15.6..16.6m)
    b.cylinder((0, 0, 15.6), (0, 0, 16.4), 5.6, 6.4, 32, "sc_hull_primary", smooth=True)
    b.add_col_box((0, 0, 8.2), (10.5, 10.5, 16.4))
    b.add_socket("pillar_base", (0, 0, 0.0), (0, 0, -1), "floor")


@station_component("Station Interior", "Mezzanine Promenade Arc (45 deg)", "45-deg curved upper promenade gallery (R=17..27.5m) with glass balustrade & ceiling ribs")
def sc_int_mezzanine_arc(b: ComponentBuilder) -> None:
    # Centered around local (0, -22, 0), mezzanine walking surface at Z = 0.0m, ceiling ribs at Z = 7.4m
    R_REF = 22.0
    ARC = 45.0

    # Curved satin mezzanine floor slab with chamfered soffit & glowing fascia ribbon
    slab_prof = [(17.0, -0.55), (17.5, -0.85), (27.5, -0.85), (27.5, 0.0), (17.0, 0.0)]
    b.arc_loft(R_REF, ARC, slab_prof, 10, "sc_interior_wall", smooth=False)
    b.arc_loft(R_REF, ARC, [(17.6, -0.02), (27.2, -0.02), (27.2, 0.03), (17.6, 0.03)], 10, "sc_interior_deck", smooth=False, arc_uv=True, uv_u_scale=0.35, uv_v_scale=0.35)
    b.arc_loft(R_REF, ARC, [(16.88, -0.44), (17.08, -0.44), (17.08, -0.22), (16.88, -0.22)], 10, "sc_glow_primary", smooth=False)

    # Glass balustrade along inner promenade edge (R = 17.2m, Z = 0.0..1.18m) + brushed handrail
    b.arc_loft(R_REF, ARC, [(17.16, 0.08), (17.24, 0.08), (17.24, 1.08), (17.16, 1.08)], 10, "sc_panoramic_glass", cap_ends=False, smooth=True)
    b.arc_loft(R_REF, ARC, [(17.10, 1.08), (17.30, 1.08), (17.30, 1.18), (17.10, 1.18)], 10, "sc_dark_frame", smooth=False)

    # Balustrade stanchion posts & 2 slender architectural support columns beneath mezzanine
    for i in range(7):
        frac = -0.46 + i * (0.92 / 6.0)
        a = math.radians(frac * ARC)
        sa, ca = math.sin(a), math.cos(a)
        b.box((17.2 * sa, 17.2 * ca - R_REF, 0.56), (0.12, 0.16, 1.12), "sc_dark_frame", rot_deg=(0, 0, -frac * ARC))

    for frac in (-0.32, 0.32):
        a = math.radians(frac * ARC)
        sa, ca = math.sin(a), math.cos(a)
        # Support column down to main floor (Z = -7.2m)
        b.cylinder((18.6 * sa, 18.6 * ca - R_REF, -7.2), (18.6 * sa, 18.6 * ca - R_REF, -0.8), 0.58, 0.66, 14, "sc_hull_primary")
        b.cylinder((18.6 * sa, 18.6 * ca - R_REF, -7.2), (18.6 * sa, 18.6 * ca - R_REF, -6.5), 0.78, 0.72, 14, "sc_dark_frame")
        # Curved overhead acoustic ceiling rib & light coffer at Z = 7.4m
        b.box((22.2 * sa, 22.2 * ca - R_REF, 7.2), (0.85, 10.6, 0.75), "sc_hull_secondary", rot_deg=(0, 0, -frac * ARC), bevel=0.08)

    # Continuous curved overhead light coffer ribbon
    b.arc_loft(R_REF, ARC, [(20.5, 6.9), (24.0, 6.9), (24.0, 7.35), (20.5, 7.35)], 8, "sc_interior_wall", smooth=False)
    b.arc_loft(R_REF, ARC, [(21.6, 6.82), (22.9, 6.82), (22.9, 6.92), (21.6, 6.92)], 8, "sc_glow_secondary", smooth=False)

    b.add_col_box((0, 0, -0.4), (17.5, 10.5, 0.85))
    b.add_socket("mez_left",  (-R_REF * math.sin(math.radians(22.5)), R_REF * math.cos(math.radians(22.5)) - R_REF, 0.0), (-1, 0, 0), "mez_seam")
    b.add_socket("mez_right", ( R_REF * math.sin(math.radians(22.5)), R_REF * math.cos(math.radians(22.5)) - R_REF, 0.0), ( 1, 0, 0), "mez_seam")


@station_component("Station Interior", "Concourse Shopfront Bay", "8x4.5x4.2m walkable pressurized vendor/trade kiosk with backlit sign & holo terminals")
def sc_int_shopfront_bay(b: ComponentBuilder) -> None:
    # Base Z = 0..4.2m, front open toward +Y (Y in [-2.25, +2.25], X in [-4.0, +4.0])
    # Floor plinth & brushed kickplate trim
    b.box_bounds(-4.0, -2.2, 0.0, 4.0, 2.2, 0.16, "sc_dark_frame", bevel=0.03)
    # Back wall & thick chamfered side portal columns
    b.box_bounds(-4.0, -2.2, 0.15, 4.0, -1.65, 4.0, "sc_interior_wall", bevel=0.06, collide=True)
    for sx in (-1.0, 1.0):
        x0, x1 = (3.25, 4.0) if sx > 0 else (-4.0, -3.25)
        b.box_bounds(x0, -2.2, 0.15, x1, 2.1, 4.0, "sc_hull_primary", bevel=0.08, collide=True)
        b.box((sx * 3.62, 0.0, 0.35), (0.80, 4.2, 0.36), "sc_trim_sheet", trim_band=7)
        b.box((sx * 4.02, 0.0, 2.1), (0.14, 3.2, 2.4), "sc_trim_sheet", trim_band=1)

    # Overhead cantilevered canopy header with backlit illuminated trade sign lightbox!
    b.box_bounds(-4.1, -2.2, 3.35, 4.1, 2.35, 4.2, "sc_hull_secondary", bevel=0.10, collide=True)
    b.box((0.0, 2.38, 3.78), (6.8, 0.18, 0.64), "sc_dark_frame", bevel=0.03)
    b.box((0.0, 2.46, 3.78), (6.3, 0.08, 0.48), "sc_glow_primary")
    # Recessed warm ceiling downlight strip inside kiosk
    b.box((0.0, 0.2, 3.32), (6.2, 1.8, 0.08), "sc_glow_secondary")

    # Curved/chamfered front vendor service counter + recessed illuminated display showcase
    b.chamfer_box((-0.6, 1.15, 0.62), (5.2, 1.1, 1.04), 0.22, "sc_interior_wall")
    b.box((-0.6, 1.15, 1.16), (5.3, 1.18, 0.08), "sc_dark_frame", bevel=0.02)
    b.box((-0.6, 1.72, 0.65), (4.2, 0.10, 0.34), "sc_glow_secondary")
    # Dual glowing trade/brokerage holographic terminal displays on counter
    for tx in (-2.0, 0.8):
        b.box((tx, 1.25, 1.48), (0.85, 0.14, 0.56), "sc_dark_frame", rot_deg=(-14, 0, 0), bevel=0.02)
        b.box((tx, 1.32, 1.48), (0.74, 0.06, 0.44), "sc_glow_primary", rot_deg=(-14, 0, 0))

    # Back-wall illuminated merchandise / supply shelving alcoves
    for ax in (-2.1, 0.0, 2.1):
        b.box((ax, -1.48, 1.85), (1.75, 0.42, 2.55), "sc_dark_frame", bevel=0.04)
        for sz in (0.95, 1.65, 2.35):
            b.box((ax, -1.42, sz), (1.55, 0.36, 0.08), "sc_hull_accent")
            b.box((ax, -1.58, sz + 0.18), (1.42, 0.06, 0.16), "sc_glow_secondary")

    b.add_socket("back_wall", (0, -2.2, 0), (0, -1, 0), "wall_mount")
    b.add_socket("kiosk_front", (0, 2.4, 0), (0, 1, 0), "interact")


# ---------------------------------------------------------------------------
# Build, Export & Manifest Pipeline
# ---------------------------------------------------------------------------

def build_component(name: str, load_textures: bool = True) -> Tuple[bpy.types.Object, bpy.types.Object, dict]:
    spec = STATION_COMPONENTS[name]
    b = ComponentBuilder(name)
    spec["build"](b)
    obj, col_obj, meta = b.finish(load_textures=load_textures)
    meta["category"] = spec["category"]
    meta["label"] = spec["label"]
    meta["description"] = spec["description"]
    return obj, col_obj, meta


def build_all_station_components(load_textures: bool = True) -> Dict[str, Tuple[bpy.types.Object, bpy.types.Object, dict]]:
    """Builds all 28 Tier-1 orbital station atomic components into the active Blender scene."""
    out: Dict[str, Tuple[bpy.types.Object, bpy.types.Object, dict]] = {}
    for name in STATION_COMPONENTS:
        out[name] = build_component(name, load_textures=load_textures)
    return out


def export_component_glb(obj: bpy.types.Object, filepath: str) -> None:
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.hide_viewport = False
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_image_format="NONE",
        export_yup=True,
        export_normals=True,
        export_texcoords=True,
        export_materials="EXPORT",
    )


def write_components_manifest(
    out_dir: str,
    kit: Dict[str, Tuple[bpy.types.Object, bpy.types.Object, dict]],
    stations_meta: Optional[Dict[str, dict]] = None,
) -> str:
    os.makedirs(out_dir, exist_ok=True)
    manifest = {
        "schema_version": 2,
        "kit": "station_modular_tier1",
        "component_count": len(kit),
        "components": {name: meta for name, (_, _, meta) in kit.items()},
        "composed_stations": stations_meta or {},
    }
    path = os.path.join(out_dir, "station_components.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    return path

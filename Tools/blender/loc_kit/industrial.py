"""Tier-2 High-Detail Industrial Outpost & Mining Refinery Sub-Assembly Kit (Pass 2 AAA).

True tiered hard-surface architectural kit built on Pillar 2A's Tier-1 atomic library
(`loc_kit.atomic` + `loc_kit.geom`) and Tier-0 2048x2048 PBR texture sets
(`SourceAssets/generated/location_textures/loc_*.png` + `trim_bands.json`):

  Tier-1 (loc_kit.atomic) -> composed into Tier-2 modules -> assembled into Tier-3 compound:
    - ind_derrick_tower         (~13 x 13 x 35.4 m)  High-poly thermal-smelter extraction rig
    - ind_pressure_dome_silo    (~14.4 x 14.4 x 12m) 48-seg arched-rib pressure dome tank
    - ind_vertical_silo_cluster (~10.5 x 18 x 15 m)  40-seg numbered 01/02/03 ore silo battery
    - ind_ops_building_walkable (~20 x 19 x 9.6 m)   Walkable Ops Center composed from 20+ Tier-1 atomic parts
    - ind_foundation_deck       (~24 x 24 x 5 m)     Terraced concrete deck w/ grated pipe trench
    - ind_cargo_yard_pad        (~18 x 14 x 7.5 m)   Freight pad w/ ISO corrugated containers & I-beam gantry
    - ind_landing_pad_medium    (~38 x 38 x 4.5 m)   Octagonal pad w/ blast deflectors & fueling station
    - ind_outpost_compound      (~111 x 64 x 37 m)   Full multi-terrace refinery compound (Tier-3 assembly)

Every module uses:
  - Per-bucket ANGLE-limited Bevels + smooth shading + Weighted Normals
  - Real 2048x2048 PBR textures (_col, _nor DX->GL flipped, _orm AO+Rough+Metal, _emi)
  - Exact 10-band trim_bands.json UV mapping + 1m box UVs + seamless 360-deg cylindrical UVs
  - Baked 'Wear' vertex colors (R=convex edge wear, G=crevice AO grime, B=accent) wired into Cycles
  - Visual (<name>.glb) + convex collision (<name>_c.glb) + industrial_kit.json metadata
"""

from __future__ import annotations

import json
import math
import os
import sys
from typing import Any

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

from loc_kit import atomic  # noqa: E402
from loc_kit.geom import (  # noqa: E402
    BEVEL_BUCKETS,
    BOX_FACES,
    GRID_H,
    GRID_M,
    MATERIAL_SPECS as BASE_MATERIAL_SPECS,
    TEX_DIR,
    WALL_T,
    KitBuilder,
    _load_image_cached,
    load_trim_bands,
)

# ---------------------------------------------------------------------------
# Extended Tier-0 + Frontier Heavy-Industry 2K PBR Material Library
# ---------------------------------------------------------------------------
IND_MATERIAL_SPECS: dict[str, dict[str, Any]] = {}
for _k, _v in BASE_MATERIAL_SPECS.items():
    IND_MATERIAL_SPECS[_k] = dict(_v)

# Refine base clear glass for crystal-clear bidirectional walkable window views
IND_MATERIAL_SPECS["loc_glass_clear"] = {
    "tex_set": None, "uv_scale": 1.0, "tint": (0.14, 0.25, 0.32),
    "rough": 0.04, "metal": 0.08, "emissive": None, "emi_strength": 0.0, "alpha": 0.26,
    "ue_mi": "/Game/Locations/Shared/Instances/MI_LocCurtainGlass",
}

# Rich weathered industrial PBR materials backed by real 2K Tier-0 maps!
IND_MATERIAL_SPECS.update({
    "ind_forge_copper": {
        "tex_set": "loc_industrial_steel", "uv_scale": 0.25, "tint": (0.86, 0.30, 0.065),
        "rough": 0.38, "rough_scale": 0.85, "metal": 0.42, "metal_scale": 0.52,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "ind_slate_armor": {
        "tex_set": "loc_industrial_steel", "uv_scale": 0.25, "tint": (0.42, 0.49, 0.54),
        "rough": 0.44, "rough_scale": 0.95, "metal": 0.65, "metal_scale": 0.80,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "ind_charcoal_frame": {
        "tex_set": "loc_industrial_steel", "uv_scale": 0.35, "tint": (0.20, 0.22, 0.25),
        "rough": 0.40, "rough_scale": 0.92, "metal": 0.82, "metal_scale": 0.95,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "ind_titanium_warm": {
        "tex_set": "loc_white_cladding", "uv_scale": 0.22, "tint": (0.90, 0.89, 0.85),
        "rough": 0.34, "rough_scale": 1.05, "metal": 0.18, "metal_scale": 1.0,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocWhiteCladding",
    },
    "ind_metal_bright": {
        "tex_set": "loc_industrial_steel", "uv_scale": 0.40, "tint": (0.86, 0.89, 0.92),
        "rough": 0.26, "rough_scale": 0.62, "metal": 0.92, "metal_scale": 1.0,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "ind_pipe_rust": {
        "tex_set": "loc_industrial_steel", "uv_scale": 0.35, "tint": (0.50, 0.32, 0.22),
        "rough": 0.50, "rough_scale": 1.08, "metal": 0.68, "metal_scale": 0.82,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "ind_concrete_dark": {
        "tex_set": "loc_concrete_deck", "uv_scale": 0.22, "tint": (0.56, 0.57, 0.58),
        "rough": 0.88, "rough_scale": 1.0, "metal": 0.0, "metal_scale": 0.0,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocConcreteDeck",
    },
    "ind_asphalt_trench": {
        "tex_set": "loc_concrete_deck", "uv_scale": 0.28, "tint": (0.24, 0.25, 0.27),
        "rough": 0.90, "rough_scale": 1.05, "metal": 0.02, "metal_scale": 0.0,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocConcreteDeck",
    },
    "ind_hazard_yellow": {
        "tex_set": "loc_industrial_steel", "uv_scale": 0.35, "tint": (0.94, 0.62, 0.05),
        "rough": 0.40, "rough_scale": 0.88, "metal": 0.14, "metal_scale": 0.22,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "ind_ochre_cargo": {
        "tex_set": "loc_industrial_steel", "uv_scale": 0.28, "tint": (0.78, 0.52, 0.12),
        "rough": 0.48, "rough_scale": 1.0, "metal": 0.22, "metal_scale": 0.30,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "ind_olive_cargo": {
        "tex_set": "loc_industrial_steel", "uv_scale": 0.28, "tint": (0.34, 0.43, 0.28),
        "rough": 0.50, "rough_scale": 1.02, "metal": 0.24, "metal_scale": 0.32,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "ind_bluegrey_cargo": {
        "tex_set": "loc_industrial_steel", "uv_scale": 0.28, "tint": (0.24, 0.40, 0.52),
        "rough": 0.46, "rough_scale": 0.96, "metal": 0.30, "metal_scale": 0.38,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "ind_red_valve": {
        "tex_set": "loc_white_cladding", "uv_scale": 0.40, "tint": (0.68, 0.09, 0.06),
        "rough": 0.34, "rough_scale": 0.90, "metal": 0.25, "metal_scale": 0.60,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocWhiteCladding",
    },
    "ind_upholstery_dark": {
        "tex_set": "loc_interior_finish", "uv_scale": 0.80, "tint": (0.14, 0.16, 0.19),
        "rough": 0.68, "rough_scale": 1.25, "metal": 0.04, "metal_scale": 0.0,
        "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocInteriorFinish",
    },
    "ind_screen_dark": {
        "tex_set": None, "uv_scale": 1.0, "tint": (0.015, 0.032, 0.046),
        "rough": 0.10, "metal": 0.15, "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocCurtainGlass",
    },
    "ind_glow_molten": {
        "tex_set": None, "uv_scale": 1.0, "tint": (1.0, 0.22, 0.02),
        "rough": 0.22, "metal": 0.0, "emissive": (1.0, 0.24, 0.02), "emi_strength": 16.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocEmissive_Amber",
    },
    "ind_holo_cyan": {
        "tex_set": None, "uv_scale": 1.0, "tint": (0.10, 0.85, 1.0),
        "rough": 0.12, "metal": 0.0, "emissive": (0.12, 0.88, 1.0), "emi_strength": 5.5, "alpha": 0.68,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocEmissive_Cyan",
    },
})

IND_SLOT_NAMES = list(IND_MATERIAL_SPECS.keys())
IND_SLOT_INDEX = {name: i for i, name in enumerate(IND_SLOT_NAMES)}


def ensure_ind_material(name: str, load_textures: bool = True) -> bpy.types.Material:
    """Creates or returns a Blender Principled BSDF wired to 2K PBR maps + ORM AO + 'Wear' vertex colors."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    spec = IND_MATERIAL_SPECS[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tint = spec["tint"]
    mat.diffuse_color = (tint[0], tint[1], tint[2], spec["alpha"])
    mat.metallic = spec["metal"]
    mat.roughness = spec["rough"]

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (420, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Base Color"].default_value = (tint[0], tint[1], tint[2], 1.0)
    bsdf.inputs["Metallic"].default_value = spec["metal"]
    bsdf.inputs["Roughness"].default_value = spec["rough"]
    if "Alpha" in bsdf.inputs and spec["alpha"] < 0.99:
        bsdf.inputs["Alpha"].default_value = spec["alpha"]
        if name == "loc_glass_clear":
            if "IOR" in bsdf.inputs:
                bsdf.inputs["IOR"].default_value = 1.48
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.45

    tex_set = spec["tex_set"]
    if load_textures and tex_set is not None:
        col_path = os.path.join(TEX_DIR, f"{tex_set}_col.png")
        nor_path = os.path.join(TEX_DIR, f"{tex_set}_nor.png")
        orm_path = os.path.join(TEX_DIR, f"{tex_set}_orm.png")
        emi_path = os.path.join(TEX_DIR, f"{tex_set}_emi.png")

        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-1080, 0)
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.location = (-880, 0)
        sc = spec["uv_scale"]
        mp.inputs["Scale"].default_value = (sc, sc, 1.0)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

        # Vertex Color 'Wear' (R = convex edge wear, G = concave crevice grime)
        vcol = nt.nodes.new("ShaderNodeVertexColor")
        vcol.layer_name = "Wear"
        vcol.location = (-660, 520)
        sep_w = nt.nodes.new("ShaderNodeSeparateColor")
        sep_w.location = (-440, 520)
        nt.links.new(vcol.outputs["Color"], sep_w.inputs["Color"])

        # Base color chain
        col_out = None
        if os.path.exists(col_path):
            n_col = nt.nodes.new("ShaderNodeTexImage")
            n_col.location = (-620, 260)
            n_col.image = _load_image_cached(col_path, "sRGB")
            nt.links.new(mp.outputs["Vector"], n_col.inputs["Vector"])
            col_out = n_col.outputs["Color"]

            if tint != (1.0, 1.0, 1.0):
                mix_t = nt.nodes.new("ShaderNodeMix")
                mix_t.data_type = "RGBA"
                mix_t.blend_type = "MULTIPLY"
                mix_t.location = (-340, 260)
                mix_t.inputs["Factor"].default_value = 1.0
                mix_t.inputs[7].default_value = (tint[0], tint[1], tint[2], 1.0)
                nt.links.new(col_out, mix_t.inputs[6])
                col_out = mix_t.outputs[2]

        # ORM chain (R = AO, G = Roughness, B = Metallic)
        if os.path.exists(orm_path):
            n_orm = nt.nodes.new("ShaderNodeTexImage")
            n_orm.location = (-620, -40)
            n_orm.image = _load_image_cached(orm_path, "Non-Color")
            nt.links.new(mp.outputs["Vector"], n_orm.inputs["Vector"])
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            sep.location = (-360, -40)
            nt.links.new(n_orm.outputs["Color"], sep.inputs["Color"])

            # Multiply texture AO (Red channel) into Base Color
            if col_out is not None:
                mix_ao = nt.nodes.new("ShaderNodeMix")
                mix_ao.data_type = "RGBA"
                mix_ao.blend_type = "MULTIPLY"
                mix_ao.location = (-140, 260)
                mix_ao.inputs["Factor"].default_value = 0.65
                nt.links.new(col_out, mix_ao.inputs[6])
                nt.links.new(sep.outputs["Red"], mix_ao.inputs[7])
                col_out = mix_ao.outputs[2]

            # Roughness with optional scale
            rough_scale = spec.get("rough_scale", 1.0)
            if abs(rough_scale - 1.0) > 1e-3:
                m_r = nt.nodes.new("ShaderNodeMath")
                m_r.operation = "MULTIPLY"
                m_r.use_clamp = True
                m_r.location = (-80, -40)
                m_r.inputs[1].default_value = rough_scale
                nt.links.new(sep.outputs["Green"], m_r.inputs[0])
                nt.links.new(m_r.outputs["Value"], bsdf.inputs["Roughness"])
            else:
                nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])

            # Metallic with optional scale
            metal_scale = spec.get("metal_scale", 1.0)
            if abs(metal_scale - 1.0) > 1e-3:
                m_m = nt.nodes.new("ShaderNodeMath")
                m_m.operation = "MULTIPLY"
                m_m.use_clamp = True
                m_m.location = (-80, -160)
                m_m.inputs[1].default_value = metal_scale
                nt.links.new(sep.outputs["Blue"], m_m.inputs[0])
                nt.links.new(m_m.outputs["Value"], bsdf.inputs["Metallic"])
            else:
                nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

        # Apply subtle Vertex Color Wear: crevice AO darkening + convex bevel edge highlight!
        if col_out is not None and tex_set != "loc_trim_arch":
            # Crevice grime darkening via Wear.G
            grime_fac = nt.nodes.new("ShaderNodeMath")
            grime_fac.operation = "MULTIPLY"
            grime_fac.location = (-120, 440)
            grime_fac.inputs[1].default_value = 0.34
            nt.links.new(sep_w.outputs["Green"], grime_fac.inputs[0])

            mix_grime = nt.nodes.new("ShaderNodeMix")
            mix_grime.data_type = "RGBA"
            mix_grime.blend_type = "MULTIPLY"
            mix_grime.location = (60, 260)
            mix_grime.inputs[7].default_value = (0.38, 0.36, 0.34, 1.0)
            nt.links.new(grime_fac.outputs["Value"], mix_grime.inputs["Factor"])
            nt.links.new(col_out, mix_grime.inputs[6])
            col_out = mix_grime.outputs[2]

            # Convex edge chipping highlight via Wear.R
            edge_fac = nt.nodes.new("ShaderNodeMath")
            edge_fac.operation = "MULTIPLY"
            edge_fac.location = (-120, 580)
            edge_fac.inputs[1].default_value = 0.16
            nt.links.new(sep_w.outputs["Red"], edge_fac.inputs[0])

            mix_edge = nt.nodes.new("ShaderNodeMix")
            mix_edge.data_type = "RGBA"
            mix_edge.blend_type = "SCREEN"
            mix_edge.location = (220, 260)
            mix_edge.inputs[7].default_value = (0.72, 0.75, 0.80, 1.0)
            nt.links.new(edge_fac.outputs["Value"], mix_edge.inputs["Factor"])
            nt.links.new(col_out, mix_edge.inputs[6])
            col_out = mix_edge.outputs[2]

        if col_out is not None:
            nt.links.new(col_out, bsdf.inputs["Base Color"])

        if os.path.exists(nor_path):
            n_nor = nt.nodes.new("ShaderNodeTexImage")
            n_nor.location = (-620, -340)
            n_nor.image = _load_image_cached(nor_path, "Non-Color")
            nt.links.new(mp.outputs["Vector"], n_nor.inputs["Vector"])
            sep_n = nt.nodes.new("ShaderNodeSeparateColor")
            sep_n.location = (-360, -340)
            nt.links.new(n_nor.outputs["Color"], sep_n.inputs["Color"])
            inv_g = nt.nodes.new("ShaderNodeMath")
            inv_g.operation = "SUBTRACT"
            inv_g.location = (-180, -360)
            inv_g.inputs[0].default_value = 1.0
            nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])
            comb_n = nt.nodes.new("ShaderNodeCombineColor")
            comb_n.location = (-20, -340)
            nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
            nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
            nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.location = (180, -340)
            nmap.inputs["Strength"].default_value = 0.92
            nt.links.new(comb_n.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

        if spec["emissive"] is not None and os.path.exists(emi_path):
            n_emi = nt.nodes.new("ShaderNodeTexImage")
            n_emi.location = (-620, -600)
            n_emi.image = _load_image_cached(emi_path, "sRGB")
            nt.links.new(mp.outputs["Vector"], n_emi.inputs["Vector"])
            nt.links.new(n_emi.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = spec["emi_strength"]
    elif spec["emissive"] is not None:
        e = spec["emissive"]
        bsdf.inputs["Emission Color"].default_value = (e[0], e[1], e[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = spec["emi_strength"]

    return mat


# ---------------------------------------------------------------------------
# IndKitBuilder — Extends loc_kit.geom.KitBuilder with Tier-1 Composition,
# Seamless Cylindrical UVs, Flanged I-Beams, Sculpted Props & Extended PBR
# ---------------------------------------------------------------------------
class IndKitBuilder(KitBuilder):
    """High-detail hard-surface builder compatible with ALL loc_kit.atomic builders."""

    def __init__(self, name: str):
        super().__init__(name)
        self.clear_glass_override: bool = False
        self.composed_atomic: dict[str, int] = {}
        self.walk_net: list[list[list[float]]] = []
        self.interior_bounds: list[dict[str, Any]] = []
        self.lights: list[dict[str, Any]] = []

    def _bucket(self, kind: str):
        bm = self.buckets.get(kind)
        if bm is None:
            bm = bmesh.new()
            bm.faces.layers.int.new("trim_band")
            bm.faces.layers.float.new("trim_u0")
            bm.faces.layers.float.new("trim_u1")
            bm.faces.layers.float.new("accent_mask")
            # Cylindrical UV metadata (cyl_r > 0 enables seamless 360-deg cylindrical unwrap!)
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
        if self.clear_glass_override and mat_name == "loc_curtain_glass":
            mat_name = "loc_glass_clear"
        bm = self._bucket(bucket)
        tb_layer = bm.faces.layers.int["trim_band"]
        u0_layer = bm.faces.layers.float["trim_u0"]
        u1_layer = bm.faces.layers.float["trim_u1"]
        ac_layer = bm.faces.layers.float["accent_mask"]
        cx_layer = bm.faces.layers.float["cyl_cx"]
        cy_layer = bm.faces.layers.float["cyl_cy"]
        cr_layer = bm.faces.layers.float["cyl_r"]

        m_idx = IND_SLOT_INDEX[mat_name]
        M = self.xform
        verts = [bm.verts.new(M @ Vector(p)) for p in pts]
        w_cx, w_cy, w_r = 0.0, 0.0, 0.0
        if cyl_meta is not None:
            wc = M @ Vector((cyl_meta[0], cyl_meta[1], 0.0))
            w_cx, w_cy, w_r = wc.x, wc.y, float(cyl_meta[2])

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
            f[cx_layer] = w_cx
            f[cy_layer] = w_cy
            f[cr_layer] = w_r
            created.append(f)
        return created

    def push_tf(
        self,
        pos: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
    ) -> None:
        m_t = Matrix.Translation(Vector(pos))
        m_r = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
        m_s = Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
        self.push_xform(m_t @ m_r @ m_s)

    def place_atomic(
        self,
        part_fn,
        pos: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
        clear_glass: bool = False,
    ) -> None:
        """Composes a Pillar 2A Tier-1 atomic part directly into this Tier-2 assembly."""
        prev = self.clear_glass_override
        self.clear_glass_override = clear_glass
        self.push_tf(pos, rot_deg, scale)
        part_fn(self)
        self.pop_xform()
        self.clear_glass_override = prev
        pname = part_fn.__name__
        self.composed_atomic[pname] = self.composed_atomic.get(pname, 0) + 1

    # ---- Metadata helpers ----
    def add_walk_path(self, pts: list[tuple[float, float, float]]) -> None:
        M = self.xform
        self.walk_net.append([[round((M @ Vector(p)).x, 3), round((M @ Vector(p)).y, 3), round((M @ Vector(p)).z, 3)] for p in pts])

    def add_interior_room(self, room_name: str, lo: tuple[float, float, float], hi: tuple[float, float, float]) -> None:
        M = self.xform
        corners = [M @ Vector((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        self.interior_bounds.append({
            "room": room_name,
            "min": [round(min(c.x for c in corners), 3), round(min(c.y for c in corners), 3), round(min(c.z for c in corners), 3)],
            "max": [round(max(c.x for c in corners), 3), round(max(c.y for c in corners), 3), round(max(c.z for c in corners), 3)],
        })

    def add_light(
        self,
        pos: tuple[float, float, float],
        rgb: tuple[float, float, float],
        intensity: float,
        radius: float = 8.0,
        kind: str = "point",
    ) -> None:
        wp = self.xform @ Vector(pos)
        self.lights.append({
            "pos": [round(wp.x, 3), round(wp.y, 3), round(wp.z, 3)],
            "color": [round(rgb[0], 3), round(rgb[1], 3), round(rgb[2], 3)],
            "intensity": round(intensity, 1),
            "radius": round(radius, 2),
            "kind": kind,
        })

    # ---- High-Detail Hard-Surface Primitives ----
    def box_c(
        self,
        cx: float,
        cy: float,
        cz: float,
        sx: float,
        sy: float,
        sz: float,
        mat: str = "loc_industrial_steel",
        bucket: str = "plate",
        trim_band: int = -1,
        trim_u: tuple[float, float] = (0.0, 1.0),
        collide: bool = False,
    ) -> None:
        """Center-and-size box convenience wrapper."""
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        self.box(cx - hx, cy - hy, cz - hz, cx + hx, cy + hy, cz + hz, mat=mat, bucket=bucket, trim_band=trim_band, trim_u=trim_u)
        if collide:
            self.add_collider_box(cx - hx, cy - hy, cz - hz, cx + hx, cy + hy, cz + hz)

    def battered_oct_plinth(
        self,
        cx: float,
        cy: float,
        z0: float,
        z1: float,
        sx0: float,
        sy0: float,
        sx1: float,
        sy1: float,
        ch0: float,
        ch1: float,
        mat: str = "loc_concrete_deck",
        bucket: str = "chunky",
        collide: bool = True,
    ) -> None:
        """Tapered battered chamfered-octagon structural prism from z0 to z1."""
        def ring(sx, sy, ch, z):
            hx, hy = sx * 0.5, sy * 0.5
            c = min(ch, hx * 0.45, hy * 0.45)
            return [
                (cx - hx + c, cy - hy, z), (cx + hx - c, cy - hy, z),
                (cx + hx, cy - hy + c, z), (cx + hx, cy + hy - c, z),
                (cx + hx - c, cy + hy, z), (cx - hx + c, cy + hy, z),
                (cx - hx, cy + hy - c, z), (cx - hx, cy - hy + c, z),
            ]
        self.loft_rings([ring(sx0, sy0, ch0, z0), ring(sx1, sy1, ch1, z1)], mat=mat, bucket=bucket, closed_ends=True)
        if collide:
            self.add_collider_box(cx - sx1 * 0.5, cy - sy1 * 0.5, z0, cx + sx1 * 0.5, cy + sy1 * 0.5, z1)

    def smooth_cylinder(
        self,
        cx: float,
        cy: float,
        z0: float,
        z1: float,
        r0: float,
        r1: float | None = None,
        segs: int = 40,
        mat: str = "loc_industrial_steel",
        bucket: str = "plate",
        trim_band: int = -1,
        trim_u: tuple[float, float] = (0.0, 1.0),
        cyl_uv: bool = True,
        collide: bool = False,
    ) -> None:
        """High-segment vertical cylinder/frustum with seamless 360-deg cylindrical UV projection."""
        if r1 is None:
            r1 = r0
        r_bot, r_top = [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            r_bot.append((cx + r0 * ca, cy + r0 * sa, z0))
            r_top.append((cx + r1 * ca, cy + r1 * sa, z1))
        pts = r_bot + r_top
        side_faces = [(i, (i + 1) % segs, segs + ((i + 1) % segs), segs + i) for i in range(segs)]
        cap_faces = [tuple(range(segs - 1, -1, -1)), tuple(range(segs, 2 * segs))]
        c_meta = (cx, cy, max(r0, r1)) if (cyl_uv and trim_band < 0) else None
        self._emit_poly(pts, side_faces, mat, bucket=bucket, trim_band=trim_band, trim_u=trim_u, cyl_meta=c_meta)
        self._emit_poly(pts, cap_faces, mat, bucket=bucket, trim_band=trim_band, trim_u=trim_u)
        if collide:
            rmax = max(r0, r1)
            self.add_collider_box(cx - rmax, cy - rmax, z0, cx + rmax, cy + rmax, z1)

    def smooth_ring(
        self,
        cx: float,
        cy: float,
        z0: float,
        z1: float,
        r_in: float,
        r_out: float,
        segs: int = 40,
        mat: str = "loc_industrial_steel",
        bucket: str = "plate",
        trim_band: int = -1,
    ) -> None:
        """Smooth high-segment hollow cylindrical ring (wall thickness r_out - r_in)."""
        pts = []
        for z, r in ((z0, r_out), (z1, r_out), (z1, r_in), (z0, r_in)):
            for i in range(segs):
                a = 2.0 * math.pi * i / segs
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
        faces = []
        for rk in range(4):
            ra = rk * segs
            rb = ((rk + 1) % 4) * segs
            for i in range(segs):
                j = (i + 1) % segs
                faces.append((ra + i, ra + j, rb + j, rb + i))
        c_meta = (cx, cy, r_out) if trim_band < 0 else None
        self._emit_poly(pts, faces, mat, bucket=bucket, trim_band=trim_band, cyl_meta=c_meta)

    def smooth_dome(
        self,
        cx: float,
        cy: float,
        z0: float,
        radius: float,
        height: float,
        segs: int = 48,
        rings: int = 10,
        mat: str = "ind_titanium_warm",
        bucket: str = "plate",
    ) -> None:
        """Buttery-smooth ellipsoidal pressure dome with seamless radial UVs (ZERO facets)."""
        all_rings = []
        for r in range(rings):
            t = r / rings
            phi = t * (math.pi * 0.475)
            rr = radius * math.cos(phi)
            zz = z0 + height * math.sin(phi)
            ring = []
            for s in range(segs):
                a = 2.0 * math.pi * s / segs
                ring.append((cx + rr * math.cos(a), cy + rr * math.sin(a), zz))
            all_rings.append(ring)
        # Tiny top polar ring to avoid degenerate triangles while staying closed
        top_r = radius * 0.04
        top_ring = [(cx + top_r * math.cos(2.0 * math.pi * s / segs),
                     cy + top_r * math.sin(2.0 * math.pi * s / segs), z0 + height) for s in range(segs)]
        all_rings.append(top_ring)

        n = segs
        m = len(all_rings)
        pts = [p for ring in all_rings for p in ring]
        faces = [tuple(range((m - 1) * n, m * n))]
        for k in range(m - 1):
            a = k * n
            b = (k + 1) * n
            for i in range(n):
                j = (i + 1) % n
                faces.append((a + i, a + j, b + j, b + i))
        self._emit_poly(pts, faces, mat, bucket=bucket, cyl_meta=(cx, cy, radius))

    def i_beam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        depth: float = 0.36,
        flange_w: float = 0.24,
        web_t: float = 0.06,
        flange_t: float = 0.055,
        mat: str = "ind_charcoal_frame",
        bucket: str = "frame",
    ) -> None:
        """True flanged structural steel I-beam / H-beam spanning p0 -> p1."""
        v0, v1 = Vector(p0), Vector(p1)
        delta = v1 - v0
        L = delta.length
        if L < 1e-4:
            return
        z_ax = delta.normalized()
        ref = Vector((0, 0, 1)) if abs(z_ax.z) < 0.92 else Vector((1, 0, 0))
        x_ax = ref.cross(z_ax).normalized()
        y_ax = z_ax.cross(x_ax).normalized()
        M = Matrix((
            (x_ax.x, y_ax.x, z_ax.x, v0.x),
            (x_ax.y, y_ax.y, z_ax.y, v0.y),
            (x_ax.z, y_ax.z, z_ax.z, v0.z),
            (0.0, 0.0, 0.0, 1.0),
        ))
        self.push_xform(M)
        hd = depth * 0.5
        hw = flange_w * 0.5
        # Central web + 2 outer flanges
        self.box(-web_t * 0.5, -hd + flange_t, 0.0, web_t * 0.5, hd - flange_t, L, mat, bucket=bucket)
        self.box(-hw, hd - flange_t, 0.0, hw, hd, L, mat, bucket=bucket)
        self.box(-hw, -hd, 0.0, hw, -hd + flange_t, L, mat, bucket=bucket)
        self.pop_xform()

    def bolted_flange(
        self,
        cx: float,
        cy: float,
        zc: float,
        r_inner: float,
        r_outer: float,
        height: float = 0.28,
        n_bolts: int = 12,
        segs: int = 36,
        mat_ring: str = "loc_trim_arch",
        mat_bolt: str = "ind_metal_bright",
    ) -> None:
        """Heavy bolted pressure-vessel collar with individual circumferential hex bolts."""
        hz = height * 0.5
        tb = 5 if mat_ring == "loc_trim_arch" else -1
        self.smooth_cylinder(cx, cy, zc - hz, zc + hz, r_outer, r_outer, segs=segs, mat=mat_ring, bucket="frame", trim_band=tb)
        # Upper & lower chamfered flange lips
        for sgn in (-1.0, 1.0):
            lz = zc + sgn * (hz + 0.035)
            self.smooth_cylinder(cx, cy, lz - 0.035, lz + 0.035, r_outer + 0.06, r_outer + 0.06, segs=segs, mat="ind_charcoal_frame", bucket="fine")
        # Individual hex bolt heads protruding radially & axially
        r_bolt = r_outer + 0.03
        for i in range(n_bolts):
            a = 2.0 * math.pi * i / n_bolts
            bx = cx + r_bolt * math.cos(a)
            by = cy + r_bolt * math.sin(a)
            self.cylinder((bx, by, zc - hz - 0.09), (bx, by, zc + hz + 0.09), 0.032, 0.032, segs=6, mat=mat_bolt, bucket="fine")

    def handwheel_valve(
        self,
        pos: tuple[float, float, float],
        axis_dir: tuple[float, float, float] = (0, 1, 0),
        radius: float = 0.22,
        mat_wheel: str = "ind_red_valve",
    ) -> None:
        """Detailed industrial gate shutoff valve with bonnet, stem & spoked red handwheel."""
        p = Vector(pos)
        d = Vector(axis_dir).normalized()
        ref = Vector((0, 0, 1)) if abs(d.z) < 0.92 else Vector((1, 0, 0))
        e1 = d.cross(ref).normalized()
        e2 = d.cross(e1).normalized()
        # Valve body block + bonnet + stem
        self.cylinder(p - d * 0.14, p + d * 0.10, radius * 0.65, radius * 0.52, segs=12, mat="ind_charcoal_frame", bucket="frame")
        self.cylinder(p + d * 0.08, p + d * 0.28, radius * 0.16, radius * 0.16, segs=10, mat="ind_metal_bright", bucket="fine")
        # Circular handwheel rim
        wc = p + d * 0.28
        self.hollow_tube(wc - d * 0.025, wc + d * 0.025, radius, radius * 0.78, segs=18, mat=mat_wheel, bucket="fine")
        # 4 radial spokes
        for k in range(4):
            a = k * math.pi * 0.5
            rvec = (e1 * math.cos(a) + e2 * math.sin(a)) * (radius * 0.85)
            self.cylinder(wc - rvec, wc + rvec, 0.018, 0.018, segs=6, mat=mat_wheel, bucket="fine")

    def heavy_pipe_run(
        self,
        points: list[tuple[float, float, float]],
        radius: float = 0.24,
        segs: int = 18,
        mat: str = "ind_pipe_rust",
        u_clamps: bool = True,
    ) -> None:
        """Smooth high-segment industrial pipe run with bolted collar flanges & elbow hubs."""
        pts = [Vector(p) for p in points]
        for i in range(len(pts) - 1):
            p0, p1 = pts[i], pts[i + 1]
            L = (p1 - p0).length
            if L < 1e-4:
                continue
            d = (p1 - p0).normalized()
            self.cylinder(p0, p1, radius, radius, segs=segs, mat=mat, bucket="frame")
            if u_clamps and L > 0.7:
                n_c = max(2, int(L / 3.2) + 1)
                for k in range(n_c):
                    frac = 0.10 + 0.80 * (k / max(1, n_c - 1))
                    c = p0.lerp(p1, frac)
                    self.cylinder(c - d * 0.045, c + d * 0.045, radius * 1.28, radius * 1.28, segs=segs, mat="loc_trim_arch", bucket="fine", trim_band=5)
        for p in pts[1:-1]:
            self.box_c(p.x, p.y, p.z, radius * 2.3, radius * 2.3, radius * 2.3, mat="ind_charcoal_frame", bucket="frame")

    def industrial_catwalk(
        self,
        length: float,
        width: float = 1.45,
        rail_l: bool = True,
        rail_r: bool = True,
        rail_f: bool = False,
        rail_b: bool = False,
        collide: bool = True,
    ) -> None:
        """Perforated anti-slip steel grating catwalk (trim_band=6) w/ girder side rails, toe-boards & stanchions."""
        hw = width * 0.5
        # Structural girder perimeter frame (trim_band=2)
        self.box(-hw, 0.0, -0.16, -hw + 0.10, length, 0.0, "loc_trim_arch", bucket="frame", trim_band=2)
        self.box(hw - 0.10, 0.0, -0.16, hw, length, 0.0, "loc_trim_arch", bucket="frame", trim_band=2)
        self.box(-hw, 0.0, -0.16, hw, 0.10, 0.0, "ind_charcoal_frame", bucket="frame")
        self.box(-hw, length - 0.10, -0.16, hw, length, 0.0, "ind_charcoal_frame", bucket="frame")
        # Perforated catwalk steel grating deck (trim_band=6!)
        self.box(-hw + 0.08, 0.08, -0.05, hw - 0.08, length - 0.08, 0.0, "loc_trim_arch", bucket="plate", trim_band=6)
        if collide:
            self.add_collider_box(-hw, 0.0, -0.16, hw, length, 0.0)
        # Toe-kick boards + tubular stanchions & dual rails
        for side, en in ((-1.0, rail_l), (1.0, rail_r)):
            if not en:
                continue
            rx = side * (hw - 0.05)
            self.box(rx - 0.025, 0.0, 0.0, rx + 0.025, length, 0.15, "ind_hazard_yellow", bucket="frame")
            self.cylinder((rx, 0.0, 1.08), (rx, length, 1.08), 0.028, 0.028, segs=10, mat="ind_metal_bright", bucket="fine")
            self.cylinder((rx, 0.0, 0.58), (rx, length, 0.58), 0.020, 0.020, segs=8, mat="ind_metal_bright", bucket="fine")
            posts = max(2, int(length / 1.8) + 1)
            for i in range(posts):
                yy = length * i / (posts - 1)
                self.cylinder((rx, yy, 0.0), (rx, yy, 1.10), 0.026, 0.026, segs=8, mat="ind_charcoal_frame", bucket="fine")
                self.box_c(rx, yy, 0.02, 0.10, 0.10, 0.04, "ind_charcoal_frame", bucket="fine")
        for yy, en in ((0.05, rail_b), (length - 0.05, rail_f)):
            if not en:
                continue
            self.box(-hw + 0.05, yy - 0.025, 0.0, hw - 0.05, yy + 0.025, 0.15, "ind_hazard_yellow", bucket="frame")
            self.cylinder((-hw + 0.05, yy, 1.08), (hw - 0.05, yy, 1.08), 0.028, 0.028, segs=10, mat="ind_metal_bright", bucket="fine")
            self.cylinder((-hw + 0.05, yy, 0.58), (hw - 0.05, yy, 0.58), 0.020, 0.020, segs=8, mat="ind_metal_bright", bucket="fine")

    def industrial_staircase(
        self,
        width: float,
        rise: float,
        run: float,
        steps: int,
        rail_l: bool = True,
        rail_r: bool = True,
        collide: bool = True,
    ) -> None:
        """Grated non-slip industrial steel stairs ascending along +Y from (0,0,0) to (0,run,rise)."""
        dz = rise / steps
        dy = run / steps
        hw = width * 0.5
        # Perforated grating treads + yellow safety nosings
        for i in range(steps):
            y0 = i * dy
            y1 = y0 + dy + 0.03
            zt = (i + 1) * dz
            self.box(-hw + 0.08, y0, zt - 0.06, hw - 0.08, y1, zt, "loc_trim_arch", bucket="plate", trim_band=6)
            self.box(-hw + 0.08, y0 - 0.01, zt - 0.02, hw - 0.08, y0 + 0.035, zt + 0.005, "ind_hazard_yellow", bucket="fine")
        # Side steel stringer beams
        for side in (-1.0, 1.0):
            sx0 = side * hw - (0.10 if side > 0 else 0.0)
            sx1 = sx0 + 0.10
            self.prism_yz([(0.0, 0.0), (0.28, 0.0), (run, rise - 0.24), (run, rise), (0.0, 0.24)], sx0, sx1, "ind_charcoal_frame", bucket="chunky")
        # Tubular handrails & stanchions
        for side, en in ((-1.0, rail_l), (1.0, rail_r)):
            if not en:
                continue
            rx = side * (hw - 0.04)
            self.cylinder((rx, 0.0, 1.04), (rx, run, rise + 1.04), 0.028, 0.028, segs=10, mat="ind_metal_bright", bucket="fine")
            self.cylinder((rx, 0.0, 0.56), (rx, run, rise + 0.56), 0.020, 0.020, segs=8, mat="ind_metal_bright", bucket="fine")
            posts = max(2, int(run / 1.4) + 1)
            for p in range(posts):
                t = p / (posts - 1)
                self.cylinder((rx, t * run, t * rise), (rx, t * run, t * rise + 1.06), 0.026, 0.026, segs=8, mat="ind_charcoal_frame", bucket="fine")
        if collide:
            self.add_collider_prism_yz([(0.0, 0.0), (run, 0.0), (run, rise), (0.0, dz)], -hw, hw, tag="stairs")

    def hazard_trim_strip(
        self,
        x0: float,
        y0: float,
        z0: float,
        x1: float,
        y1: float,
        z1: float,
        white_stripes: bool = False,
        tile_len: float = 3.6,
    ) -> None:
        """Crisp non-stretched hazard stripe band using loc_trim_arch band 0 (splits long runs cleanly)."""
        tu = (0.52, 0.98) if white_stripes else (0.01, 0.48)
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        if dx >= dy and dx > tile_len * 1.25:
            n = max(2, int(round(dx / tile_len)))
            for i in range(n):
                xa = x0 + (x1 - x0) * (i / n)
                xb = x0 + (x1 - x0) * ((i + 1) / n)
                self.box(xa, y0, z0, xb, y1, z1, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=tu)
        elif dy > dx and dy > tile_len * 1.25:
            n = max(2, int(round(dy / tile_len)))
            for i in range(n):
                ya = y0 + (y1 - y0) * (i / n)
                yb = y0 + (y1 - y0) * ((i + 1) / n)
                self.box(x0, ya, z0, x1, yb, z1, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=tu)
        else:
            self.box(x0, y0, z0, x1, y1, z1, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=tu)

    def bolted_stencil_placard(
        self,
        digits: str,
        cx: float,
        cy: float,
        cz: float,
        yaw_deg: float = 0.0,
        h: float = 1.15,
    ) -> None:
        """Crisp bolted steel placard frame with flush bevelled stenciled numerals facing -Y."""
        self.push_tf((cx, cy, cz), (0.0, 0.0, yaw_deg))
        pw = h * 0.65 * len(digits) + 0.36
        ph = h + 0.36
        # Chamfered dark backing plate + corner bolt rivets
        self.box(-pw * 0.5, -0.02, -ph * 0.5, pw * 0.5, 0.04, ph * 0.5, "ind_charcoal_frame", bucket="frame")
        for sx in (-pw * 0.44, pw * 0.44):
            for sz in (-ph * 0.42, ph * 0.42):
                self.cylinder((sx, -0.02, sz), (sx, -0.045, sz), 0.022, 0.022, segs=6, mat="ind_metal_bright", bucket="fine")
        # Thin flush bevelled titanium-white stencil glyphs (0.015m proud, crisp industrial chamfered bars!)
        table = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd"}
        w = h * 0.50
        bar = h * 0.13
        step = w + 0.16
        start_x = -0.5 * (len(digits) - 1) * step
        for idx, ch in enumerate(digits):
            ox = start_x + idx * step
            segs = table.get(ch, "")
            hh, hw = h * 0.5, w * 0.5
            y0, y1 = -0.036, -0.018
            if "a" in segs:
                self.box(ox - hw + 0.03, y0, hh - bar, ox + hw - 0.03, y1, hh, "loc_white_cladding", bucket="fine")
            if "d" in segs:
                self.box(ox - hw + 0.03, y0, -hh, ox + hw - 0.03, y1, -hh + bar, "loc_white_cladding", bucket="fine")
            if "g" in segs:
                self.box(ox - hw + 0.04, y0, -bar * 0.5, ox + hw - 0.04, y1, bar * 0.5, "loc_white_cladding", bucket="fine")
            if "b" in segs:
                self.box(ox + hw - bar, y0, 0.03, ox + hw, y1, hh - 0.03, "loc_white_cladding", bucket="fine")
            if "c" in segs:
                self.box(ox + hw - bar, y0, -hh + 0.03, ox + hw, y1, -0.03, "loc_white_cladding", bucket="fine")
            if "f" in segs:
                self.box(ox - hw, y0, 0.03, ox - hw + bar, y1, hh - 0.03, "loc_white_cladding", bucket="fine")
            if "e" in segs:
                self.box(ox - hw, y0, -hh + 0.03, ox - hw + bar, y1, -0.03, "loc_white_cladding", bucket="fine")
        self.pop_xform()

    def floodlight_mast(self, height: float = 7.2, add_light_meta: bool = True) -> None:
        """High-detail industrial floodlight tower w/ concrete plinth, junction box, rungs & dual caged LED heads."""
        self.chamfer_box(-0.36, -0.36, 0.0, 0.36, 0.36, 0.52, 0.10, "loc_concrete_deck", bucket="chunky")
        self.add_collider_box(-0.36, -0.36, 0.0, 0.36, 0.36, 0.52)
        self.chamfer_box(-0.32, -0.32, 0.50, 0.32, 0.32, 0.68, 0.08, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.01, 0.48))
        # Tapered 12-sided steel mast + base flange + electrical junction cabinet
        self.smooth_cylinder(0.0, 0.0, 0.66, height, 0.12, 0.075, segs=12, mat="ind_charcoal_frame", bucket="frame")
        self.box(-0.18, -0.22, 1.15, 0.18, -0.06, 1.65, "loc_industrial_steel", bucket="fine")
        self.box(-0.12, -0.23, 1.48, 0.02, -0.215, 1.54, "loc_emissive_amber", bucket="raw")
        # Maintenance climbing pegs up side of mast
        for k in range(10):
            pz = 1.9 + k * 0.46
            sgn = 1.0 if k % 2 == 0 else -1.0
            self.cylinder((0.0, 0.0, pz), (sgn * 0.24, 0.0, pz), 0.014, 0.014, segs=6, mat="ind_metal_bright", bucket="fine")
        # Top cross-arm + twin tilted finned LED floodlight housings w/ protective visors
        self.box(-0.82, -0.06, height - 0.16, 0.82, 0.12, height - 0.02, "ind_charcoal_frame", bucket="frame")
        for sx in (-0.48, 0.48):
            self.push_tf((sx, 0.16, height - 0.06), (-26.0, 0.0, 0.0))
            self.chamfer_box(-0.26, -0.14, -0.16, 0.26, 0.10, 0.16, 0.04, "ind_charcoal_frame", bucket="frame")
            # Rear cooling fins
            for fx in (-0.18, -0.09, 0.0, 0.09, 0.18):
                self.box(fx - 0.012, -0.20, -0.13, fx + 0.012, -0.13, 0.13, "loc_industrial_steel", bucket="fine")
            # Top glare hood + glowing LED lens
            self.box(-0.26, 0.06, 0.13, 0.26, 0.24, 0.17, "ind_charcoal_frame", bucket="fine")
            self.box(-0.21, 0.09, -0.11, 0.21, 0.12, 0.11, "loc_emissive_warm", bucket="raw")
            self.pop_xform()
        if add_light_meta:
            self.add_light((0.0, 0.45, height - 0.2), (1.0, 0.94, 0.84), 8500.0, radius=18.0, kind="floodlight")

    def iso_shipping_container(
        self,
        length: float,
        width: float,
        height: float,
        mat_body: str = "ind_ochre_cargo",
        stencil_u: tuple[float, float] = (0.50, 0.68),
        collide: bool = True,
    ) -> None:
        """High-detail corrugated ISO shipping container w/ corner twist-locks, ribs, door cams & stencils."""
        hl, hw = length * 0.5, width * 0.5
        # Main inner structural box recessed slightly behind corner rails & corrugation ribs
        self.box(-hl + 0.10, -hw + 0.08, 0.14, hl - 0.10, hw - 0.08, height - 0.10, mat_body, bucket="plate")
        if collide:
            self.add_collider_box(-hl, -hw, 0.0, hl, hw, height)
        # Heavy steel perimeter rails (top & bottom) + forklift pockets in lower side sills
        for sy in (-1.0, 1.0):
            y0, y1 = (sy * (hw - 0.14), sy * hw)
            ya, yb = min(y0, y1), max(y0, y1)
            self.box(-hl, ya, 0.0, hl, yb, 0.18, "ind_charcoal_frame", bucket="frame")
            self.box(-hl, ya, height - 0.16, hl, yb, height, "ind_charcoal_frame", bucket="frame")
            # Recessed forklift tine slots
            for fx in (-0.95, 0.95):
                self.box(fx - 0.22, ya - 0.01, 0.03, fx + 0.22, yb + 0.01, 0.13, "ind_asphalt_trench", bucket="fine")
        for sx in (-1.0, 1.0):
            x0, x1 = (sx * (hl - 0.14), sx * hl)
            xa, xb = min(x0, x1), max(x0, x1)
            self.box(xa, -hw, 0.0, xb, hw, 0.18, "ind_charcoal_frame", bucket="frame")
            self.box(xa, -hw, height - 0.16, xb, hw, height, "ind_charcoal_frame", bucket="frame")
            for sy in (-1.0, 1.0):
                ya = min(sy * (hw - 0.16), sy * hw)
                yb = max(sy * (hw - 0.16), sy * hw)
                # Vertical corner posts + chamfered ISO twist-lock corner castings
                self.box(xa, ya, 0.18, xb, yb, height - 0.16, "ind_charcoal_frame", bucket="frame")
                for cz in (0.10, height - 0.10):
                    self.chamfer_box(xa - 0.02, ya - 0.02, cz - 0.11, xb + 0.02, yb + 0.02, cz + 0.11, 0.03, "ind_metal_bright", bucket="fine")
        # Deep trapezoidal corrugated vertical side ribs & roof ribs!
        n_ribs = max(7, int(length / 0.36))
        for i in range(1, n_ribs):
            rx = -hl + 0.20 + (length - 0.40) * (i / n_ribs)
            for sy in (-1.0, 1.0):
                y_in = sy * (hw - 0.09)
                y_out = sy * (hw - 0.015)
                self.box(rx - 0.065, min(y_in, y_out), 0.22, rx + 0.065, max(y_in, y_out), height - 0.20, mat_body, bucket="frame")
            # Roof transverse corrugation rib
            self.box(rx - 0.065, -hw + 0.20, height - 0.11, rx + 0.065, hw - 0.20, height - 0.03, mat_body, bucket="frame")
        # Recessed end double doors with twin galvanized vertical cam-lock rods + handles
        for sx in (-1.0, 1.0):
            xe = sx * (hl - 0.02)
            self.box(min(xe, sx * (hl - 0.10)), -0.025, 0.20, max(xe, sx * (hl - 0.10)), 0.025, height - 0.18, "ind_charcoal_frame", bucket="fine")
            for ry in (-0.58, -0.22, 0.22, 0.58):
                self.cylinder((sx * (hl + 0.015), ry, 0.22), (sx * (hl + 0.015), ry, height - 0.20), 0.020, 0.020, segs=8, mat="ind_metal_bright", bucket="fine")
                # Cam keeper brackets top & bottom + handle bar
                self.box_c(sx * (hl + 0.015), ry, 0.30, 0.06, 0.07, 0.06, "ind_charcoal_frame", bucket="fine")
                self.box_c(sx * (hl + 0.015), ry, height - 0.28, 0.06, 0.07, 0.06, "ind_charcoal_frame", bucket="fine")
                self.box_c(sx * (hl + 0.03), ry + 0.08, 1.05, 0.04, 0.18, 0.04, "ind_hazard_yellow", bucket="fine")
        # Side industrial stencil nameplate (trim_band=8: CAUTION / CONCORD)
        for sy in (-1.0, 1.0):
            y_p = sy * (hw + 0.008)
            self.box(-0.95, min(y_p, sy * (hw - 0.02)), height * 0.56, 0.95, max(y_p, sy * (hw - 0.02)), height * 0.78,
                     "loc_trim_arch", bucket="fine", trim_band=8, trim_u=stencil_u)

    # ---- High-Detail Interior Props (Walkable Ops Control Hall) ----
    def ergonomic_chair(self, cx: float, cy: float, z0: float, yaw_deg: float = 0.0) -> None:
        """Sculpted AAA contoured ergonomic operator chair (5-star caster base, armrests, multi-piece lumbar/headrest)."""
        self.push_tf((cx, cy, z0), (0.0, 0.0, yaw_deg))
        # 1. Central hub + 5-star curved alloy spider base w/ twin-wheel caster housings
        self.smooth_cylinder(0.0, 0.0, 0.08, 0.17, 0.058, 0.050, segs=14, mat="ind_charcoal_frame", bucket="fine")
        for k in range(5):
            a = k * 2.0 * math.pi / 5.0 + 0.31
            ca, sa = math.cos(a), math.sin(a)
            tip = Vector((ca * 0.33, sa * 0.33, 0.075))
            self.cylinder((ca * 0.04, sa * 0.04, 0.135), tip, 0.024, 0.018, segs=8, mat="ind_charcoal_frame", bucket="fine")
            # Caster wheel fork + dual dark wheels
            self.cylinder((tip.x, tip.y, 0.032), (tip.x, tip.y, 0.082), 0.022, 0.020, segs=8, mat="ind_metal_bright", bucket="fine")
            self.cylinder((tip.x - sa * 0.025, tip.y + ca * 0.025, 0.032),
                          (tip.x + sa * 0.025, tip.y - ca * 0.025, 0.032), 0.032, 0.032, segs=10, mat="ind_charcoal_frame", bucket="fine")
        # 2. Telescopic chrome pneumatic cylinder + under-seat tilt mechanism + lever
        self.smooth_cylinder(0.0, 0.0, 0.16, 0.44, 0.032, 0.028, segs=14, mat="ind_metal_bright", bucket="fine")
        self.chamfer_box(-0.14, -0.12, 0.42, 0.14, 0.12, 0.49, 0.03, "ind_charcoal_frame", bucket="fine")
        self.cylinder((0.0, -0.10, 0.45), (0.04, -0.26, 0.43), 0.009, 0.009, segs=6, mat="ind_metal_bright", bucket="fine")
        self.box_c(0.04, -0.27, 0.43, 0.07, 0.04, 0.018, "ind_forge_copper", bucket="fine")
        # 3. Contoured chamfered seat pan w/ waterfall front edge & raised side bolsters (facing +X)
        self.prism_xz([
            (-0.24, 0.49), (0.20, 0.49), (0.28, 0.51), (0.27, 0.55),
            (0.18, 0.57), (-0.23, 0.56),
        ], -0.24, 0.24, "ind_upholstery_dark", bucket="frame")
        # Under-seat sculpted aerospace white shell shroud
        self.chamfer_box(-0.25, -0.25, 0.47, 0.24, 0.25, 0.51, 0.06, "ind_titanium_warm", bucket="fine")
        # Raised contoured thigh side bolsters
        for sy in (-1.0, 1.0):
            ya, yb = min(sy * 0.17, sy * 0.26), max(sy * 0.17, sy * 0.26)
            self.prism_xz([(-0.22, 0.54), (0.22, 0.54), (0.20, 0.61), (-0.20, 0.62)], ya, yb, "ind_upholstery_dark", bucket="fine")
        # 4. Cantilevered T-armrests w/ sculpted dark elbow pads
        for sy in (-1.0, 1.0):
            self.cylinder((-0.02, sy * 0.18, 0.47), (-0.02, sy * 0.29, 0.50), 0.018, 0.018, segs=8, mat="ind_charcoal_frame", bucket="fine")
            self.cylinder((-0.02, sy * 0.29, 0.50), (0.00, sy * 0.29, 0.72), 0.020, 0.016, segs=8, mat="ind_charcoal_frame", bucket="fine")
            self.chamfer_box(-0.14, sy * 0.29 - 0.045, 0.71, 0.16, sy * 0.29 + 0.045, 0.755, 0.025, "ind_upholstery_dark", bucket="fine")
        # 5. Articulated rear spine bracket + contoured multi-piece lumbar/thoracic backrest + headrest
        self.prism_xz([
            (-0.18, 0.47), (-0.26, 0.48), (-0.31, 0.68), (-0.34, 1.06),
            (-0.29, 1.08), (-0.25, 0.68), (-0.18, 0.51),
        ], -0.075, 0.075, "ind_charcoal_frame", bucket="frame")
        # Lower sculpted lumbar pad (angled slightly backward)
        self.prism_xz([
            (-0.28, 0.62), (-0.20, 0.62), (-0.18, 0.78), (-0.27, 0.80),
        ], -0.22, 0.22, "ind_upholstery_dark", bucket="frame")
        # Upper contoured thoracic backrest w/ white aerospace shell backplate & side wing bolsters
        self.prism_xz([
            (-0.30, 0.80), (-0.22, 0.80), (-0.26, 1.12), (-0.33, 1.12),
        ], -0.23, 0.23, "ind_upholstery_dark", bucket="frame")
        self.prism_xz([
            (-0.33, 0.78), (-0.29, 0.78), (-0.33, 1.13), (-0.36, 1.12),
        ], -0.20, 0.20, "ind_titanium_warm", bucket="fine")
        for sy in (-1.0, 1.0):
            ya, yb = min(sy * 0.19, sy * 0.26), max(sy * 0.19, sy * 0.26)
            self.prism_xz([(-0.29, 0.82), (-0.19, 0.84), (-0.22, 1.08), (-0.31, 1.08)], ya, yb, "ind_upholstery_dark", bucket="fine")
        # Curved padded headrest w/ signature forge-copper emblem trim
        self.cylinder((-0.30, -0.06, 1.10), (-0.29, -0.06, 1.18), 0.012, 0.012, segs=6, mat="ind_metal_bright", bucket="fine")
        self.cylinder((-0.30,  0.06, 1.10), (-0.29,  0.06, 1.18), 0.012, 0.012, segs=6, mat="ind_metal_bright", bucket="fine")
        self.chamfer_box(-0.33, -0.16, 1.16, -0.23, 0.16, 1.31, 0.035, "ind_upholstery_dark", bucket="fine")
        self.box(-0.34, -0.11, 1.21, -0.32, 0.11, 1.26, "ind_forge_copper", bucket="fine")
        self.pop_xform()

    def telemetry_monitor_detailed(
        self,
        width: float = 1.10,
        height: float = 0.56,
        primary: str = "loc_emissive_cyan",
        accent: str = "loc_emissive_amber",
    ) -> None:
        """Thin-bezel bevelled tactical monitor w/ VESA arm, side vents & crisp multi-bar telemetry (faces -X)."""
        hw, hh = width * 0.5, height * 0.5
        # Chamfered dark metallic bezel + rear electronics housing + VESA mount post
        self.chamfer_box(-0.04, -hw, -hh, 0.03, hw, hh, 0.025, "ind_charcoal_frame", bucket="fine")
        self.chamfer_box(0.03, -hw * 0.72, -hh * 0.72, 0.08, hw * 0.72, hh * 0.72, 0.02, "loc_industrial_steel", bucket="fine")
        # Glossy dark glass screen plane
        self.box(-0.044, -hw + 0.04, -hh + 0.04, -0.036, hw - 0.04, hh - 0.04, "ind_screen_dark", bucket="raw")
        # Header telemetry bar
        self.box(-0.049, -hw + 0.08, hh - 0.10, -0.044, hw - 0.08, hh - 0.065, primary, bucket="raw")
        # Left vertical bar graph
        for i, bh in enumerate((0.14, 0.24, 0.18, 0.28, 0.12, 0.20)):
            by = -hw + 0.14 + i * 0.085
            self.box(-0.049, by - 0.022, -hh + 0.08, -0.044, by + 0.022, -hh + 0.08 + bh, accent if i == 3 else primary, bucket="raw")
        # Right waveform / reactor readout tiles
        self.box(-0.049, 0.08, 0.02, -0.044, hw - 0.09, hh - 0.13, accent, bucket="raw")
        for rz in (-0.05, -0.12, -0.19):
            self.box(-0.049, 0.08, rz - 0.016, -0.044, hw - 0.14, rz + 0.016, primary, bucket="raw")
        # Small corner status LEDs on lower bezel
        for dy, em in ((-hw + 0.08, "loc_emissive_cyan"), (-hw + 0.14, "loc_emissive_amber")):
            self.box(-0.046, dy - 0.014, -hh + 0.012, -0.038, dy + 0.014, -hh + 0.028, em, bucket="raw")

    def wrap_console_bank(
        self,
        cx: float,
        cy: float,
        z0: float,
        length: float,
        n_stations: int = 3,
        yaw_deg: float = 0.0,
    ) -> None:
        """Multi-station bevelled command desk w/ recessed keyboard wells, throttle pods, VESA monitor rail & cable duct."""
        self.push_tf((cx, cy, z0), (0.0, 0.0, yaw_deg))
        hl = length * 0.5
        # Sloped structural steel pedestals along stations
        for i in range(n_stations + 1):
            py = -hl + length * (i / n_stations)
            self.prism_xz([(-0.46, 0.0), (0.46, 0.0), (0.48, 0.78), (-0.28, 0.78)], py - 0.10, py + 0.10, "ind_charcoal_frame", bucket="frame")
        # Recessed louvered under-desk equipment bay + armored floor cable conduit
        self.box(0.06, -hl + 0.10, 0.08, 0.44, hl - 0.10, 0.74, "loc_trim_arch", bucket="frame", trim_band=1)
        self.box(0.32, -hl, 0.0, 0.48, hl, 0.08, "ind_charcoal_frame", bucket="fine")
        # Ergonomic bevelled white-titanium worktop w/ angled operator wrist bolster
        self.prism_xz([
            (-0.54, 0.76), (0.50, 0.76), (0.50, 0.90), (-0.16, 0.88), (-0.54, 0.82),
        ], -hl - 0.04, hl + 0.04, "ind_titanium_warm", bucket="plate")
        # Rear VESA horizontal mounting rail + vertical support posts
        self.cylinder((0.36, -hl + 0.12, 1.24), (0.36, hl - 0.12, 1.24), 0.028, 0.028, segs=10, mat="ind_metal_bright", bucket="fine")
        for i in range(n_stations + 1):
            py = -hl + 0.18 + (length - 0.36) * (i / n_stations)
            self.cylinder((0.36, py, 0.88), (0.36, py, 1.30), 0.032, 0.032, segs=10, mat="ind_charcoal_frame", bucket="fine")
        # Per-station tactile keyboard well, backlit switch panel, control stick & angled monitor!
        for i in range(n_stations):
            sy = -hl + length * ((i + 0.5) / n_stations)
            # Recessed dark tactile keyboard deck
            self.box(-0.40, sy - 0.42, 0.84, -0.06, sy + 0.24, 0.88, "ind_charcoal_frame", bucket="fine")
            for kr in range(4):
                kx = -0.35 + kr * 0.065
                self.box(kx, sy - 0.36, 0.875, kx + 0.042, sy + 0.18, 0.892, "loc_industrial_steel", bucket="fine")
            # Backlit status strip + right-hand trackball/throttle module
            self.box(-0.09, sy - 0.36, 0.882, -0.05, sy + 0.18, 0.895, "loc_emissive_cyan" if i % 2 == 0 else "loc_emissive_amber", bucket="raw")
            self.chamfer_box(-0.34, sy + 0.30, 0.85, -0.10, sy + 0.48, 0.91, 0.02, "ind_charcoal_frame", bucket="fine")
            self.cylinder((-0.22, sy + 0.39, 0.90), (-0.22, sy + 0.39, 0.97), 0.022, 0.032, segs=10, mat="ind_forge_copper", bucket="fine")
            # Articulated VESA monitor angled toward operator (-X)
            self.push_tf((0.26, sy, 1.24), (0.0, -12.0, 0.0))
            self.telemetry_monitor_detailed(
                width=min(1.24, (length / n_stations) - 0.22),
                height=0.58,
                primary="loc_emissive_cyan" if i % 2 == 0 else "loc_emissive_amber",
                accent="loc_emissive_amber" if i % 2 == 0 else "loc_emissive_cyan",
            )
            self.pop_xform()
        self.add_collider_box(-0.54, -hl, 0.0, 0.50, hl, 1.56)
        self.pop_xform()

    def holomap_projector_table(self, cx: float, cy: float, z0: float) -> None:
        """Hero central holographic tactical refinery projector w/ optical emitter lenses & intricate 3D holo."""
        self.push_tf((cx, cy, z0))
        # Stepped heavy octagonal titanium & gunmetal pedestal w/ side louvers & under-glow
        self.battered_oct_plinth(0.0, 0.0, 0.0, 0.14, 2.75, 1.95, 2.55, 1.75, 0.34, 0.30, "ind_charcoal_frame", bucket="chunky")
        self.box(-1.12, -0.76, 0.02, 1.12, 0.76, 0.06, "loc_emissive_cyan", bucket="raw")
        self.battered_oct_plinth(0.0, 0.0, 0.14, 0.76, 2.38, 1.62, 2.52, 1.74, 0.28, 0.30, "ind_slate_armor", bucket="plate")
        # Side cooling louvers & corner armored bumper ribs
        for sy in (-0.84, 0.84):
            self.box(-0.78, sy - 0.03, 0.24, 0.78, sy + 0.03, 0.64, "loc_trim_arch", bucket="frame", trim_band=1)
        for sx in (-1.22, 1.22):
            self.box(sx - 0.04, -0.45, 0.24, sx + 0.04, 0.45, 0.64, "loc_trim_arch", bucket="frame", trim_band=1)
        # Sculpted angled upper control rim w/ recessed operator touch panels
        self.battered_oct_plinth(0.0, 0.0, 0.76, 0.94, 2.66, 1.88, 2.86, 2.06, 0.34, 0.36, "ind_titanium_warm", bucket="plate")
        self.battered_oct_plinth(0.0, 0.0, 0.92, 0.96, 2.62, 1.82, 2.56, 1.76, 0.30, 0.28, "ind_charcoal_frame", bucket="frame")
        for sx in (-0.75, 0.0, 0.75):
            for sy in (-0.92, 0.92):
                self.box(sx - 0.22, sy - 0.05, 0.93, sx + 0.22, sy + 0.05, 0.96, "loc_emissive_cyan", bucket="raw")
        # Recessed dark optical emitter deck + 8 radial brass/titanium optical projector lens turrets
        self.box(-1.12, -0.72, 0.91, 1.12, 0.72, 0.945, "ind_screen_dark", bucket="raw")
        for k in range(8):
            a = 2.0 * math.pi * k / 8.0
            lx, ly = math.cos(a) * 0.92, math.sin(a) * 0.58
            self.cylinder((lx, ly, 0.94), (lx * 0.86, ly * 0.86, 1.01), 0.055, 0.038, segs=12, mat="ind_metal_bright", bucket="fine")
            self.cylinder((lx * 0.86, ly * 0.86, 1.005), (lx * 0.83, ly * 0.83, 1.02), 0.030, 0.026, segs=10, mat="loc_emissive_cyan", bucket="raw")
        # Etched tactical holographic grid lines
        for gx in (-0.90, -0.60, -0.30, 0.0, 0.30, 0.60, 0.90):
            self.box(gx - 0.008, -0.66, 0.952, gx + 0.008, 0.66, 0.960, "ind_holo_cyan", bucket="raw")
        for gy in (-0.50, -0.25, 0.0, 0.25, 0.50):
            self.box(-1.04, gy - 0.008, 0.952, 1.04, gy + 0.008, 0.960, "ind_holo_cyan", bucket="raw")
        # Intricate 3D Holographic Refinery Miniature (terrain contours, 3 mini lattice derricks, domes & pad!)
        self.smooth_ring(0.0, 0.0, 0.97, 0.99, 0.44, 0.46, segs=32, mat="ind_holo_cyan", bucket="raw")
        self.smooth_ring(0.0, 0.0, 1.03, 1.05, 0.28, 0.30, segs=28, mat="ind_holo_cyan", bucket="raw")
        # 3 miniature hologram derrick spires w/ amber molten cores
        for hx, hy in ((0.42, -0.28), (0.42, 0.04), (0.42, 0.36)):
            self.smooth_cylinder(hx, hy, 0.97, 1.02, 0.065, 0.055, segs=12, mat="loc_emissive_amber", bucket="raw", cyl_uv=False)
            self.smooth_cylinder(hx, hy, 1.02, 1.44, 0.028, 0.016, segs=10, mat="ind_holo_cyan", bucket="raw", cyl_uv=False)
            for dx, dy in ((-0.045, -0.045), (0.045, -0.045), (0.045, 0.045), (-0.045, 0.045)):
                self.cylinder((hx + dx, hy + dy, 0.98), (hx + dx * 0.55, hy + dy * 0.55, 1.48), 0.006, 0.006, segs=6, mat="ind_holo_cyan", bucket="raw")
        # Miniature holographic pressure domes + landing pad ring
        for dx, dy in ((-0.26, 0.16), (-0.22, 0.42)):
            self.smooth_cylinder(dx, dy, 0.97, 1.12, 0.11, 0.11, segs=18, mat="ind_holo_cyan", bucket="raw", cyl_uv=False)
            self.smooth_dome(dx, dy, 1.12, 0.11, 0.055, segs=18, rings=4, mat="ind_holo_cyan", bucket="raw")
        self.smooth_ring(-0.74, 0.18, 0.98, 1.00, 0.14, 0.19, segs=24, mat="loc_emissive_amber", bucket="raw")
        # Elevated hovering holographic telemetry ring arc
        self.smooth_ring(0.10, 0.04, 1.54, 1.56, 0.52, 0.54, segs=32, mat="ind_holo_cyan", bucket="raw")
        self.add_light((0.0, 0.0, 1.40), (0.10, 0.82, 1.0), 1400.0, radius=5.0, kind="holomap")
        self.pop_xform()

    def server_rack_cabinet(self, cx: float, cy: float, z0: float, yaw_deg: float = 0.0) -> None:
        """High-detail vented server cabinet w/ blade sleds, LED arrays & overhead wire-tray riser (faces -Y)."""
        self.push_tf((cx, cy, z0), (0.0, 0.0, yaw_deg))
        # Heavy chamfered dark frame cabinet (1.06m W x 0.84m D x 2.48m H)
        self.chamfer_box(-0.53, -0.42, 0.0, 0.53, 0.42, 2.48, 0.05, "ind_charcoal_frame", bucket="plate")
        self.box(-0.54, -0.44, 0.0, 0.54, 0.44, 0.14, "loc_industrial_steel", bucket="frame")
        self.box(-0.54, -0.44, 2.38, 0.54, 0.44, 2.50, "loc_industrial_steel", bucket="frame")
        # Recessed front dark bay + 6 individual blade server sleds w/ pull handles & vented louvers
        self.box(-0.44, -0.43, 0.16, 0.44, -0.36, 2.34, "ind_asphalt_trench", bucket="raw")
        for i in range(6):
            sz0 = 0.22 + i * 0.345
            sz1 = sz0 + 0.29
            self.box(-0.41, -0.44, sz0, 0.41, -0.37, sz1, "loc_industrial_steel", bucket="fine")
            # Louver vent grille across center of blade sled
            self.box(-0.28, -0.452, sz0 + 0.05, 0.24, -0.435, sz1 - 0.05, "loc_trim_arch", bucket="fine", trim_band=1)
            # Pull latch handles left & right
            for hx in (-0.36, 0.36):
                self.box(hx - 0.02, -0.48, sz0 + 0.06, hx + 0.02, -0.43, sz1 - 0.06, "ind_metal_bright", bucket="fine")
            # Crisp multi-LED status cluster (cyan/amber micro-dots)
            for li in range(3):
                lz = sz0 + 0.07 + li * 0.07
                emat = "loc_emissive_amber" if (i + li) % 4 == 0 else "loc_emissive_cyan"
                self.box(0.27, -0.458, lz - 0.014, 0.32, -0.438, lz + 0.014, emat, bucket="raw")
        # Top overhead wire-tray cable conduit rising cleanly into ceiling truss (Z = 2.48 -> 3.20 m)
        self.box(-0.24, -0.14, 2.48, 0.24, 0.14, 3.20, "ind_charcoal_frame", bucket="frame")
        for cx_c in (-0.12, 0.0, 0.12):
            self.cylinder((cx_c, -0.16, 2.48), (cx_c, -0.16, 3.18), 0.024, 0.024, segs=8, mat="ind_forge_copper" if cx_c == 0 else "ind_pipe_rust", bucket="fine")
        self.add_collider_box(-0.54, -0.46, 0.0, 0.54, 0.44, 2.50)
        self.pop_xform()

    # ---- Upgraded UV Projection (Box + Exact Trim Bands + Seamless 360-deg Cylindrical!) ----
    def _project_uvs(self, mesh):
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

            if 0 <= tb < len(bands):
                v0, v1 = bands[tb]["v_blender_safe"]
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
            elif cr > 1e-4 and az < 0.94:
                # Seamless 360-degree per-face unwrapped cylindrical UV projection!
                cx = f[cx_layer]
                cy = f[cy_layer]
                fc = f.calc_center_median()
                a0 = math.atan2(fc.y - cy, fc.x - cx)
                for l in f.loops:
                    c = l.vert.co
                    a = math.atan2(c.y - cy, c.x - cx)
                    da = math.atan2(math.sin(a - a0), math.cos(a - a0))
                    l[uv_layer].uv = ((a0 + da) * cr, c.z)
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
        """Applies per-bucket bevels, weighted normals, UVs, Wear colors, and returns (vis_obj, col_obj, meta)."""
        bucket_objs = []
        for kind, bm in sorted(self.buckets.items()):
            if len(bm.verts) == 0:
                bm.free()
                continue
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            mesh = bpy.data.meshes.new(f"{self.name}_{kind}")
            bm.to_mesh(mesh)
            bm.free()
            for slot in IND_SLOT_NAMES:
                mesh.materials.append(ensure_ind_material(slot, load_textures=load_textures))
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
            raise RuntimeError(f"IndKitBuilder '{self.name}' produced zero geometry")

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

        # Build clean collision object
        cbm = bmesh.new()
        for col in self.colliders:
            cverts = [cbm.verts.new(Vector(p)) for p in col["pts"]]
            for fidx in col["faces"]:
                try:
                    cbm.faces.new([cverts[i] for i in fidx])
                except ValueError:
                    pass
        if len(cbm.verts) == 0:
            # Fallback bounding box collider
            bb = [Vector(c) for c in obj.bound_box]
            lo = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
            hi = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
            pts = [
                (lo.x, lo.y, lo.z), (hi.x, lo.y, lo.z), (hi.x, hi.y, lo.z), (lo.x, hi.y, lo.z),
                (lo.x, lo.y, hi.z), (hi.x, lo.y, hi.z), (hi.x, hi.y, hi.z), (lo.x, hi.y, hi.z),
            ]
            cverts = [cbm.verts.new(Vector(p)) for p in pts]
            for fidx in BOX_FACES:
                cbm.faces.new([cverts[i] for i in fidx])
        bmesh.ops.recalc_face_normals(cbm, faces=cbm.faces)
        cmesh = bpy.data.meshes.new(f"{self.name}_c")
        cbm.to_mesh(cmesh)
        cbm.free()
        cmesh.calc_loop_triangles()
        col_obj = bpy.data.objects.new(f"{self.name}_c", cmesh)
        bpy.context.scene.collection.objects.link(col_obj)

        bb = [Vector(c) for c in obj.bound_box]
        bmin = [round(min(v[i] for v in bb), 3) for i in range(3)]
        bmax = [round(max(v[i] for v in bb), 3) for i in range(3)]
        dims = [round(bmax[i] - bmin[i], 3) for i in range(3)]
        meta = {
            "name": self.name,
            "glb": f"{self.name}.glb",
            "collision_glb": f"{self.name}_c.glb",
            "dimensions": dims,
            "bounds": {"min": bmin, "max": bmax},
            "triangles": len(obj.data.loop_triangles),
            "collision_triangles": len(cmesh.loop_triangles),
            "materials": [m.name for m in obj.data.materials if m is not None],
            "composed_atomic_parts": dict(self.composed_atomic),
            "sockets": self.sockets,
            "walk_net": self.walk_net,
            "interior_bounds": self.interior_bounds,
            "lights": self.lights,
        }
        return obj, col_obj, meta


# ===========================================================================
# TIER-2 HIGH-DETAIL INDUSTRIAL MODULE BUILDERS
# ===========================================================================

def build_derrick_tower(kb: IndKitBuilder) -> None:
    """Hero Thermal-Smelter Extraction Derrick (~13.4 x 13.4 x 35.5 m, ~30k-42k tris).

    Features:
      - Battered octagonal 2K-textured concrete plinth w/ buttress fins & hazard curbs
      - 36-segment molten crucible well w/ 6 sculpted chamfered heat-shield petals,
        copper cooling fins, glowing thermal radiator louvers & slag drainage chute
      - True flanged steel I-beam A-frame portal legs w/ bolted anchor shoes & hydraulic pistons
      - Armored titanium-ceramic capacitor/counterweight cowlings w/ recessed maintenance hatches,
        louver banks, crisp trim-band hazard markings & 32-seg flanking exhaust stacks
      - Mid-level perforated grated maintenance deck (Z=11.4m) w/ heavy cable winch drum
      - Soaring 36-seg smooth weathered forge-copper thermal column w/ bolted titanium flange collars,
        gusseted 4-corner steel lattice spire, caged service ladders, articulated jib crane & beacon!
    """
    # 1. Heavy Battered Concrete Containment Plinth (-2.0 to +0.96 m)
    kb.battered_oct_plinth(0.0, 0.0, -2.0, 0.86, 13.4, 13.4, 12.4, 12.4, 1.9, 1.65, "loc_concrete_deck", bucket="chunky")
    kb.battered_oct_plinth(0.0, 0.0, 0.86, 0.98, 11.6, 11.6, 11.4, 11.4, 1.55, 1.50, "ind_concrete_dark", bucket="plate", collide=False)
    # Concrete perimeter buttress fins & steel bumper curb w/ hazard stripes
    for sgn in (-1.0, 1.0):
        kb.hazard_trim_strip(-3.9, sgn * 5.75 - 0.14, 0.84, 3.9, sgn * 5.75 + 0.14, 0.99, white_stripes=False)
        kb.hazard_trim_strip(sgn * 5.75 - 0.14, -3.9, 0.84, sgn * 5.75 + 0.14, 3.9, 0.99, white_stripes=False)
        for off in (-2.6, 2.6):
            kb.prism_yz([(sgn * 6.0, 0.78), (sgn * 6.38, 0.56), (sgn * 6.85, -2.0), (sgn * 6.0, -2.0)],
                        off - 0.28, off + 0.28, "loc_concrete_deck", bucket="chunky")

    # 2. High-Detail Molten Core Crucible Well & 6 Sculpted Heat-Shield Petals (centered y = -1.25)
    wy = -1.25
    kb.smooth_ring(0.0, wy, 0.96, 2.38, 2.02, 3.22, segs=36, mat="ind_titanium_warm", bucket="plate")
    kb.smooth_ring(0.0, wy, 2.36, 2.68, 1.94, 2.98, segs=36, mat="ind_charcoal_frame", bucket="frame")
    kb.bolted_flange(0.0, wy, 2.50, 2.85, 3.04, height=0.22, n_bolts=18, segs=36)
    kb.add_collider_box(-3.2, wy - 3.2, 0.96, 3.2, wy + 3.2, 2.68)
    # Deep recessed dark crucible pit & incandescent molten plasma/slag pool
    kb.smooth_cylinder(0.0, wy, 0.96, 1.48, 2.04, 2.04, segs=36, mat="ind_asphalt_trench", bucket="raw", cyl_uv=False)
    kb.smooth_cylinder(0.0, wy, 1.48, 1.70, 1.72, 1.56, segs=36, mat="ind_glow_molten", bucket="raw", cyl_uv=False)
    kb.smooth_ring(0.0, wy, 1.62, 1.98, 1.68, 2.06, segs=36, mat="ind_charcoal_frame", bucket="frame")
    kb.add_light((0.0, wy, 2.55), (1.0, 0.24, 0.02), 18000.0, radius=13.0, kind="molten_core")

    # 6 Sculpted Angled Heat-Shield Petals + Copper Radiator Louvers + Hydraulic Clamp Cylinders
    for i in range(6):
        a = math.radians(i * 60.0 + 30.0)
        kb.push_tf((math.cos(a) * 3.28, wy + math.sin(a) * 3.28, 0.98), (0.0, 0.0, math.degrees(a)))
        # Angled chamfered heat-shield petal housing
        kb.prism_xz([(-0.42, 0.0), (0.58, 0.0), (0.36, 1.85), (-0.18, 2.12), (-0.42, 1.72)], -0.44, 0.44, "ind_charcoal_frame", bucket="plate")
        # Thermal glowing radiator louver strip on inner cheek (trim_band=9!)
        kb.box(0.28, -0.30, 0.36, 0.44, 0.30, 1.48, "loc_trim_arch", bucket="frame", trim_band=9)
        # Copper finned heat-exchanger blades
        for fz in (0.48, 0.78, 1.08, 1.38):
            kb.box(-0.08, -0.48, fz - 0.04, 0.34, 0.48, fz + 0.04, "ind_forge_copper", bucket="fine")
        # Hydraulic tension cylinder clamping petal to plinth
        kb.cylinder((0.52, 0.0, 0.14), (0.28, 0.0, 1.42), 0.075, 0.075, segs=12, mat="ind_metal_bright", bucket="fine")
        kb.cylinder((0.46, 0.0, 0.14), (0.36, 0.0, 0.82), 0.11, 0.11, segs=12, mat="ind_charcoal_frame", bucket="frame")
        kb.pop_xform()

    # Armored Front Slag Drainage Chute w/ Glowing Channel & Skimmer Grate
    kb.box(-0.92, wy - 4.75, 0.98, 0.92, wy - 2.95, 1.56, "ind_charcoal_frame", bucket="chunky")
    kb.box(-0.56, wy - 4.82, 1.48, 0.56, wy - 2.95, 1.58, "ind_glow_molten", bucket="raw")
    for gy in (-3.35, -3.75, -4.15, -4.55):
        kb.box(-0.68, wy + gy - 0.04, 1.56, 0.68, wy + gy + 0.04, 1.63, "ind_charcoal_frame", bucket="fine")

    # 3. True Flanged Steel I-Beam A-Frame Portal Legs + Hydraulic Stabilizers + Armored Side Pods
    for side in (-1.0, 1.0):
        # Forward & aft splayed flanged I-beam legs
        kb.i_beam((side * 4.55, wy - 2.38, 1.00), (side * 1.98, wy + 0.12, 11.35), depth=0.52, flange_w=0.38, web_t=0.10, flange_t=0.08)
        kb.i_beam((side * 4.55, wy + 2.52, 1.00), (side * 1.98, wy + 0.62, 11.35), depth=0.52, flange_w=0.38, web_t=0.10, flange_t=0.08)
        # Bolted steel anchor foot shoes w/ 4 anchor bolts each
        for ay in (wy - 2.38, wy + 2.52):
            kb.chamfer_box(side * 4.55 - 0.72, ay - 0.72, 0.96, side * 4.55 + 0.72, ay + 0.72, 1.72, 0.18, "ind_charcoal_frame", bucket="chunky")
            kb.add_collider_box(side * 4.55 - 0.72, ay - 0.72, 0.96, side * 4.55 + 0.72, ay + 0.72, 1.72)
            for bx in (-0.52, 0.52):
                for by in (-0.52, 0.52):
                    kb.cylinder((side * 4.55 + bx, ay + by, 1.70), (side * 4.55 + bx, ay + by, 1.84), 0.055, 0.055, segs=6, mat="ind_metal_bright", bucket="fine")
        # Side Armored Radiator & Hydraulic Actuator Pod
        kb.push_tf((side * 3.90, wy + 0.35, 0.98))
        kb.battered_oct_plinth(0.0, 0.0, 0.0, 7.65, 1.85, 3.75, 1.42, 2.85, 0.34, 0.28, "ind_titanium_warm", bucket="plate")
        # Recessed louver bay + crisp horizontal 45-deg yellow/black hazard fascia bands on outer cheek
        ox = side * 0.86
        kb.box(min(ox, side * 0.70), -1.25, 1.45, max(ox, side * 0.70), 1.25, 3.15, "loc_trim_arch", bucket="frame", trim_band=1)
        kb.box(min(ox + side * 0.06, ox - side * 0.04), -1.18, 3.35, max(ox + side * 0.06, ox - side * 0.04), 1.18, 4.15,
               "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.01, 0.48))
        kb.box(min(ox + side * 0.04, ox - side * 0.04), -1.12, 4.30, max(ox + side * 0.04, ox - side * 0.04), 1.12, 5.55,
               "ind_slate_armor", bucket="plate")
        kb.box(min(ox + side * 0.06, ox - side * 0.04), -1.18, 5.68, max(ox + side * 0.06, ox - side * 0.04), 1.18, 6.42,
               "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.01, 0.48))
        # Twin articulated hydraulic extraction pistons (chrome piston + outer dark barrel + clevis!)
        for pz0, pz1 in ((6.65, 5.05), (4.65, 3.45)):
            p_a = Vector((0.0, -0.30, pz0))
            p_b = Vector((-side * 2.45, -0.30, pz1))
            p_mid = p_a.lerp(p_b, 0.52)
            kb.cylinder(p_a, p_mid, 0.16, 0.16, segs=16, mat="ind_charcoal_frame", bucket="frame")
            kb.cylinder(p_mid, p_b, 0.095, 0.095, segs=16, mat="ind_metal_bright", bucket="fine")
            kb.cylinder(p_mid - (p_b - p_a).normalized() * 0.08, p_mid + (p_b - p_a).normalized() * 0.08,
                        0.195, 0.195, segs=16, mat="ind_forge_copper", bucket="fine")
        kb.pop_xform()

    # 4. Rear Sculpted Twin Power-Capacitor / Counterweight Towers + Exhaust Stacks (z = 0.98 to 21.5 m)
    for side in (-1.0, 1.0):
        cx, cy = side * 2.38, 3.10
        kb.battered_oct_plinth(cx, cy, 0.98, 11.75, 2.65, 3.95, 2.30, 3.40, 0.38, 0.32, "ind_titanium_warm", bucket="plate")
        kb.battered_oct_plinth(cx, cy + 0.14, 11.75, 14.50, 2.30, 3.40, 1.65, 2.22, 0.30, 0.24, "ind_slate_armor", bucket="plate", collide=False)
        # Bold horizontal white/black hazard trim bands + recessed industrial louver bay on outward face
        ox = cx + side * 1.24
        kb.box(min(ox, ox + side * 0.08), cy - 1.32, 3.10, max(ox, ox + side * 0.08), cy + 1.32, 4.00,
               "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.52, 0.98))
        kb.box(min(ox, ox + side * 0.07), cy - 1.22, 4.25, max(ox, ox + side * 0.07), cy + 1.22, 7.65,
               "loc_trim_arch", bucket="frame", trim_band=1)
        kb.box(min(ox, ox + side * 0.08), cy - 1.32, 7.90, max(ox, ox + side * 0.08), cy + 1.32, 8.80,
               "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.52, 0.98))
        # Recessed louver vent bank & forge-copper busbar radiator fins on front face
        kb.box(cx - 0.80, cy - 1.94, 2.40, cx + 0.80, cy - 1.72, 9.80, "loc_trim_arch", bucket="frame", trim_band=1)
        for k in range(8):
            kb.box(cx - 0.68, cy - 2.02, 2.75 + k * 0.92, cx + 0.68, cy - 1.88, 2.92 + k * 0.92, "ind_forge_copper", bucket="fine")
        # Smooth 32-seg vertical exhaust stack w/ bolted flange collars & glowing thermal louver crown
        sx_e, sy_e = cx * 0.92, cy + 0.86
        kb.smooth_cylinder(sx_e, sy_e, 14.0, 21.2, 0.46, 0.36, segs=32, mat="ind_charcoal_frame", bucket="plate")
        for fz in (15.4, 17.8, 20.2):
            kb.bolted_flange(sx_e, sy_e, fz, 0.36, 0.48, height=0.22, n_bolts=10, segs=24)
        kb.smooth_cylinder(sx_e, sy_e, 20.6, 21.45, 0.54, 0.48, segs=32, mat="ind_forge_copper", bucket="frame")
        kb.smooth_ring(sx_e, sy_e, 21.38, 21.58, 0.34, 0.48, segs=24, mat="loc_trim_arch", bucket="fine", trim_band=9)

    # Central machinery bridge + mid-level perforated grated deck (Z = 11.4 m) w/ Heavy Cable Winch Drum!
    kb.chamfer_box(-1.38, 1.15, 1.00, 1.38, 4.40, 11.20, 0.22, "ind_charcoal_frame", bucket="plate")
    kb.add_collider_box(-1.38, 1.15, 1.00, 1.38, 4.40, 11.20)
    # Grated maintenance deck at Z = 11.40 m w/ safety railings & yellow toe-kick
    kb.box(-3.15, -3.05, 11.08, 3.15, 3.60, 11.40, "loc_trim_arch", bucket="frame", trim_band=2)
    kb.box(-3.00, -2.90, 11.35, 3.00, 3.45, 11.44, "loc_trim_arch", bucket="plate", trim_band=6)
    kb.hazard_trim_strip(-3.15, -3.12, 11.42, 3.15, -2.98, 11.60, white_stripes=False)
    for rx in (-3.08, -1.55, 0.0, 1.55, 3.08):
        kb.cylinder((rx, -3.02, 11.44), (rx, -3.02, 12.50), 0.028, 0.028, segs=8, mat="ind_charcoal_frame", bucket="fine")
    kb.cylinder((-3.08, -3.02, 12.48), (3.08, -3.02, 12.48), 0.030, 0.030, segs=10, mat="ind_metal_bright", bucket="fine")
    kb.cylinder((-3.08, -3.02, 11.96), (3.08, -3.02, 11.96), 0.022, 0.022, segs=8, mat="ind_metal_bright", bucket="fine")
    # Heavy Industrial Cable Winch Drum mounted on rear mid-deck (Y = 2.2, Z = 12.2)
    kb.box(-1.55, 1.45, 11.44, 1.55, 2.95, 11.68, "ind_charcoal_frame", bucket="frame")
    for sx in (-1.28, 1.28):
        kb.prism_yz([(1.50, 11.66), (2.90, 11.66), (2.60, 12.88), (1.80, 12.88)], sx - 0.14, sx + 0.14, "ind_charcoal_frame", bucket="plate")
    kb.cylinder((-1.14, 2.20, 12.32), (1.14, 2.20, 12.32), 0.56, 0.56, segs=24, mat="ind_pipe_rust", bucket="frame")
    for cx_r in (-1.08, -0.72, -0.36, 0.0, 0.36, 0.72, 1.08):
        kb.cylinder((cx_r - 0.04, 2.20, 12.32), (cx_r + 0.04, 2.20, 12.32), 0.62, 0.62, segs=24, mat="ind_metal_bright", bucket="fine")

    # 5. Soaring 36-Segment Smooth Thermal Column + Bolted Flange Collars + Gusseted Lattice Spire (Z = 2.1 to 35.4 m!)
    kb.smooth_cylinder(0.0, wy, 2.45, 3.60, 0.74, 1.15, segs=36, mat="ind_charcoal_frame", bucket="plate")
    kb.smooth_cylinder(0.0, wy, 2.12, 2.48, 0.44, 0.68, segs=28, mat="ind_glow_molten", bucket="raw", cyl_uv=False)
    kb.smooth_cylinder(0.0, wy, 3.60, 11.45, 0.98, 0.98, segs=36, mat="ind_slate_armor", bucket="plate", collide=True)
    for zz in (4.5, 6.8, 9.2):
        kb.bolted_flange(0.0, wy, zz, 0.98, 1.30, height=0.34, n_bolts=16, segs=36)

    # Signature Smooth 36-Segment Weathered Forge-Copper Thermal Column (Z = 11.5 to 26.6 m)
    kb.smooth_cylinder(0.0, wy, 11.5, 26.6, 1.14, 0.96, segs=36, mat="ind_forge_copper", bucket="plate", collide=True)
    for zz, rr in ((13.2, 1.32), (16.5, 1.28), (19.8, 1.24), (23.1, 1.20), (26.2, 1.16)):
        kb.bolted_flange(0.0, wy, zz, rr - 0.16, rr, height=0.36, n_bolts=14, segs=36)
    # Vertical external thermal coolant pipes running up column flanks w/ U-clamps
    for ang_deg in (45.0, 135.0, 225.0, 315.0):
        a = math.radians(ang_deg)
        kb.heavy_pipe_run(
            [(math.cos(a) * 1.28, wy + math.sin(a) * 1.28, 11.5),
             (math.cos(a) * 1.12, wy + math.sin(a) * 1.12, 26.4)],
            radius=0.075, segs=12, mat="ind_metal_bright", u_clamps=True,
        )

    # Open 4-Corner Tapered Flanged I-Beam Lattice Derrick Spire w/ Gusset Plates & X-Tension Rods (Z = 11.5 to 33.4 m)
    c_bot = [(-1.90, wy - 1.90), (1.90, wy - 1.90), (1.90, wy + 1.90), (-1.90, wy + 1.90)]
    c_top = [(-1.18, wy - 1.18), (1.18, wy - 1.18), (1.18, wy + 1.18), (-1.18, wy + 1.18)]
    zt0, zt1 = 11.45, 33.45
    for i in range(4):
        kb.i_beam((c_bot[i][0], c_bot[i][1], zt0), (c_top[i][0], c_top[i][1], zt1),
                  depth=0.26, flange_w=0.22, web_t=0.06, flange_t=0.05, mat="ind_charcoal_frame", bucket="frame")
    bays = 7
    for bay in range(bays):
        t0, t1 = bay / bays, (bay + 1) / bays
        z0 = zt0 + (zt1 - zt0) * t0
        z1 = zt0 + (zt1 - zt0) * t1
        r0 = [(c_bot[i][0] * (1 - t0) + c_top[i][0] * t0, c_bot[i][1] * (1 - t0) + c_top[i][1] * t0) for i in range(4)]
        r1 = [(c_bot[i][0] * (1 - t1) + c_top[i][0] * t1, c_bot[i][1] * (1 - t1) + c_top[i][1] * t1) for i in range(4)]
        for i in range(4):
            j = (i + 1) % 4
            # Horizontal girder collar
            kb.cylinder((r1[i][0], r1[i][1], z1), (r1[j][0], r1[j][1], z1), 0.095, 0.095, segs=10, mat="ind_charcoal_frame", bucket="frame")
            # Corner steel gusset plate node
            kb.box_c(r1[i][0], r1[i][1], z1, 0.36, 0.36, 0.34, "ind_slate_armor", bucket="fine")
            # Full X-braced diagonal tension rods
            kb.cylinder((r0[i][0], r0[i][1], z0), (r1[j][0], r1[j][1], z1), 0.060, 0.060, segs=8, mat="ind_slate_armor", bucket="fine")
            kb.cylinder((r0[j][0], r0[j][1], z0), (r1[i][0], r1[i][1], z1), 0.060, 0.060, segs=8, mat="ind_slate_armor", bucket="fine")

    # Upper Armored Sensor / Winch Cap Housing (Z = 26.6 to 33.2 m) w/ louver vents & titanium cheek armor
    kb.battered_oct_plinth(0.0, wy, 26.6, 33.1, 2.02, 2.02, 1.56, 1.56, 0.32, 0.26, "ind_slate_armor", bucket="plate")
    for sx in (-0.98, 0.98):
        kb.box(sx - 0.14, wy - 0.56, 27.1, sx + 0.14, wy + 0.56, 32.4, "ind_titanium_warm", bucket="plate")
    kb.box(-0.56, wy - 0.98, 28.0, 0.56, wy - 0.86, 31.6, "loc_trim_arch", bucket="frame", trim_band=1)

    # Articulated Yellow Cantilevered Maintenance Jib Crane Arm at Z = 16.6 m w/ Tie Cable & Pulley Hook Block!
    kb.i_beam((-1.4, wy, 16.65), (-5.0, wy, 16.65), depth=0.52, flange_w=0.38, web_t=0.08, flange_t=0.07, mat="ind_hazard_yellow", bucket="frame")
    kb.cylinder((-1.35, wy, 19.1), (-4.75, wy, 16.85), 0.065, 0.065, segs=10, mat="ind_metal_bright", bucket="fine")
    kb.chamfer_box(-4.85, wy - 0.32, 16.05, -4.15, wy + 0.32, 16.48, 0.06, "ind_charcoal_frame", bucket="frame")
    kb.cylinder((-4.50, wy, 16.05), (-4.50, wy, 14.85), 0.028, 0.028, segs=8, mat="ind_metal_bright", bucket="fine")
    kb.chamfer_box(-4.68, wy - 0.18, 14.50, -4.32, wy + 0.18, 14.88, 0.04, "ind_forge_copper", bucket="fine")

    # Crown Grated Platform, Comms Mast & Red Aviation Warning Beacon (Z = 33.4 to 35.5 m)
    kb.box(-1.55, wy - 1.55, 33.35, 1.55, wy + 1.55, 33.65, "ind_charcoal_frame", bucket="plate")
    kb.box(-1.42, wy - 1.42, 33.62, 1.42, wy + 1.42, 33.70, "loc_trim_arch", bucket="plate", trim_band=6)
    kb.hazard_trim_strip(-1.55, wy - 1.58, 33.65, 1.55, wy - 1.48, 33.82, white_stripes=False)
    kb.smooth_cylinder(0.0, wy, 33.68, 34.90, 0.14, 0.08, segs=16, mat="ind_metal_bright", bucket="fine")
    kb.smooth_cylinder(0.0, wy, 34.90, 35.38, 0.24, 0.18, segs=18, mat="loc_emissive_beacon", bucket="raw", cyl_uv=False)
    kb.add_light((0.0, wy, 35.42), (1.0, 0.10, 0.04), 4200.0, radius=16.0, kind="beacon_red")

    # 6. Rear Grated Catwalk Balcony + Tier-1 Atomic Service Ladders + Flanged Rear Pipe Manifolds w/ Valves
    kb.push_tf((0.0, 4.78, 7.45))
    kb.industrial_catwalk(length=1.45, width=4.4, rail_l=True, rail_r=True, rail_f=True, rail_b=False)
    kb.pop_xform()
    # Compose Pillar 2A Tier-1 Service Ladders stacked cleanly along rear flank!
    kb.place_atomic(atomic.flair_service_ladder, (2.15, 5.02, 0.98), rot_deg=(0.0, 0.0, 0.0))
    kb.place_atomic(atomic.flair_service_ladder, (2.15, 5.02, 4.58), rot_deg=(0.0, 0.0, 0.0))
    for sx in (-1.35, 1.35):
        kb.heavy_pipe_run([(sx, 4.35, 3.8), (sx, 5.25, 3.8), (sx, 5.25, 1.60), (sx, 6.25, 1.60)], radius=0.24)
        kb.handwheel_valve((sx, 5.25, 2.70), (0, 1, 0), radius=0.22)
        kb.add_socket(f"pipe_rear_{'l' if sx < 0 else 'r'}", (sx, 6.25, 1.60), (0, 1, 0), "pipe")
    kb.heavy_pipe_run([(-2.8, 1.5, 2.2), (-4.9, 1.5, 2.2), (-4.9, 1.5, 1.60), (-6.25, 1.5, 1.60)], radius=0.26)
    kb.add_socket("pipe_west", (-6.25, 1.5, 1.60), (-1, 0, 0), "pipe")
    kb.add_walk_path([(-5.5, -5.4, 0.98), (5.5, -5.4, 0.98), (5.5, 5.4, 0.98), (-5.5, 5.4, 0.98), (-5.5, -5.4, 0.98)])


def build_pressure_dome_silo(kb: IndKitBuilder) -> None:
    """High-Detail Arched-Rib Pressure Dome Silo (~14.4 x 14.4 x 12.2 m, ~22k-30k tris).

    48-segment buttery-smooth pressure vessel + 48x10 dome w/ seamless 360-deg 2K PBR UVs,
    bolted structural banding collars, 6 arched gusseted I-beam cradle ribs, bolted manway
    hatch w/ davit hinge, sight-glass level gauge, handwheel shutoff valves, perforated
    catwalk & staircase, and top condenser cupola w/ relief loop!
    """
    # 1. Deep Battered Octagonal Concrete Plinth (-2.5 to +0.98 m) w/ Buttress Fins & Hazard Curbs
    kb.battered_oct_plinth(0.0, 0.0, -2.5, 0.86, 14.5, 14.5, 13.7, 13.7, 1.9, 1.65, "loc_concrete_deck", bucket="chunky")
    kb.battered_oct_plinth(0.0, 0.0, 0.86, 0.98, 12.7, 12.7, 12.5, 12.5, 1.45, 1.38, "ind_concrete_dark", bucket="plate", collide=False)
    for sgn in (-1.0, 1.0):
        kb.hazard_trim_strip(-4.5, sgn * 6.55 - 0.14, 0.85, 4.5, sgn * 6.55 + 0.14, 0.99)
        kb.hazard_trim_strip(sgn * 6.55 - 0.14, -4.5, 0.85, sgn * 6.55 + 0.14, 4.5, 0.99)

    # 2. Smooth 48-Segment Pressure Vessel Cylinder (R = 5.25 m, Z = 0.98 to 7.70 m)
    r_main = 5.25
    kb.smooth_cylinder(0.0, 0.0, 0.98, 7.70, r_main, r_main, segs=48, mat="ind_titanium_warm", bucket="plate", collide=True)
    # Bolted titanium & gunmetal structural clamping collars (with circumferential bolts!)
    kb.bolted_flange(0.0, 0.0, 1.32, r_main, r_main + 0.18, height=0.58, n_bolts=24, segs=48, mat_ring="ind_charcoal_frame")
    kb.bolted_flange(0.0, 0.0, 4.42, r_main, r_main + 0.15, height=0.38, n_bolts=24, segs=48, mat_ring="loc_trim_arch")
    kb.bolted_flange(0.0, 0.0, 7.22, r_main, r_main + 0.20, height=0.72, n_bolts=24, segs=48, mat_ring="ind_charcoal_frame")
    # Signature Forge-Copper identification band
    kb.smooth_cylinder(0.0, 0.0, 6.22, 6.80, r_main + 0.05, r_main + 0.05, segs=48, mat="ind_forge_copper", bucket="frame")

    # 3. 6 External Arched Steel Cradle Buttress Ribs w/ Anchor Shoes & Curved Dome Rib Arches
    for i in range(6):
        a = 2.0 * math.pi * i / 6.0 + math.pi / 6.0
        kb.push_tf((0.0, 0.0, 0.0), (0.0, 0.0, math.degrees(a)))
        # Heavy battered anchor gusset boot
        kb.prism_xz([(r_main - 0.05, 0.98), (r_main + 1.08, 0.98), (r_main + 0.72, 2.35), (r_main - 0.05, 2.65)],
                    -0.24, 0.24, "ind_charcoal_frame", bucket="chunky")
        # Vertical flanged I-beam rib spine
        kb.i_beam((r_main + 0.26, 0.0, 1.55), (r_main + 0.26, 0.0, 7.68), depth=0.44, flange_w=0.34, web_t=0.09, flange_t=0.07)
        kb.box(r_main + 0.44, -0.09, 2.45, r_main + 0.56, 0.09, 6.80, "ind_titanium_warm", bucket="fine")
        # Curved 3-segment arched steel rib hugging smoothly over the ellipsoidal dome to cupola!
        arch_pts = [
            (r_main + 0.26, 0.0, 7.68),
            (r_main * 0.84 + 0.20, 0.0, 8.78),
            (r_main * 0.62 + 0.16, 0.0, 9.56),
            (2.48, 0.0, 10.02),
        ]
        for k in range(len(arch_pts) - 1):
            kb.i_beam(arch_pts[k], arch_pts[k + 1], depth=0.32, flange_w=0.26, web_t=0.07, flange_t=0.06)
        kb.pop_xform()

    # 4. Bolted Circular Inspection Manway Hatch + Davit Hinge + Pressure Gauge Cluster (South -Y face!)
    kb.push_tf((0.0, -r_main - 0.02, 2.48), (0.0, 0.0, -90.0))
    kb.cylinder((-0.10, 0.0, 0.0), (0.32, 0.0, 0.0), 0.68, 0.68, segs=24, mat="ind_charcoal_frame", bucket="frame")
    kb.cylinder((0.26, 0.0, 0.0), (0.38, 0.0, 0.0), 0.78, 0.78, segs=24, mat="loc_trim_arch", bucket="frame", trim_band=5)
    kb.cylinder((0.36, 0.0, 0.0), (0.48, 0.0, 0.0), 0.54, 0.46, segs=24, mat="ind_slate_armor", bucket="plate")
    for bi in range(12):
        ba = 2.0 * math.pi * bi / 12.0
        kb.cylinder((0.34, math.cos(ba) * 0.68, math.sin(ba) * 0.68),
                    (0.44, math.cos(ba) * 0.68, math.sin(ba) * 0.68), 0.028, 0.028, segs=6, mat="ind_metal_bright", bucket="fine")
    # Swing-arm davit hinge & locking handwheel
    kb.cylinder((0.18, 0.82, -0.45), (0.18, 0.82, 0.45), 0.036, 0.036, segs=10, mat="ind_metal_bright", bucket="fine")
    kb.cylinder((0.18, 0.82, 0.0), (0.48, 0.0, 0.0), 0.032, 0.032, segs=10, mat="ind_charcoal_frame", bucket="fine")
    kb.handwheel_valve((0.46, 0.0, 0.0), (1, 0, 0), radius=0.18)
    kb.pop_xform()

    # Vertical sight-glass level gauge column + dial gauges at SW face
    kb.push_tf((-2.65, -4.58, 0.98), (0.0, 0.0, -120.0))
    kb.cylinder((0.16, 0.0, 0.80), (0.16, 0.0, 5.80), 0.065, 0.065, segs=14, mat="loc_emissive_cyan", bucket="raw")
    for gz in (1.2, 2.4, 3.6, 4.8, 5.6):
        kb.cylinder((0.16, 0.0, gz - 0.04), (0.16, 0.0, gz + 0.04), 0.105, 0.105, segs=14, mat="ind_charcoal_frame", bucket="fine")
        kb.box(-0.08, -0.05, gz - 0.04, 0.16, 0.05, gz + 0.04, "ind_charcoal_frame", bucket="fine")
    kb.pop_xform()

    # 5. Smooth 48x10 Ellipsoidal Dome + Bolted Condenser Cupola + Grated Catwalk Ring + Relief Loop
    kb.smooth_dome(0.0, 0.0, 7.66, r_main + 0.04, 2.42, segs=48, rings=10, mat="ind_titanium_warm", bucket="plate")
    kb.smooth_cylinder(0.0, 0.0, 9.60, 10.75, 2.58, 2.38, segs=36, mat="ind_charcoal_frame", bucket="plate", collide=True)
    kb.bolted_flange(0.0, 0.0, 10.68, 2.18, 2.48, height=0.22, n_bolts=16, segs=36)
    kb.smooth_cylinder(0.0, 0.0, 10.75, 11.08, 2.15, 1.98, segs=36, mat="ind_slate_armor", bucket="plate")
    # Overhead pressure relief condenser pipe arch w/ bolted flanges & red relief valve
    kb.heavy_pipe_run([(-1.42, 0.0, 10.85), (-1.42, 0.0, 11.92), (1.42, 0.0, 11.92), (1.42, 0.0, 10.85)], radius=0.18, segs=16, mat="ind_metal_bright")
    kb.handwheel_valve((0.0, 0.0, 11.92), (0, -1, 0), radius=0.20)
    kb.smooth_cylinder(0.0, 0.0, 11.06, 11.50, 0.22, 0.16, segs=16, mat="loc_emissive_amber", bucket="raw", cyl_uv=False)
    kb.add_light((0.0, 0.0, 11.60), (1.0, 0.56, 0.10), 2400.0, radius=10.0, kind="beacon_amber")
    # Circular top inspection safety railing around cupola
    r_top = 3.28
    for i in range(20):
        a0 = 2.0 * math.pi * i / 20.0
        a1 = 2.0 * math.pi * (i + 1) / 20.0
        p0 = (r_top * math.cos(a0), r_top * math.sin(a0))
        p1 = (r_top * math.cos(a1), r_top * math.sin(a1))
        kb.cylinder((p0[0], p0[1], 9.18), (p0[0], p0[1], 10.26), 0.026, 0.026, segs=8, mat="ind_charcoal_frame", bucket="fine")
        kb.cylinder((p0[0], p0[1], 10.24), (p1[0], p1[1], 10.24), 0.028, 0.028, segs=8, mat="ind_metal_bright", bucket="fine")
        kb.cylinder((p0[0], p0[1], 9.74), (p1[0], p1[1], 9.74), 0.020, 0.020, segs=8, mat="ind_metal_bright", bucket="fine")

    # 6. Perforated Industrial Staircase, Mid-Landing Catwalk & Tier-1 Caged Ladder (West Flank)
    kb.push_tf((-6.10, -5.05, 0.96))
    kb.industrial_staircase(width=1.22, rise=3.56, run=5.15, steps=14, rail_l=True, rail_r=True)
    kb.pop_xform()
    kb.push_tf((-6.10, 0.10, 4.52))
    kb.industrial_catwalk(length=3.45, width=1.40, rail_l=True, rail_r=False, rail_f=True, rail_b=False)
    kb.pop_xform()
    for yy in (0.4, 1.9, 3.3):
        kb.i_beam((-5.25, yy, 2.95), (-6.68, yy, 4.44), depth=0.18, flange_w=0.14, web_t=0.04, flange_t=0.04)
    kb.place_atomic(atomic.flair_service_ladder, (-5.42, 2.25, 4.52), rot_deg=(0.0, 0.0, 90.0))

    # 7. Side Pipe Manifolds w/ Red Handwheel Shutoff Valves
    for sy in (-1.35, 1.35):
        kb.heavy_pipe_run([(4.85, sy, 2.85), (6.05, sy, 2.85), (6.05, sy, 1.60), (7.15, sy, 1.60)], radius=0.30, segs=18)
        kb.handwheel_valve((6.05, sy, 2.85), (0, 0, 1), radius=0.28)
        kb.add_socket(f"pipe_east_{'s' if sy < 0 else 'n'}", (7.15, sy, 1.60), (1, 0, 0), "pipe")
    kb.heavy_pipe_run([(1.45, -4.85, 2.45), (1.45, -6.15, 2.45), (1.45, -6.15, 1.60), (1.45, -7.15, 1.60)], radius=0.28, segs=18)
    kb.handwheel_valve((1.45, -6.15, 2.45), (0, 0, 1), radius=0.26)
    kb.add_socket("pipe_south", (1.45, -7.15, 1.60), (0, -1, 0), "pipe")
    kb.add_walk_path([(-6.10, -5.4, 0.96), (-6.10, 0.10, 4.52), (-6.10, 3.30, 4.52)])


def build_vertical_silo_cluster(kb: IndKitBuilder) -> None:
    """High-Detail Trio of Numbered Ore/Chemical Silos ('01', '02', '03') (~10.4 x 18.2 x 15.2 m, ~26k-36k tris).

    40-segment smooth cylindrical steel silos w/ seamless 360-deg 2K PBR UVs, bolted titanium
    collar bands, gusseted 6-leg support frames w/ X-bracing, 36-seg conical discharge hoppers,
    rotary discharge valves, bolted stencil placards ('01'/'02'/'03'), perforated overhead catwalk
    bridge, stacked Tier-1 caged service ladders, enclosed ore conveyor & manifold piping!
    """
    # 1. Heavy Battered Concrete Plinth (10.0 x 18.0 m, skirt -2.5 to +1.06 m)
    kb.battered_oct_plinth(0.0, 0.0, -2.5, 1.00, 10.2, 18.2, 9.6, 17.6, 0.95, 0.85, "loc_concrete_deck", bucket="chunky")
    kb.box(-4.35, -8.35, 1.00, 4.35, 8.35, 1.12, "ind_concrete_dark", bucket="plate")
    for sx in (-4.52, 4.52):
        kb.hazard_trim_strip(sx - 0.12, -7.8, 0.99, sx + 0.12, 7.8, 1.13)

    # 2. Trio of 40-Segment Smooth Cylindrical Ore Silos (Y = -5.25, 0.0, +5.25)
    silo_ys = (-5.25, 0.0, 5.25)
    labels = ("01", "02", "03")
    r_silo = 2.10
    for idx, sy in enumerate(silo_ys):
        # 6 Flanged Support Columns + X-Braced Tension Rods + Base Plates
        for k in range(6):
            a = 2.0 * math.pi * k / 6.0
            a2 = 2.0 * math.pi * ((k + 1) % 6) / 6.0
            lx, ly = (r_silo - 0.10) * math.cos(a), sy + (r_silo - 0.10) * math.sin(a)
            lx2, ly2 = (r_silo - 0.10) * math.cos(a2), sy + (r_silo - 0.10) * math.sin(a2)
            kb.i_beam((lx, ly, 1.12), (lx, ly, 3.65), depth=0.26, flange_w=0.22, web_t=0.06, flange_t=0.05)
            kb.box_c(lx, ly, 1.18, 0.44, 0.44, 0.12, "ind_charcoal_frame", bucket="frame")
            kb.cylinder((lx, ly, 1.38), (lx2, ly2, 3.15), 0.055, 0.055, segs=8, mat="ind_slate_armor", bucket="fine")
            kb.cylinder((lx2, ly2, 1.38), (lx, ly, 3.15), 0.055, 0.055, segs=8, mat="ind_slate_armor", bucket="fine")
        # Smooth 36-seg Conical Discharge Hopper + Rotary Feeder Valve Housing + Shutoff Valve
        kb.smooth_cylinder(0.0, sy, 1.88, 3.52, 0.48, r_silo, segs=36, mat="ind_charcoal_frame", bucket="plate")
        kb.chamfer_box(-0.50, sy - 0.50, 1.44, 0.50, sy + 0.50, 1.92, 0.08, "ind_forge_copper", bucket="frame")
        kb.handwheel_valve((-0.56, sy, 1.68), (-1, 0, 0), radius=0.18)
        # Main 40-seg Cylindrical Silo Body (Z = 3.50 to 11.85 m) w/ seamless 360-deg steel PBR UVs!
        kb.smooth_cylinder(0.0, sy, 3.50, 11.85, r_silo, r_silo, segs=40, mat="ind_slate_armor", bucket="plate", collide=True)
        # Bolted Structural Seam Collars
        for zc in (3.68, 6.60, 9.48, 11.55):
            kb.bolted_flange(0.0, sy, zc, r_silo, r_silo + 0.13, height=0.28, n_bolts=16, segs=40,
                             mat_ring="loc_trim_arch" if zc in (6.60, 9.48) else "ind_charcoal_frame")
        # Signature Forge-Copper Upper Band + Thin Yellow Safety Stripe
        kb.smooth_cylinder(0.0, sy, 9.68, 10.72, r_silo + 0.04, r_silo + 0.04, segs=40, mat="ind_forge_copper", bucket="frame")
        kb.smooth_cylinder(0.0, sy, 9.54, 9.68, r_silo + 0.05, r_silo + 0.05, segs=40, mat="ind_hazard_yellow", bucket="fine")
        # 6 Vertical External Stiffener Ribs
        for k in range(6):
            a = 2.0 * math.pi * k / 6.0 + math.pi / 6.0
            kb.push_tf((math.cos(a) * (r_silo + 0.05), sy + math.sin(a) * (r_silo + 0.05), 7.65), (0.0, 0.0, math.degrees(a)))
            kb.box(-0.07, -0.08, -4.05, 0.07, 0.08, 4.05, "ind_charcoal_frame", bucket="frame")
            kb.pop_xform()
        # Smooth 40x8 Conical/Domed Cap + Top Vent Hatch Collar
        kb.smooth_dome(0.0, sy, 11.84, r_silo + 0.04, 0.98, segs=40, rings=8, mat="ind_charcoal_frame", bucket="plate")
        kb.smooth_cylinder(0.0, sy, 12.66, 13.30, 0.44, 0.38, segs=24, mat="ind_metal_bright", bucket="frame")
        kb.bolted_flange(0.0, sy, 13.15, 0.38, 0.50, height=0.14, n_bolts=8, segs=24)

        # Crisp Bolted Steel Stencil Placards ('01', '02', '03') facing -X (and -Y on Silo 01!)
        lbl = labels[idx]
        kb.bolted_stencil_placard(lbl, -r_silo - 0.14, sy, 8.05, yaw_deg=-90.0, h=0.92)
        if idx == 0:
            kb.bolted_stencil_placard(lbl, 0.0, sy - r_silo - 0.14, 8.05, yaw_deg=0.0, h=0.92)

    # 3. Structural Cross-Tie Girders + Perforated Overhead Catwalk Bridge + Stacked Tier-1 Caged Ladder
    for my in (-2.62, 2.62):
        kb.i_beam((-1.95, my, 6.60), (1.95, my, 6.60), depth=0.34, flange_w=0.26, web_t=0.07, flange_t=0.06)
        kb.i_beam((-2.15, my, 11.45), (2.15, my, 11.45), depth=0.40, flange_w=0.30, web_t=0.08, flange_t=0.06)
    kb.push_tf((-1.58, -7.30, 12.25))
    kb.industrial_catwalk(length=14.6, width=1.48, rail_l=True, rail_r=True, rail_f=True, rail_b=True)
    kb.pop_xform()
    for sy in (-6.6, -2.6, 2.6, 6.6):
        kb.i_beam((-0.45, sy, 10.65), (-2.22, sy, 12.18), depth=0.18, flange_w=0.14, web_t=0.04, flange_t=0.04)
    # 3 Stacked Pillar 2A Tier-1 Service Ladders climbing from plinth Z=1.12 up to catwalk Z=12.25!
    for lz in (1.12, 4.72, 8.32):
        kb.place_atomic(atomic.flair_service_ladder, (-1.58, -7.42, lz), rot_deg=(0.0, 0.0, 180.0))
    for sy in (-7.25, 7.25):
        kb.smooth_cylinder(-2.22, sy, 13.30, 13.68, 0.12, 0.10, segs=14, mat="loc_emissive_amber", bucket="raw", cyl_uv=False)
        kb.add_light((-2.22, sy, 13.78), (1.0, 0.56, 0.10), 1800.0, radius=9.0, kind="beacon_amber")

    # 4. Overhead Enclosed Ore Auger Conveyor Chute + Sloped Intake + Collector Pipe Manifolds
    kb.chamfer_box(-0.66, -6.50, 13.32, 0.66, 6.50, 14.06, 0.10, "ind_charcoal_frame", bucket="plate")
    kb.box(-0.72, -6.40, 14.04, 0.72, 6.40, 14.18, "ind_titanium_warm", bucket="frame")
    for ry in range(-6, 7, 2):
        kb.box(-0.74, float(ry) - 0.08, 13.28, 0.74, float(ry) + 0.08, 14.22, "loc_trim_arch", bucket="fine", trim_band=2)
    # Sloped intake chute from East (+X) climbing into top conveyor
    kb.push_tf((2.45, 5.25, 11.85), (0.0, 32.0, 0.0))
    kb.chamfer_box(-2.25, -0.50, -0.34, 2.25, 0.50, 0.34, 0.06, "ind_slate_armor", bucket="plate")
    for cx_r in (-1.6, -0.5, 0.5, 1.6):
        kb.box(cx_r - 0.06, -0.54, -0.38, cx_r + 0.06, 0.54, 0.38, "ind_charcoal_frame", bucket="fine")
    kb.pop_xform()
    # Overhead collector header & vertical feed pipes w/ U-clamps & shutoff valves
    kb.heavy_pipe_run([(0.0, -5.25, 14.52), (0.0, 5.25, 14.52)], radius=0.26, segs=18)
    for sy in silo_ys:
        kb.cylinder((0.0, sy, 13.20), (0.0, sy, 13.65), 0.26, 0.26, segs=16, mat="ind_pipe_rust", bucket="frame")
        kb.heavy_pipe_run([(0.55, sy, 13.68), (2.95, sy, 13.68), (2.95, sy, 2.25), (4.75, sy, 2.25)], radius=0.22, segs=16)
        kb.handwheel_valve((2.95, sy, 2.85), (1, 0, 0), radius=0.20)
    kb.heavy_pipe_run([(0.0, -8.0, 1.52), (0.0, 8.0, 1.52)], radius=0.30, segs=18)
    kb.add_socket("pipe_east_mid", (4.75, 0.0, 2.25), (1, 0, 0), "pipe")
    kb.add_socket("pipe_north", (0.0, 8.0, 1.52), (0, 1, 0), "pipe")
    kb.add_socket("pipe_south", (0.0, -8.0, 1.52), (0, -1, 0), "pipe")
    kb.add_walk_path([(-1.58, -7.8, 1.12), (-1.58, -7.30, 12.25), (-1.58, 7.30, 12.25)])


def build_ops_building_walkable(kb: IndKitBuilder) -> None:
    """Walkable Operations & Refinery Control Center (~20 x 19 x 9.6 m, ~55k-75k tris).

    TRUE TIER-1 -> TIER-2 COMPOSITION! Built directly on Pillar 2A's 4.0m x 3.6m snap grid
    out of 20 distinct Tier-1 atomic parts from `loc_kit.atomic`:
      - Foundations : found_retaining_plinth, found_hazard_ramp
      - Wall Bays   : wall_industrial_ribbed, wall_civic_cladding, wall_window_bay (clear glass!),
                      wall_airlock_door, wall_corner_buttress
      - Ext Flair   : flair_pipe_manifold, flair_hvac_chiller, flair_exhaust_louver,
                      flair_wall_lightbox, flair_angled_canopy, flair_catwalk_balcony,
                      flair_service_ladder
      - Roof Parts  : roof_parapet_coping, roof_skylight_atrium, roof_exhaust_turbine,
                      roof_radar_mast, roof_solar_radiator
      - Interior    : int_concourse_floor, int_ceiling_truss, int_glass_partition,
                      int_ops_console_bank
    PLUS custom sculpted ergonomic operator chairs, bevelled wrap-around command consoles,
    hero central holographic projector table w/ 3D compound hologram, and vented server racks!
    """
    z_fl = 1.20     # Elevated terrace deck height = exact 1:1 match for found_hazard_ramp (0 -> 1.20m)!
    z_roof = z_fl + GRID_H  # 4.80 m

    # =========================================================================
    # 1. TERRACED FOUNDATION PLINTH (5 x 4 = 20m x 16m @ Z = 1.20m) + HAZARD RAMP
    # =========================================================================
    # Outer perimeter of battered Tier-1 found_retaining_plinth modules (seated 4cm below interior floor -> ZERO z-fighting!)
    for ix in (-8.0, -4.0, 0.0, 4.0, 8.0):
        for iy in (-6.0, -2.0, 2.0, 6.0):
            # Place real battered retaining plinths on perimeter ring; clean structural slab inside
            if abs(ix) >= 7.5 or abs(iy) >= 5.5:
                kb.place_atomic(atomic.found_retaining_plinth, (ix, iy, z_fl - 0.04))
    # Interior concrete sub-deck under floor tiles (strictly below z_fl - 0.24 so zero z-fight)
    kb.box(-8.0, -6.0, z_fl - 1.40, 8.0, 6.0, z_fl - 0.26, "loc_concrete_deck", bucket="chunky")

    # Tier-1 Hazard Vehicle & Walk Ramp snapped 1:1 to South airlock porch (X=-2.0, Y=-8.0..-12.0, Z=0..1.16m!)
    kb.place_atomic(atomic.found_hazard_ramp, (-2.0, -10.0, -0.04), rot_deg=(0.0, 0.0, 180.0))
    # Safety handrails bordering the elevated South exterior porch walkway (Y = -7.92, seated on plinth at z_fl - 0.04)
    z_porch = z_fl - 0.04
    for rx0, rx1 in ((-9.85, -4.05), (0.05, 9.85)):
        kb.cylinder((rx0, -7.90, z_porch + 1.04), (rx1, -7.90, z_porch + 1.04), 0.028, 0.028, segs=10, mat="ind_metal_bright", bucket="fine")
        kb.cylinder((rx0, -7.90, z_porch + 0.56), (rx1, -7.90, z_porch + 0.56), 0.020, 0.020, segs=8, mat="ind_metal_bright", bucket="fine")
        n_p = max(2, int((rx1 - rx0) / 2.0) + 1)
        for p in range(n_p):
            px = rx0 + (rx1 - rx0) * (p / (n_p - 1))
            kb.cylinder((px, -7.90, z_porch), (px, -7.90, z_porch + 1.06), 0.026, 0.026, segs=8, mat="ind_charcoal_frame", bucket="fine")

    # =========================================================================
    # 2. FLOOR & CEILING GRIDS (4 x 3 = 16m x 12m on exact 4.0m Snap Grid!)
    # =========================================================================
    bay_xs = (-6.0, -2.0, 2.0, 6.0)
    bay_ys = (-4.0, 0.0, 4.0)
    for bx in bay_xs:
        for by in bay_ys:
            kb.place_atomic(atomic.int_concourse_floor, (bx, by, z_fl))
            # Leave bay (+2.0, 0.0) open to the pitched Roof Skylight Atrium so golden sun pours onto the holomap!
            if not (abs(bx - 2.0) < 0.1 and abs(by - 0.0) < 0.1):
                kb.place_atomic(atomic.int_ceiling_truss, (bx, by, z_fl))
            else:
                # Open skylight coffer trim frame around bay (+2.0, 0.0)
                kb.box(0.0, -2.0, z_roof - 0.44, 4.0, -1.78, z_roof, "loc_industrial_steel", bucket="frame")
                kb.box(0.0, 1.78, z_roof - 0.44, 4.0, 2.0, z_roof, "loc_industrial_steel", bucket="frame")
                kb.box(0.0, -1.78, z_roof - 0.44, 0.22, 1.78, z_roof, "loc_industrial_steel", bucket="frame")
                kb.box(3.78, -1.78, z_roof - 0.44, 4.0, 1.78, z_roof, "loc_industrial_steel", bucket="frame")

    # =========================================================================
    # 3. EXTERIOR WALL ENVELOPE & FLAIR (100% Composed from Tier-1 Atomic Parts!)
    # =========================================================================
    # 4 Heavy Corner Structural Buttresses at (±8.0, ±6.0, z_fl)
    for sx in (-8.0, 8.0):
        for sy in (-6.0, 6.0):
            yaw = 180.0 if sy < 0 else 0.0
            kb.place_atomic(atomic.wall_corner_buttress, (sx, sy, z_fl), rot_deg=(0.0, 0.0, yaw))

    # SOUTH FRONT FACADE (Y = -6.0, exterior facing -Y -> rot_z = 180 deg)
    kb.place_atomic(atomic.wall_industrial_ribbed, (-6.0, -6.0, z_fl), rot_deg=(0.0, 0.0, 180.0))
    kb.place_atomic(atomic.flair_pipe_manifold,    (-6.0, -6.14, z_fl + 0.55), rot_deg=(0.0, 0.0, 180.0))
    # Walkable Airlock Entrance Bay at X = -2.0 w/ Cantilevered Canopy & Illuminated Lightbox!
    kb.place_atomic(atomic.wall_airlock_door,   (-2.0, -6.0, z_fl), rot_deg=(0.0, 0.0, 180.0))
    kb.place_atomic(atomic.flair_angled_canopy, (-2.0, -6.14, z_fl + 2.84), rot_deg=(0.0, 0.0, 180.0))
    kb.place_atomic(atomic.flair_wall_lightbox, (-2.0, -6.14, z_fl + 3.55), rot_deg=(0.0, 0.0, 180.0))
    # Panoramic South Observation Windows (clear tinted glass!)
    kb.place_atomic(atomic.wall_window_bay, (2.0, -6.0, z_fl), rot_deg=(0.0, 0.0, 180.0), clear_glass=True)
    kb.place_atomic(atomic.wall_window_bay, (6.0, -6.0, z_fl), rot_deg=(0.0, 0.0, 180.0), clear_glass=True)

    # EAST PANORAMIC FACADE (X = +8.0, exterior facing +X -> rot_z = -90 deg, overlooking Hero Derricks!)
    for by in (-4.0, 0.0, 4.0):
        kb.place_atomic(atomic.wall_window_bay, (8.0, by, z_fl), rot_deg=(0.0, 0.0, -90.0), clear_glass=True)

    # NORTH REAR SERVICE FACADE (Y = +6.0, exterior facing +Y -> rot_z = 0 deg)
    kb.place_atomic(atomic.wall_industrial_ribbed, (-6.0, 6.0, z_fl), rot_deg=(0.0, 0.0, 0.0))
    kb.place_atomic(atomic.flair_hvac_chiller,     (-6.0, 6.14, z_fl + 0.90), rot_deg=(0.0, 0.0, 0.0))
    kb.place_atomic(atomic.wall_industrial_ribbed, (-2.0, 6.0, z_fl), rot_deg=(0.0, 0.0, 0.0))
    kb.place_atomic(atomic.flair_exhaust_louver,   (-2.0, 6.14, z_fl + 1.50), rot_deg=(0.0, 0.0, 0.0))
    kb.place_atomic(atomic.wall_industrial_ribbed, ( 2.0, 6.0, z_fl), rot_deg=(0.0, 0.0, 0.0))
    kb.place_atomic(atomic.flair_pipe_manifold,    ( 2.0, 6.14, z_fl + 0.65), rot_deg=(0.0, 0.0, 0.0))
    kb.place_atomic(atomic.wall_industrial_ribbed, ( 6.0, 6.0, z_fl), rot_deg=(0.0, 0.0, 0.0))
    kb.place_atomic(atomic.flair_service_ladder,   ( 6.6, 6.14, z_fl), rot_deg=(0.0, 0.0, 0.0))

    # WEST MECHANICAL FACADE (X = -8.0, exterior facing -X -> rot_z = +90 deg)
    kb.place_atomic(atomic.wall_industrial_ribbed, (-8.0, -4.0, z_fl), rot_deg=(0.0, 0.0, 90.0))
    kb.place_atomic(atomic.flair_hvac_chiller,     (-8.14, -4.0, z_fl + 0.90), rot_deg=(0.0, 0.0, 90.0))
    kb.place_atomic(atomic.wall_civic_cladding,    (-8.0,  0.0, z_fl), rot_deg=(0.0, 0.0, 90.0))
    kb.place_atomic(atomic.flair_catwalk_balcony,  (-8.14,  0.0, z_fl + 0.10), rot_deg=(0.0, 0.0, 90.0))
    kb.place_atomic(atomic.wall_industrial_ribbed, (-8.0,  4.0, z_fl), rot_deg=(0.0, 0.0, 90.0))
    kb.place_atomic(atomic.flair_exhaust_louver,   (-8.14,  4.0, z_fl + 1.60), rot_deg=(0.0, 0.0, 90.0))

    # =========================================================================
    # 4. ROOF ASSEMBLY (Parapet Coping Ring + Skylight + Turbines + Radar + Solar!)
    # =========================================================================
    # Walkable roof membrane slab (with skylight opening at X in [0..4], Y in [-2..+2])
    kb.box(-8.0, -6.0, z_roof - 0.08, 0.0, 6.0, z_roof + 0.04, "ind_concrete_dark", bucket="plate")
    kb.box(4.0, -6.0, z_roof - 0.08, 8.0, 6.0, z_roof + 0.04, "ind_concrete_dark", bucket="plate")
    kb.box(0.0, -6.0, z_roof - 0.08, 4.0, -2.0, z_roof + 0.04, "ind_concrete_dark", bucket="plate")
    kb.box(0.0,  2.0, z_roof - 0.08, 4.0,  6.0, z_roof + 0.04, "ind_concrete_dark", bucket="plate")

    # Full 14-bay perimeter of Tier-1 roof_parapet_coping!
    for bx in bay_xs:
        kb.place_atomic(atomic.roof_parapet_coping, (bx, -6.0, z_roof), rot_deg=(0.0, 0.0, 180.0))
        kb.place_atomic(atomic.roof_parapet_coping, (bx,  6.0, z_roof), rot_deg=(0.0, 0.0, 0.0))
    for by in bay_ys:
        kb.place_atomic(atomic.roof_parapet_coping, ( 8.0, by, z_roof), rot_deg=(0.0, 0.0, -90.0))
        kb.place_atomic(atomic.roof_parapet_coping, (-8.0, by, z_roof), rot_deg=(0.0, 0.0, 90.0))
    # Corner parapet caps linking the 4 corners cleanly
    for sx in (-8.0, 8.0):
        for sy in (-6.0, 6.0):
            kb.chamfer_box(sx - 0.42, sy - 0.42, z_roof, sx + 0.42, sy + 0.42, z_roof + 1.12, 0.12, "ind_charcoal_frame", bucket="chunky")

    # Rooftop Hero Equipment (All Tier-1 Atomic Roof Assemblies!)
    kb.place_atomic(atomic.roof_skylight_atrium, ( 2.0,  0.0, z_roof), rot_deg=(0.0, 0.0, 0.0))
    kb.place_atomic(atomic.roof_exhaust_turbine, (-5.2,  2.6, z_roof), rot_deg=(0.0, 0.0, 0.0))
    kb.place_atomic(atomic.roof_exhaust_turbine, (-5.2, -2.2, z_roof), rot_deg=(0.0, 0.0, 90.0))
    kb.place_atomic(atomic.roof_solar_radiator,  (-1.0,  3.2, z_roof), rot_deg=(0.0, 0.0, 180.0))
    kb.place_atomic(atomic.roof_solar_radiator,  ( 5.4, -3.2, z_roof), rot_deg=(0.0, 0.0, 180.0))
    kb.place_atomic(atomic.roof_radar_mast,      ( 5.8,  3.6, z_roof), rot_deg=(0.0, 0.0, -140.0))

    # =========================================================================
    # 5. HIGH-DETAIL WALKABLE INTERIOR (Airlock + Control Hall + Server Bank + Utility)
    # =========================================================================
    # A. Glazed Interior Airlock Vestibule Partition (Tier-1 int_glass_partition w/ swung-open glass door!)
    kb.place_atomic(atomic.int_glass_partition, (-2.0, -2.0, z_fl), rot_deg=(0.0, 0.0, 0.0))
    kb.place_atomic(atomic.int_glass_partition, ( 0.0, -4.0, z_fl), rot_deg=(0.0, 0.0, 90.0))
    # Tier-1 Ops Console & 3-Bay EVA Gear Locker Bank inside Vestibule & West Utility Wing!
    kb.place_atomic(atomic.int_ops_console_bank, (-6.2, -3.8, z_fl), rot_deg=(0.0, 0.0, -90.0))
    kb.place_atomic(atomic.int_ops_console_bank, (-6.2,  2.4, z_fl), rot_deg=(0.0, 0.0, -90.0))

    # B. Wrap-Around High-Detail Command Consoles (East & South Panoramic Windows)
    kb.wrap_console_bank(6.55, 0.20, z_fl, length=7.40, n_stations=4, yaw_deg=0.0)
    kb.wrap_console_bank(3.60, -4.55, z_fl, length=5.20, n_stations=3, yaw_deg=-90.0)

    # 5 Sculpted Contoured Ergonomic Operator Chairs (NO MORE 2-BOX CHAIRS!)
    kb.ergonomic_chair(5.22, -2.25, z_fl, yaw_deg=6.0)
    kb.ergonomic_chair(5.22, -0.35, z_fl, yaw_deg=-4.0)
    kb.ergonomic_chair(5.22,  1.65, z_fl, yaw_deg=-10.0)
    kb.ergonomic_chair(2.15, -3.25, z_fl, yaw_deg=-84.0)
    kb.ergonomic_chair(4.05, -3.25, z_fl, yaw_deg=-96.0)

    # C. Hero Central Holographic Refinery Tactical Map Table (Directly underneath Skylight Atrium!)
    kb.holomap_projector_table(1.95, 0.15, z_fl)

    # D. North Wall Vented Server Rack Bank (4 Detailed Cabinets + Overhead Wire Tray + Master Telemetry Wall!)
    for sx in (-1.35, -0.05, 1.25, 2.55):
        kb.server_rack_cabinet(sx, 5.25, z_fl, yaw_deg=0.0)
    # Overhead horizontal wire-tray cable ladder connecting server racks to ceiling
    kb.box(-2.0, 4.95, z_fl + 3.05, 3.2, 5.45, z_fl + 3.16, "loc_trim_arch", bucket="frame", trim_band=6)
    # Wide Master Operations Status Display mounted on North-East bulkhead (X = 4.0..7.2, Y = 5.65)
    kb.chamfer_box(3.55, 5.56, z_fl + 1.55, 7.25, 5.76, z_fl + 2.95, 0.06, "ind_charcoal_frame", bucket="frame")
    kb.box(3.68, 5.52, z_fl + 1.66, 7.12, 5.57, z_fl + 2.84, "ind_screen_dark", bucket="raw")
    kb.box(3.80, 5.49, z_fl + 2.66, 7.00, 5.53, z_fl + 2.76, "loc_emissive_amber", bucket="raw")
    for mx, mw, em in ((4.35, 1.05, "loc_emissive_cyan"), (5.55, 1.10, "loc_emissive_amber"), (6.55, 0.72, "loc_emissive_cyan")):
        kb.box(mx - mw * 0.5, 5.49, z_fl + 2.15, mx + mw * 0.5, 5.53, z_fl + 2.54, em, bucket="raw")
        kb.box(mx - mw * 0.42, 5.49, z_fl + 1.82, mx + mw * 0.42, 5.53, z_fl + 1.98, "loc_emissive_cyan", bucket="raw")

    # E. Pressurized Cryo Cylinders & Equipment Crates in West Utility Wing
    for cx_c, cmat in ((-4.35, "ind_forge_copper"), (-3.65, "ind_hazard_yellow")):
        kb.smooth_cylinder(cx_c, 5.10, z_fl, z_fl + 1.68, 0.25, 0.25, segs=24, mat=cmat, bucket="plate", collide=True)
        kb.smooth_dome(cx_c, 5.10, z_fl + 1.68, 0.25, 0.22, segs=24, rings=6, mat="ind_metal_bright", bucket="fine")
        kb.handwheel_valve((cx_c, 4.82, z_fl + 1.62), (0, -1, 0), radius=0.11)

    # Lights & Navigation Metadata
    kb.add_light((-2.0, -7.0, z_fl + 2.75), (1.0, 0.92, 0.80), 2200.0, radius=7.0, kind="airlock_porch")
    for lx in (-4.0, 0.0, 4.0):
        for ly in (-2.0, 2.0):
            kb.add_light((lx, ly, z_fl + 3.15), (1.0, 0.94, 0.84), 2600.0, radius=8.0, kind="interior_ceiling")
    kb.add_socket("airlock_entry", (-2.0, -6.15, z_fl), (0, -1, 0), "door")
    kb.add_socket("ramp_bottom", (-2.0, -12.0, 0.0), (0, -1, 0), "walkway")
    kb.add_interior_room("airlock_vestibule", (-7.8, -5.8, z_fl), (0.0, -2.0, z_roof))
    kb.add_interior_room("main_control_hall", (-3.8, -5.8, z_fl), (7.8, 5.8, z_roof))
    kb.add_walk_path([
        (-2.0, -12.0, 0.0), (-2.0, -8.0, z_fl), (-2.0, -6.0, z_fl),
        (-2.0, -2.0, z_fl), (-1.0, 0.0, z_fl), (4.2, 0.0, z_fl), (4.2, 2.8, z_fl),
    ])


def build_foundation_deck(kb: IndKitBuilder) -> None:
    """Heavy Terraced Concrete & Steel Foundation Deck (~24 x 24 x 5 m deep skirt, ~12k-18k tris)."""
    # Deep battered concrete retaining base w/ concrete counterfort buttresses
    kb.battered_oct_plinth(0.0, 0.0, -5.0, -0.46, 26.0, 26.0, 24.0, 24.0, 1.8, 1.2, "loc_concrete_deck", bucket="chunky")
    for sgn in (-1.0, 1.0):
        for off in (-7.2, 0.0, 7.2):
            kb.prism_yz([(sgn * 11.8, -0.46), (sgn * 12.45, -0.65), (sgn * 13.3, -5.0), (sgn * 11.8, -5.0)],
                        off - 0.36, off + 0.36, "loc_concrete_deck", bucket="chunky")
            kb.prism_xz([(sgn * 11.8, -0.46), (sgn * 12.45, -0.65), (sgn * 13.3, -5.0), (sgn * 11.8, -5.0)],
                        off - 0.36, off + 0.36, "loc_concrete_deck", bucket="chunky")

    # Left & Right Walkable Concrete Deck Halves flanking Recessed Central Utility Pipe Trench
    for side in (-1.0, 1.0):
        x0, x1 = (1.55, 12.0) if side > 0 else (-12.0, -1.55)
        kb.box(x0, -12.0, -0.46, x1, 12.0, 0.0, "loc_concrete_deck", bucket="chunky")
        kb.add_collider_box(x0, -12.0, -0.46, x1, 12.0, 0.0)
        # Perimeter steel bumper curb + hazard trim strip
        cx_curb = side * 11.72
        kb.box(cx_curb - 0.28, -11.4, 0.0, cx_curb + 0.28, 11.4, 0.24, "ind_charcoal_frame", bucket="chunky")
        kb.hazard_trim_strip(cx_curb - 0.14, -11.2, 0.23, cx_curb + 0.14, 11.2, 0.27)
        # Trench steel rim curb + yellow safety edge
        tx = side * 1.56
        kb.box(tx - 0.10, -11.8, -0.04, tx + 0.10, 11.8, 0.05, "loc_trim_arch", bucket="frame", trim_band=2)
        kb.box(tx + side * 0.14 - 0.05, -11.8, -0.01, tx + side * 0.14 + 0.05, 11.8, 0.02, "ind_hazard_yellow", bucket="fine")

    # Recessed Utility Trench w/ Triple Flanged Pipes & Perforated Steel Grating Bridges (trim_band=6!)
    kb.box(-1.55, -12.0, -0.52, 1.55, 12.0, -0.42, "ind_asphalt_trench", bucket="raw")
    for px, rad, pmat in ((-0.78, 0.16, "ind_pipe_rust"), (0.0, 0.21, "ind_charcoal_frame"), (0.78, 0.15, "ind_forge_copper")):
        kb.heavy_pipe_run([(px, -11.8, -0.22), (px, 11.8, -0.22)], radius=rad, segs=16, mat=pmat)
    for yy in (-7.2, 0.0, 7.2):
        kb.box(-1.56, yy - 1.45, -0.08, 1.56, yy + 1.45, 0.02, "loc_trim_arch", bucket="plate", trim_band=6)
        kb.add_collider_box(-1.56, yy - 1.45, -0.08, 1.56, yy + 1.45, 0.02)
        for dy in (-1.45, 1.45):
            kb.box(-1.56, yy + dy - 0.06, -0.06, 1.56, yy + dy + 0.06, 0.03, "ind_charcoal_frame", bucket="frame")

    # Crisp North & South Diagonal White/Black Hazard Threshold Aprons (trim_band=0)
    kb.hazard_trim_strip(-5.4, -11.7, -0.01, 5.4, -9.5, 0.025, white_stripes=True)
    kb.hazard_trim_strip(-5.4,  9.5, -0.01, 5.4, 11.7, 0.025, white_stripes=True)

    # 4 Corner Heavy Pedestals w/ Protective Bollards
    for sx in (-10.8, 10.8):
        for sy in (-10.8, 10.8):
            kb.chamfer_box(sx - 0.62, sy - 0.62, 0.0, sx + 0.62, sy + 0.62, 0.30, 0.14, "ind_charcoal_frame", bucket="chunky")
            kb.chamfer_box(sx - 0.44, sy - 0.44, 0.29, sx + 0.44, sy + 0.44, 0.35, 0.08, "ind_hazard_yellow", bucket="fine")
            kb.add_socket(f"bollard_{'n' if sy > 0 else 's'}{'e' if sx > 0 else 'w'}", (sx, sy, 0.35), (0, 0, 1), "floodlight")

    kb.add_socket("deck_north", (0.0, 12.0, 0.0), (0, 1, 0), "deck")
    kb.add_socket("deck_south", (0.0, -12.0, 0.0), (0, -1, 0), "deck")
    kb.add_socket("deck_east", (12.0, 0.0, 0.0), (1, 0, 0), "deck")
    kb.add_socket("deck_west", (-12.0, 0.0, 0.0), (-1, 0, 0), "deck")
    kb.add_walk_path([(0.0, -12.0, 0.0), (0.0, -7.2, 0.0), (6.0, -7.2, 0.0), (6.0, 7.2, 0.0), (0.0, 7.2, 0.0), (0.0, 12.0, 0.0)])


def build_cargo_yard_pad(kb: IndKitBuilder) -> None:
    """High-Detail Freight Cargo Yard Pad (~18.6 x 14.6 x 7.2 m, ~20k-30k tris).

    Features 4 corrugated ISO shipping containers w/ corner twist-locks & cam-lock doors,
    heavy flanged I-beam overhead gantry crane w/ motorized winch trolley & lifting spreader,
    ribbed 55-gallon chemical drums, strapped crates on pallets, and dual floodlight towers!
    """
    # 1. Battered Concrete Pad Foundation (-3.0 to 0.0 m) w/ Perimeter Curbs & Hazard Threshold
    kb.battered_oct_plinth(0.0, 0.0, -3.0, -0.04, 18.8, 14.8, 18.0, 14.0, 0.95, 0.75, "loc_concrete_deck", bucket="chunky")
    kb.box(-8.6, -6.6, -0.04, 8.6, 6.6, 0.02, "ind_concrete_dark", bucket="plate")
    kb.hazard_trim_strip(-5.0, -6.25, 0.0, 5.0, -4.85, 0.035, white_stripes=True)
    for sy in (-6.50, 6.50):
        kb.box(-8.4, sy - 0.12, 0.0, 8.4, sy + 0.12, 0.04, "ind_hazard_yellow", bucket="fine")
    for sx in (-8.50, 8.50):
        kb.box(sx - 0.12, -6.4, 0.0, sx + 0.12, 6.4, 0.04, "ind_hazard_yellow", bucket="fine")

    # 2. Four High-Detail Corrugated ISO Shipping Containers
    kb.push_tf((-4.65, 2.25, 0.02), (0.0, 0.0, 4.0))
    kb.iso_shipping_container(6.10, 2.48, 2.62, mat_body="ind_ochre_cargo", stencil_u=(0.50, 0.68))
    kb.pop_xform()
    kb.push_tf((-4.55, -0.90, 0.02), (0.0, 0.0, -2.0))
    kb.iso_shipping_container(6.00, 2.46, 2.62, mat_body="ind_olive_cargo", stencil_u=(0.68, 0.85))
    kb.pop_xform()
    kb.push_tf((-4.80, 1.15, 2.64), (0.0, 0.0, 8.0))
    kb.iso_shipping_container(5.20, 2.44, 2.48, mat_body="ind_bluegrey_cargo", stencil_u=(0.34, 0.49))
    kb.pop_xform()
    kb.push_tf((4.65, 3.65, 0.02), (0.0, 0.0, 0.0))
    kb.iso_shipping_container(5.40, 2.48, 2.60, mat_body="ind_forge_copper", stencil_u=(0.01, 0.16))
    kb.pop_xform()

    # 3. Heavy Flanged I-Beam Overhead Gantry Crane w/ Motorized Trolley, Winch Drum & Spreader Beam
    gx, gy = 3.60, -1.25
    span_x = 6.90
    g_h = 6.05
    for sx in (-1.0, 1.0):
        lx = gx + sx * (span_x * 0.5)
        # Bogie rail truck base w/ wheels
        kb.chamfer_box(lx - 0.38, gy - 1.55, 0.02, lx + 0.38, gy + 1.55, 0.38, 0.08, "ind_charcoal_frame", bucket="chunky")
        kb.add_collider_box(lx - 0.38, gy - 1.55, 0.02, lx + 0.38, gy + 1.55, 0.38)
        for wy_w in (-1.15, 1.15):
            kb.cylinder((lx - 0.42, gy + wy_w, 0.18), (lx + 0.42, gy + wy_w, 0.18), 0.18, 0.18, segs=16, mat="ind_metal_bright", bucket="fine")
        # Splayed flanged steel I-beam A-frame legs + cross-ties + gussets
        kb.i_beam((lx, gy - 1.25, 0.34), (lx, gy - 0.22, g_h), depth=0.30, flange_w=0.24, web_t=0.06, flange_t=0.05)
        kb.i_beam((lx, gy + 1.25, 0.34), (lx, gy + 0.22, g_h), depth=0.30, flange_w=0.24, web_t=0.06, flange_t=0.05)
        kb.i_beam((lx, gy - 0.85, 2.25), (lx, gy + 0.85, 2.25), depth=0.20, flange_w=0.16, web_t=0.05, flange_t=0.04)
        kb.i_beam((lx, gy - 0.50, 4.15), (lx, gy + 0.50, 4.15), depth=0.20, flange_w=0.16, web_t=0.05, flange_t=0.04)
        kb.box_c(lx, gy, g_h, 0.52, 0.82, 0.64, "ind_charcoal_frame", bucket="plate")
    # Overhead box girder bridge w/ hazard fascia & maintenance railing
    kb.box(gx - span_x * 0.5 - 0.8, gy - 0.32, g_h - 0.22, gx + span_x * 0.5 + 0.8, gy + 0.32, g_h + 0.42, "ind_hazard_yellow", bucket="plate")
    kb.box(gx - span_x * 0.5 - 0.85, gy - 0.36, g_h + 0.40, gx + span_x * 0.5 + 0.85, gy + 0.36, g_h + 0.52, "ind_charcoal_frame", bucket="frame")
    kb.box(gx - span_x * 0.5 - 0.85, gy - 0.36, g_h - 0.32, gx + span_x * 0.5 + 0.85, gy + 0.36, g_h - 0.20, "ind_charcoal_frame", bucket="frame")
    kb.hazard_trim_strip(gx - 2.6, gy - 0.35, g_h - 0.14, gx + 2.6, gy - 0.31, g_h + 0.34, white_stripes=False)
    # Motorized winch trolley carriage + coiled drum + twin cables + spreader lifting beam
    tx = gx - 0.55
    kb.chamfer_box(tx - 0.65, gy - 0.48, g_h - 0.72, tx + 0.65, gy + 0.48, g_h - 0.22, 0.06, "ind_charcoal_frame", bucket="frame")
    kb.cylinder((tx - 0.45, gy, g_h - 0.50), (tx + 0.45, gy, g_h - 0.50), 0.20, 0.20, segs=18, mat="ind_metal_bright", bucket="fine")
    for dx in (-0.42, 0.42):
        kb.cylinder((tx + dx, gy, g_h - 0.72), (tx + dx, gy, 4.18), 0.024, 0.024, segs=8, mat="ind_metal_bright", bucket="fine")
    kb.chamfer_box(tx - 1.15, gy - 0.28, 3.98, tx + 1.15, gy + 0.28, 4.22, 0.05, "ind_forge_copper", bucket="frame")
    for hx in (-0.95, 0.95):
        kb.box_c(tx + hx, gy, 3.82, 0.18, 0.20, 0.30, "ind_charcoal_frame", bucket="fine")

    # 4. Strapped Cargo Crates on Slotted Pallet + Ribbed 24-Segment 55-Gallon Chemical Drums
    kb.box(1.80, -2.15, 0.02, 4.25, -0.30, 0.20, "ind_charcoal_frame", bucket="frame")
    kb.add_collider_box(1.80, -2.15, 0.02, 4.25, -0.30, 1.25)
    for cx_b, cy_b, sx_b, sy_b, sz_b, cmat in (
        (2.55, -1.22, 1.18, 1.26, 1.02, "ind_ochre_cargo"),
        (3.68, -1.35, 0.88, 0.94, 0.78, "ind_titanium_warm"),
    ):
        kb.chamfer_box(cx_b - sx_b * 0.5, cy_b - sy_b * 0.5, 0.20, cx_b + sx_b * 0.5, cy_b + sy_b * 0.5, 0.20 + sz_b, 0.06, cmat, bucket="plate")
        # Strapping bands
        for ox in (-sx_b * 0.28, sx_b * 0.28):
            kb.box(cx_b + ox - 0.03, cy_b - sy_b * 0.52, 0.20, cx_b + ox + 0.03, cy_b + sy_b * 0.52, 0.22 + sz_b, "ind_charcoal_frame", bucket="fine")
    # Ribbed smooth 24-seg steel drums w/ rolling hoops & bung caps
    for dx, dy, dmat in ((-6.8, -3.4, "ind_forge_copper"), (-6.0, -3.5, "ind_bluegrey_cargo"),
                         (-6.4, -4.15, "ind_hazard_yellow"), (-5.5, -4.1, "ind_slate_armor")):
        kb.smooth_cylinder(dx, dy, 0.02, 0.98, 0.30, 0.30, segs=24, mat=dmat, bucket="plate")
        for rz in (0.04, 0.34, 0.66, 0.95):
            kb.smooth_cylinder(dx, dy, rz - 0.022, rz + 0.022, 0.322, 0.322, segs=24, mat="ind_metal_bright", bucket="fine")
        kb.smooth_cylinder(dx + 0.14, dy, 0.97, 1.02, 0.045, 0.045, segs=10, mat="ind_charcoal_frame", bucket="fine", cyl_uv=False)

    # 5. Dual High-Detail Floodlight Masts
    kb.push_tf((-8.15, 5.75, 0.02), (0.0, 0.0, -135.0))
    kb.floodlight_mast(height=6.8)
    kb.pop_xform()
    kb.push_tf((8.15, 5.75, 0.02), (0.0, 0.0, 135.0))
    kb.floodlight_mast(height=6.8)
    kb.pop_xform()

    kb.add_socket("yard_south", (0.0, -7.0, 0.0), (0, -1, 0), "road")
    kb.add_socket("yard_east", (9.0, 0.0, 0.0), (1, 0, 0), "road")
    kb.add_walk_path([(0.0, -7.0, 0.0), (0.0, -3.5, 0.0), (3.0, -3.5, 0.0), (7.5, -3.5, 0.0), (7.5, 0.0, 0.0)])


def build_landing_pad_medium(kb: IndKitBuilder) -> None:
    """High-Detail Medium Industrial Landing Pad (~38 x 38 x 4.5 m skirt, ~24k-32k tris).

    Features deep battered octagonal concrete skirt w/ buttresses, heavy bolted steel pad deck,
    48-seg recessed circular blast-deflector exhaust trench w/ angled deflector louvers, crisp
    H-ring & chevron markings, 4 caged approach beacon pylons, 3 ribbed hydraulic blast-deflector
    shield walls, detailed fueling umbilical station w/ coiled hose reel, and East hazard ramp!
    """
    # 1. Deep Battered Octagonal Concrete Foundation (-4.5 to -0.18 m) w/ Heavy Buttresses
    kb.battered_oct_plinth(0.0, 0.0, -4.5, -0.16, 38.0, 38.0, 36.2, 36.2, 6.2, 5.6, "loc_concrete_deck", bucket="chunky")
    for side in (-1.0, 1.0):
        for off in (-8.5, 0.0, 8.5):
            kb.prism_xz([(side * 17.8, -0.20), (side * 18.6, -0.45), (side * 19.6, -4.5), (side * 17.8, -4.5)],
                        off - 0.65, off + 0.65, "loc_concrete_deck", bucket="chunky")
            kb.prism_yz([(side * 17.8, -0.20), (side * 18.6, -0.45), (side * 19.6, -4.5), (side * 17.8, -4.5)],
                        off - 0.65, off + 0.65, "loc_concrete_deck", bucket="chunky")

    # 2. Layered Walkable Octagonal Pad Surface + 48-Seg Circular Blast-Deflector Trench
    kb.battered_oct_plinth(0.0, 0.0, -0.16, -0.02, 36.0, 36.0, 35.8, 35.8, 5.6, 5.5, "ind_concrete_dark", bucket="plate")
    kb.smooth_ring(0.0, 0.0, -0.02, 0.02, 12.2, 16.6, segs=48, mat="loc_industrial_steel", bucket="plate")
    kb.smooth_cylinder(0.0, 0.0, -0.02, 0.02, 10.2, 10.2, segs=48, mat="loc_industrial_steel", bucket="plate", cyl_uv=False)
    # Recessed blast trench bottom + 48 individually modelled angled steel blast-deflector louver bars!
    kb.smooth_ring(0.0, 0.0, -0.06, -0.005, 10.15, 12.25, segs=48, mat="ind_asphalt_trench", bucket="raw")
    kb.smooth_ring(0.0, 0.0, -0.02, 0.015, 10.20, 12.20, segs=48, mat="loc_trim_arch", bucket="plate", trim_band=6)
    for i in range(36):
        a = 2.0 * math.pi * i / 36.0
        kb.push_tf((math.cos(a) * 11.2, math.sin(a) * 11.2, 0.018), (0.0, 0.0, math.degrees(a)))
        kb.box(-0.98, -0.08, -0.014, 0.98, 0.08, 0.016, "ind_metal_bright", bucket="fine")
        kb.pop_xform()

    # 3. Bold Pad Markings + Flush PAD A Stencils + Recessed Tie-Down Pockets
    for i in range(24):
        if i % 2 == 0:
            a = 2.0 * math.pi * i / 24.0
            kb.push_tf((math.cos(a) * 13.45, math.sin(a) * 13.45, 0.026), (0.0, 0.0, math.degrees(a)))
            kb.box(-0.28, -1.12, -0.008, 0.28, 1.12, 0.012, "ind_hazard_yellow", bucket="fine")
            kb.pop_xform()
    kb.smooth_ring(0.0, 0.0, 0.016, 0.036, 7.45, 8.05, segs=48, mat="ind_titanium_warm", bucket="fine")
    kb.box(-2.95, -3.45, 0.018, -1.85, 3.45, 0.038, "ind_hazard_yellow", bucket="fine")
    kb.box( 1.85, -3.45, 0.018,  2.95, 3.45, 0.038, "ind_hazard_yellow", bucket="fine")
    kb.box(-2.60, -0.55, 0.018,  2.60, 0.55, 0.038, "ind_hazard_yellow", bucket="fine")
    # PAD A Stencil Decal Plate (oriented upright when approached/viewed from South -Y!) + Cardinal Chevrons
    kb.box(-1.60, -6.20, 0.017, 1.60, -4.90, 0.035, "loc_trim_arch", bucket="fine", trim_band=8, trim_u=(0.34, 0.49))
    for i in range(4):
        kb.push_tf((0.0, 0.0, 0.026), (0.0, 0.0, i * 90.0))
        kb.box(14.95, -1.80, -0.006, 15.50, 1.80, 0.012, "ind_hazard_yellow", bucket="fine")
        kb.push_tf((14.45, -1.0, 0.0), (0.0, 0.0, 35.0))
        kb.box(-0.90, -0.22, -0.006, 0.90, 0.22, 0.012, "ind_titanium_warm", bucket="fine")
        kb.pop_xform()
        kb.push_tf((14.45, 1.0, 0.0), (0.0, 0.0, -35.0))
        kb.box(-0.90, -0.22, -0.006, 0.90, 0.22, 0.012, "ind_titanium_warm", bucket="fine")
        kb.pop_xform()
        kb.pop_xform()

    # 4. 4 Armored Approach Beacon Pylons w/ Roll-Cage Hoops & Glowing Lens Cores
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            px, py = sx * 14.2, sy * 14.2
            kb.battered_oct_plinth(px, py, 0.0, 1.65, 1.68, 1.68, 1.18, 1.18, 0.28, 0.22, "ind_charcoal_frame", bucket="chunky")
            kb.chamfer_box(px - 0.78, py - 0.78, 0.68, px + 0.78, py + 0.78, 1.06, 0.20, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.01, 0.48))
            kb.smooth_cylinder(px, py, 1.65, 2.48, 0.18, 0.14, segs=18, mat="ind_metal_bright", bucket="frame")
            kb.smooth_cylinder(px, py, 2.48, 2.94, 0.26, 0.22, segs=20, mat="loc_emissive_amber", bucket="raw", cyl_uv=False)
            # Protective roll-cage bars around beacon lens
            for ca in (0.0, 90.0, 180.0, 270.0):
                ar = math.radians(ca)
                kb.cylinder((px + math.cos(ar) * 0.32, py + math.sin(ar) * 0.32, 2.38),
                            (px + math.cos(ar) * 0.30, py + math.sin(ar) * 0.30, 3.04), 0.024, 0.024, segs=6, mat="ind_charcoal_frame", bucket="fine")
            kb.smooth_ring(px, py, 2.98, 3.08, 0.26, 0.34, segs=18, mat="ind_charcoal_frame", bucket="fine")
            kb.add_light((px, py, 3.12), (1.0, 0.56, 0.10), 3400.0, radius=16.0, kind="pad_beacon")

    # 5. 3 Angled Ribbed Hydraulic Blast-Deflector Shield Walls (+Y Edge)
    for bx in (-6.5, 0.0, 6.5):
        kb.push_tf((bx, 16.55, 0.0))
        kb.push_tf((0.0, 0.0, 0.0), (-22.0, 0.0, 0.0))
        kb.chamfer_box(-2.95, -0.22, 0.0, 2.95, 0.22, 3.25, 0.08, "ind_slate_armor", bucket="plate")
        kb.add_collider_box(-2.95, -0.22, 0.0, 2.95, 0.22, 3.25)
        # Deflector cooling louvers & heavy vertical armor ribs
        kb.box(-2.65, -0.25, 0.55, 2.65, -0.18, 2.45, "loc_trim_arch", bucket="frame", trim_band=1)
        for rx in (-2.5, -1.25, 0.0, 1.25, 2.5):
            kb.box(rx - 0.10, -0.32, 0.10, rx + 0.10, 0.26, 3.20, "ind_charcoal_frame", bucket="frame")
        kb.hazard_trim_strip(-2.85, -0.28, 2.75, 2.85, -0.16, 3.16, white_stripes=False)
        kb.pop_xform()
        # Rear hydraulic tilt pistons & flanged A-frame braces
        for rx in (-2.1, 0.0, 2.1):
            kb.i_beam((rx, 1.25, 0.0), (rx, -0.10, 2.45), depth=0.22, flange_w=0.18, web_t=0.05, flange_t=0.04)
            kb.cylinder((rx, 0.85, 0.05), (rx, 0.25, 1.55), 0.08, 0.08, segs=12, mat="ind_metal_bright", bucket="fine")
        kb.pop_xform()

    # 6. High-Detail Fueling Umbilical Cabinet & Coiled Hose Reel Station (West Apron)
    kb.push_tf((-16.25, 0.0, 0.0))
    kb.chamfer_box(-0.88, -1.95, 0.0, 0.88, 1.95, 2.55, 0.12, "ind_charcoal_frame", bucket="plate")
    kb.add_collider_box(-0.88, -1.95, 0.0, 0.88, 1.95, 2.55)
    kb.box(0.84, -1.72, 1.80, 0.94, 1.72, 2.15, "ind_forge_copper", bucket="frame")
    kb.box(0.84, -1.55, 0.52, 0.96, -0.35, 1.62, "ind_titanium_warm", bucket="frame")
    kb.box(0.95, -1.38, 1.05, 0.99, -0.52, 1.48, "loc_emissive_cyan", bucket="raw")
    # High-segment hose reel drum w/ rolled fuel hose ribs & shutoff valve
    kb.push_tf((0.90, 0.85, 1.18), (0.0, 90.0, 0.0))
    kb.smooth_cylinder(0.0, 0.0, 0.0, 0.48, 0.56, 0.56, segs=28, mat="ind_hazard_yellow", bucket="frame")
    for hz in (0.08, 0.16, 0.24, 0.32, 0.40):
        kb.smooth_cylinder(0.0, 0.0, hz - 0.032, hz + 0.032, 0.50, 0.50, segs=28, mat="ind_asphalt_trench", bucket="fine")
    kb.pop_xform()
    kb.handwheel_valve((0.92, 0.0, 0.95), (1, 0, 0), radius=0.18)
    kb.heavy_pipe_run([(-0.85, -1.2, 0.62), (-1.95, -1.2, 0.62)], radius=0.22, segs=16)
    kb.pop_xform()

    # 7. Wide Diagonal Hazard-Striped Access Ramp Apron (+X Edge)
    kb.box(17.8, -5.3, -4.5, 21.0, 5.3, 0.0, "loc_concrete_deck", bucket="chunky")
    kb.add_collider_box(17.8, -5.3, -4.5, 21.0, 5.3, 0.0)
    kb.hazard_trim_strip(18.0, -4.9, -0.01, 20.6, 4.9, 0.03, white_stripes=True)
    for sy in (-5.2, 5.2):
        kb.box(17.8, sy - 0.22, 0.0, 21.0, sy + 0.22, 0.34, "ind_charcoal_frame", bucket="chunky")
        kb.box(17.9, sy - 0.10, 0.33, 20.9, sy + 0.10, 0.38, "ind_hazard_yellow", bucket="fine")

    kb.add_socket("pad_ramp_east", (21.0, 0.0, 0.0), (1, 0, 0), "road")
    kb.add_socket("pad_fuel_west", (-18.2, -1.2, 0.62), (-1, 0, 0), "pipe")
    kb.add_walk_path([(21.0, 0.0, 0.0), (14.5, 0.0, 0.0), (0.0, 0.0, 0.0), (-14.5, 0.0, 0.0)])


# ===========================================================================
# TIER-3 COMPOUND ASSEMBLY (Site Terraces + Pipe Bridges + Instanced Tier-2 Modules!)
# ===========================================================================

COMPOUND_PLACEMENTS: list[tuple[str, tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]] = [
    # East Extraction Ridge (Z = +1.60 m): 3 Hero Thermal Derricks + Silos 01/02/03 + Auxiliary Dome
    ("ind_derrick_tower",         ( 22.4, -12.8, 1.60), (0.0, 0.0, -14.0), (1.0, 1.0, 1.0)),
    ("ind_derrick_tower",         ( 22.4,   3.6, 1.60), (0.0, 0.0, -14.0), (1.0, 1.0, 1.0)),
    ("ind_derrick_tower",         ( 22.4,  20.0, 1.60), (0.0, 0.0, -14.0), (1.0, 1.0, 1.0)),
    ("ind_vertical_silo_cluster", ( 11.6,   2.5, 1.60), (0.0, 0.0,   0.0), (1.0, 1.0, 1.0)),
    ("ind_pressure_dome_silo",    ( 11.2,  24.2, 1.60), (0.0, 0.0,  90.0), (0.68, 0.68, 0.68)),
    # West Operations & Tank Farm Terrace (Z = 0.0 m): Walkable Ops Center + Cargo Yard (+0.10m curb!) + Twin Domes
    ("ind_ops_building_walkable", (-16.6, -13.5, 0.04), (0.0, 0.0,   0.0), (1.0, 1.0, 1.0)),
    ("ind_cargo_yard_pad",        (-33.6, -13.5, 0.12), (0.0, 0.0,  90.0), (1.0, 1.0, 1.0)),
    ("ind_pressure_dome_silo",    (-27.2,  10.8, 0.02), (0.0, 0.0,  10.0), (1.0, 1.0, 1.0)),
    ("ind_pressure_dome_silo",    (-25.2,  25.2, 0.02), (0.0, 0.0, -10.0), (1.0, 1.0, 1.0)),
    # Connected Medium Industrial Landing Pad on West Flank (East ramp meets X = -41.0 flush, +0.06m -> zero z-fight!)
    ("ind_landing_pad_medium",    (-61.5,  12.0, 0.06), (0.0, 0.0,   0.0), (1.0, 1.0, 1.0)),
]


def build_compound_infrastructure(kb: IndKitBuilder) -> None:
    """Builds multi-terrace concrete decks, spine roadway, gusseted pipe bridges, stairs, buffer tanks & floodlights."""
    # 1. Central Spine Haulage Roadway (X in [-6.5, +6.5], Y in [-30, +31], Z = 0.0)
    kb.battered_oct_plinth(0.0, 0.5, -5.0, -0.04, 14.6, 62.5, 13.0, 61.0, 1.4, 1.0, "loc_concrete_deck", bucket="chunky")
    kb.box(-5.3, -29.2, -0.04, 5.3, 30.2, 0.02, "ind_asphalt_trench", bucket="plate")
    # Recessed center utility cable trench w/ perforated steel grating runner along road spine!
    kb.box(-1.05, -26.0, 0.01, 1.05, 26.5, 0.12, "loc_trim_arch", bucket="plate", trim_band=6)
    for sx in (-1.08, 1.08):
        kb.box(sx - 0.08, -26.0, 0.01, sx + 0.08, 26.5, 0.14, "ind_charcoal_frame", bucket="frame")
    for hy in (-25.5, -2.5, 22.8):
        kb.hazard_trim_strip(-4.8, hy - 1.8, 0.015, 4.8, hy + 1.8, 0.045, white_stripes=True)
    for sx in (-4.85, 4.85):
        kb.box(sx - 0.10, -28.0, 0.015, sx + 0.10, 29.0, 0.035, "ind_titanium_warm", bucket="fine")

    # 2. East Elevated Extraction Terrace (X in [+6.2, +30.0], Y in [-27.5, +31.0], Z = +1.60 m!)
    kb.battered_oct_plinth(18.1, 1.75, -5.0, 1.56, 25.4, 60.2, 23.8, 58.5, 1.8, 1.4, "loc_concrete_deck", bucket="chunky")
    kb.box(6.6, -26.8, 1.56, 29.4, 30.2, 1.62, "ind_concrete_dark", bucket="plate")
    kb.hazard_trim_strip(6.32, -26.6, 1.60, 6.64, 29.8, 1.76)
    kb.hazard_trim_strip(6.6, -27.2, 1.60, 29.2, -26.85, 1.76)
    # Concrete buttress ribs along retaining wall facing roadway
    for ry in range(-24, 30, 6):
        kb.prism_xz([(5.8, 0.0), (6.5, 0.0), (6.5, 1.60), (6.1, 1.60)], float(ry) - 0.35, float(ry) + 0.35, "loc_concrete_deck", bucket="chunky")
    # Grated industrial access staircase climbing from Central Spine up to East Terrace (Y = -18.5)
    kb.push_tf((6.2, -18.5, 0.0), (0.0, 0.0, -90.0))
    kb.industrial_staircase(width=2.6, rise=1.62, run=3.1, steps=8)
    kb.pop_xform()

    # Forward-East Generator / Equipment Yard Containers
    kb.push_tf((13.8, -23.6, 1.62), (0.0, 0.0, 0.0))
    kb.iso_shipping_container(4.8, 2.38, 2.40, mat_body="ind_forge_copper", stencil_u=(0.50, 0.68))
    kb.pop_xform()
    kb.push_tf((10.6, -23.6, 1.62), (0.0, 0.0, 90.0))
    kb.iso_shipping_container(3.6, 2.20, 2.20, mat_body="ind_slate_armor", stencil_u=(0.68, 0.85))
    kb.pop_xform()

    # 3. West Operations & Tank Farm Terrace (X in [-41.2, -6.2], Y in [-29.5, +32.5], Z = 0.0 m)
    kb.battered_oct_plinth(-23.7, 1.5, -5.0, -0.04, 36.8, 63.6, 35.0, 62.0, 2.4, 1.8, "loc_concrete_deck", bucket="chunky")
    kb.box(-40.6, -28.8, -0.04, -6.8, 31.8, 0.02, "ind_concrete_dark", bucket="plate")
    kb.hazard_trim_strip(-41.0, -28.0, 0.02, -40.65, 30.8, 0.22)
    kb.hazard_trim_strip(-40.6, -29.2, 0.02, -7.2, -28.85, 0.22)

    # Trio of Smooth 32-Seg Process Buffer Tanks + Pump Manifold Skid
    for bx in (-16.2, -13.2, -10.2):
        kb.smooth_cylinder(bx, 4.4, 0.02, 0.48, 1.32, 1.24, segs=32, mat="loc_concrete_deck", bucket="chunky", collide=True)
        kb.smooth_cylinder(bx, 4.4, 0.48, 4.55, 1.18, 1.18, segs=32, mat="ind_titanium_warm", bucket="plate", collide=True)
        kb.bolted_flange(bx, 4.4, 2.55, 1.18, 1.28, height=0.22, n_bolts=12, segs=32)
        kb.smooth_cylinder(bx, 4.4, 3.65, 4.02, 1.22, 1.22, segs=32, mat="ind_forge_copper", bucket="frame")
        kb.smooth_dome(bx, 4.4, 4.54, 1.18, 0.56, segs=32, rings=7, mat="ind_charcoal_frame", bucket="plate")
    kb.heavy_pipe_run([(-18.5, 4.4, 1.65), (-8.2, 4.4, 1.65), (-8.2, 10.8, 1.65), (-19.5, 10.8, 1.65)], radius=0.24, segs=16)
    kb.handwheel_valve((-8.2, 7.6, 1.65), (1, 0, 0), radius=0.24)

    # 4. Twin Heavy Gusseted Overhead Steel Pipe Bridges w/ Perforated Walkways & Triple Flanged Pipes!
    for by in (12.0, 21.2):
        for sx in (-6.8, 6.8):
            for dy in (-0.88, 0.88):
                kb.i_beam((sx, by + dy, 0.0), (sx, by + dy, 6.75), depth=0.34, flange_w=0.26, web_t=0.07, flange_t=0.06)
                kb.add_collider_box(sx - 0.25, by + dy - 0.25, 0.0, sx + 0.25, by + dy + 0.25, 6.75)
            kb.cylinder((sx, by - 0.88, 1.1), (sx, by + 0.88, 3.8), 0.075, 0.075, segs=8, mat="ind_charcoal_frame", bucket="fine")
            kb.cylinder((sx, by + 0.88, 3.8), (sx, by - 0.88, 6.2), 0.075, 0.075, segs=8, mat="ind_charcoal_frame", bucket="fine")
        # Spanning truss girders (trim_band=2) + perforated catwalk deck (trim_band=6) + hazard fascia
        kb.box(-18.8, by - 0.96, 6.08, 14.8, by + 0.96, 6.56, "loc_trim_arch", bucket="frame", trim_band=2)
        kb.box(-18.6, by - 0.84, 6.54, 14.6, by + 0.84, 6.62, "loc_trim_arch", bucket="plate", trim_band=6)
        kb.hazard_trim_strip(-6.6, by - 1.00, 6.18, 6.6, by - 0.94, 6.46, white_stripes=False)
        for dy_p, r_p, pmat in ((-0.54, 0.24, "ind_pipe_rust"), (0.0, 0.30, "ind_charcoal_frame"), (0.54, 0.20, "ind_forge_copper")):
            kb.heavy_pipe_run([(-20.0, by + dy_p, 6.95), (14.6, by + dy_p, 6.95)], radius=r_p, segs=16, mat=pmat, u_clamps=True)

    # 5. Perimeter High-Detail Floodlight Masts
    flood_spots = [
        (-5.6, -28.4, 0.02, 15.0),
        ( 5.6, -28.4, 0.02, -15.0),
        (28.2, -25.0, 1.62, -145.0),
        (28.2,  28.6, 1.62, -135.0),
        (-39.6, -27.2, 0.02, 45.0),
        (-39.6,  30.2, 0.02, -45.0),
    ]
    for fx, fy, fz, fyaw in flood_spots:
        kb.push_tf((fx, fy, fz), (0.0, 0.0, fyaw))
        kb.floodlight_mast(height=7.5)
        kb.pop_xform()

    kb.add_socket("compound_road_south", (0.0, -30.0, 0.0), (0, -1, 0), "road")
    kb.add_socket("compound_road_north", (0.0, 31.0, 0.0), (0, 1, 0), "road")
    kb.add_walk_path([(0.0, -30.0, 0.0), (0.0, 0.0, 0.0), (0.0, 31.0, 0.0)])
    kb.add_walk_path([(0.0, -18.5, 0.0), (9.5, -18.5, 1.62), (9.5, 16.0, 1.62)])
    kb.add_walk_path([(0.0, -25.5, 0.0), (-18.6, -25.5, 0.0)])
    kb.add_walk_path([(-40.5, 12.0, 0.0), (-61.5, 12.0, 0.0)])


# ===========================================================================
# Registry, Tiered Assembly & GLB Export API
# ===========================================================================
INDIVIDUAL_BUILDERS = {
    "ind_derrick_tower": build_derrick_tower,
    "ind_pressure_dome_silo": build_pressure_dome_silo,
    "ind_vertical_silo_cluster": build_vertical_silo_cluster,
    "ind_ops_building_walkable": build_ops_building_walkable,
    "ind_foundation_deck": build_foundation_deck,
    "ind_cargo_yard_pad": build_cargo_yard_pad,
    "ind_landing_pad_medium": build_landing_pad_medium,
}

INDIVIDUAL_MODULES = list(INDIVIDUAL_BUILDERS.keys())


def _clone_and_transform(src_obj: bpy.types.Object, name: str, pos, rot_deg, scale) -> bpy.types.Object:
    mesh_copy = src_obj.data.copy()
    mesh_copy.name = name
    obj = bpy.data.objects.new(name, mesh_copy)
    obj.location = Vector(pos)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    obj.scale = Vector(scale)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _join_objects(objs: list[bpy.types.Object], final_name: str) -> bpy.types.Object:
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(objs) > 1:
        bpy.ops.object.join()
    res = bpy.context.view_layer.objects.active
    res.name = final_name
    res.data.name = final_name
    res.data.calc_loop_triangles()
    return res


def assemble_outpost_compound(
    built_vis: dict[str, bpy.types.Object],
    built_col: dict[str, bpy.types.Object],
    built_meta: dict[str, dict[str, Any]],
    load_textures: bool = True,
) -> tuple[bpy.types.Object, bpy.types.Object, dict[str, Any]]:
    """Assembles Tier-3 `ind_outpost_compound` by instancing finished Tier-2 modules onto site infrastructure."""
    kb = IndKitBuilder("ind_outpost_compound_infra")
    build_compound_infrastructure(kb)
    infra_vis, infra_col, infra_meta = kb.finish(load_textures=load_textures)

    vis_parts = [infra_vis]
    col_parts = [infra_col]
    composed_t2: dict[str, int] = {}
    all_lights = list(infra_meta["lights"])

    for idx, (mod_name, pos, rot_deg, scale) in enumerate(COMPOUND_PLACEMENTS):
        composed_t2[mod_name] = composed_t2.get(mod_name, 0) + 1
        vis_parts.append(_clone_and_transform(built_vis[mod_name], f"_cvis_{idx}_{mod_name}", pos, rot_deg, scale))
        col_parts.append(_clone_and_transform(built_col[mod_name], f"_ccol_{idx}_{mod_name}", pos, rot_deg, scale))
        # Transform child lights into compound space
        M = (
            Matrix.Translation(Vector(pos))
            @ Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
            @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
        )
        for lt in built_meta[mod_name].get("lights", []):
            lp = M @ Vector(lt["pos"])
            all_lights.append({**lt, "pos": [round(lp.x, 3), round(lp.y, 3), round(lp.z, 3)]})

    comp_vis = _join_objects(vis_parts, "ind_outpost_compound")
    comp_col = _join_objects(col_parts, "ind_outpost_compound_c")

    bb = [Vector(c) for c in comp_vis.bound_box]
    bmin = [round(min(v[i] for v in bb), 3) for i in range(3)]
    bmax = [round(max(v[i] for v in bb), 3) for i in range(3)]
    dims = [round(bmax[i] - bmin[i], 3) for i in range(3)]

    meta = {
        "name": "ind_outpost_compound",
        "glb": "ind_outpost_compound.glb",
        "collision_glb": "ind_outpost_compound_c.glb",
        "dimensions": dims,
        "bounds": {"min": bmin, "max": bmax},
        "triangles": len(comp_vis.data.loop_triangles),
        "collision_triangles": len(comp_col.data.loop_triangles),
        "materials": [m.name for m in comp_vis.data.materials if m is not None],
        "composed_tier2_modules": composed_t2,
        "sockets": infra_meta["sockets"],
        "walk_net": infra_meta["walk_net"],
        "interior_bounds": infra_meta["interior_bounds"],
        "lights": all_lights,
    }
    return comp_vis, comp_col, meta


def export_glb(obj: bpy.types.Object, filepath: str, export_materials: str = "EXPORT") -> None:
    scene = bpy.context.scene
    linked = obj.name in scene.collection.objects
    if not linked:
        scene.collection.objects.link(obj)
    try:
        if export_materials == "NONE":
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            bpy.ops.export_scene.gltf(
                filepath=filepath,
                export_format="GLB",
                use_selection=True,
                export_apply=True,
                export_yup=True,
                export_normals=True,
                export_texcoords=True,
                export_materials="NONE",
            )
        else:
            from loc_kit.geom import export_glb as geom_export_glb

            geom_export_glb(obj, filepath)
    finally:
        if not linked:
            scene.collection.objects.unlink(obj)


def build_and_export_all(out_dir: str, load_textures: bool = True) -> dict[str, Any]:
    """Builds all 7 Tier-2 modules + Tier-3 compound, exports GLBs + collision GLBs + industrial_kit.json."""
    os.makedirs(out_dir, exist_ok=True)
    manifest: dict[str, Any] = {
        "kit": "industrial_outpost_refinery_tier2",
        "version": 3,
        "pass": 2,
        "units": "meters",
        "up_axis": "Z",
        "textures_dir": "SourceAssets/generated/location_textures",
        "materials": {k: v["ue_mi"] for k, v in IND_MATERIAL_SPECS.items()},
        "modules": {},
    }
    built_vis: dict[str, bpy.types.Object] = {}
    built_col: dict[str, bpy.types.Object] = {}
    built_meta: dict[str, dict[str, Any]] = {}

    for name, fn in INDIVIDUAL_BUILDERS.items():
        kb = IndKitBuilder(name)
        fn(kb)
        vis_obj, col_obj, meta = kb.finish(load_textures=load_textures)

        vis_path = os.path.join(out_dir, f"{name}.glb")
        col_path = os.path.join(out_dir, f"{name}_c.glb")
        export_glb(vis_obj, vis_path, export_materials="PLACEHOLDER")
        export_glb(col_obj, col_path, export_materials="NONE")
        meta["glb_bytes"] = os.path.getsize(vis_path)
        meta["collision_glb_bytes"] = os.path.getsize(col_path)

        manifest["modules"][name] = meta
        built_vis[name] = vis_obj
        built_col[name] = col_obj
        built_meta[name] = meta
        # Unlink from scene while keeping datablocks alive for compound assembly & previews
        if vis_obj.name in bpy.context.scene.collection.objects:
            bpy.context.scene.collection.objects.unlink(vis_obj)
        if col_obj.name in bpy.context.scene.collection.objects:
            bpy.context.scene.collection.objects.unlink(col_obj)

        print(
            f"[industrial] {name:26s} | dims={meta['dimensions']}m | "
            f"tris={meta['triangles']:6d} | col={meta['collision_triangles']:4d} | "
            f"atomic={sum(meta['composed_atomic_parts'].values()):2d} | mats={len(meta['materials'])}"
        )

    # Assemble Tier-3 Compound from finished Tier-2 modules!
    comp_vis, comp_col, comp_meta = assemble_outpost_compound(built_vis, built_col, built_meta, load_textures=load_textures)
    comp_vis_path = os.path.join(out_dir, "ind_outpost_compound.glb")
    comp_col_path = os.path.join(out_dir, "ind_outpost_compound_c.glb")
    export_glb(comp_vis, comp_vis_path, export_materials="PLACEHOLDER")
    export_glb(comp_col, comp_col_path, export_materials="NONE")
    comp_meta["glb_bytes"] = os.path.getsize(comp_vis_path)
    comp_meta["collision_glb_bytes"] = os.path.getsize(comp_col_path)
    manifest["modules"]["ind_outpost_compound"] = comp_meta
    built_vis["ind_outpost_compound"] = comp_vis

    if comp_vis.name in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.unlink(comp_vis)
    if comp_col.name in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.unlink(comp_col)
    # Free collision meshes now that all collision GLBs are exported
    for cobj in list(built_col.values()) + [comp_col]:
        bpy.data.meshes.remove(cobj.data)

    print(
        f"[industrial] {'ind_outpost_compound':26s} | dims={comp_meta['dimensions']}m | "
        f"tris={comp_meta['triangles']:6d} | col={comp_meta['collision_triangles']:4d} | "
        f"mats={len(comp_meta['materials'])}"
    )

    manifest_path = os.path.join(out_dir, "industrial_kit.json")
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    print(f"[industrial] wrote manifest -> {manifest_path}")
    return {"manifest": manifest, "objects": built_vis}


if __name__ == "__main__":
    out = os.path.abspath(os.path.join(_PARENT_DIR, "..", "..", "SourceAssets", "generated", "loc_kit", "industrial"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_and_export_all(out, load_textures=False)

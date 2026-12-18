"""High-Detail Orbital Space Station Architectural Sub-Assembly Kit (Tier 2 — Pillar 2C).

Original Concord Frontier Orbital Architecture ("Highport" over Arden & "Anchorage"
in Brannoch's Rings): monumental ~650 m aerospace mega-engineering built with real
2048x2048 Tier-0 PBR textures (loc_industrial_steel, loc_white_cladding,
loc_curtain_glass + _emi, loc_trim_arch + _emi, loc_interior_finish), high-segment
smooth curved hulls (48-144 seg rings, 32-seg cryo spheres), crisp bevels, weighted
normals, Wear vertex colors, and a walkable multi-level Galleria Atrium Interior
composed directly with Pillar 2A's Tier-1 atomic architectural modules!

Tier-2 Modular Assemblies:
  1. stn_central_core       (~95 x 95 x 90 m)   Armored Nexus + Walkable Galleria Atrium
  2. stn_solar_sail_pair    (~28 x 60 x 195 m)  Twin Articulated Thermal-Radiator Wing Pylons
  3. stn_hab_ring_segment   (60 deg, R = 140 m) Curved Pressurized Habitation & Promenade Ring
  4. stn_docking_arm        (~26 x 185 x 22 m)  Space-Frame Boom, Twin Hangar Pod & Terminal Pad
  5. stn_ventral_fuel_mast  (~38 x 38 x 215 m)  Counter-Ring, 12 Cryo Spheres in Cages & Spire
  6. stn_assembled_orbital  (~650 m full station composed cleanly from all modular assemblies)
"""

from __future__ import annotations

import json
import math
import os
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import atomic as atomic_kit  # noqa: E402
from loc_kit.geom import (  # noqa: E402
    MATERIAL_SPECS as ATOMIC_MATERIAL_SPECS,
    TEX_DIR,
    KitBuilder,
    _load_image_cached,
    ensure_material as ensure_atomic_material,
    load_trim_bands,
)

# ---------------------------------------------------------------------------
# 2K PBR Station Material Library (Real 2048x2048 Tier-0 Textures + Variants)
# ---------------------------------------------------------------------------

STATION_MATERIAL_SPECS: Dict[str, dict] = {
    "stn_armor_charcoal": {
        "tex_set": "loc_industrial_steel",
        "uv_scale": 0.085,
        "tint": (0.56, 0.62, 0.70),
        "rough": 0.36,
        "metal": 0.80,
        "normal_strength": 1.10,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "stn_armor_slate": {
        "tex_set": "loc_industrial_steel",
        "uv_scale": 0.095,
        "tint": (0.84, 0.89, 0.96),
        "rough": 0.34,
        "metal": 0.74,
        "normal_strength": 1.10,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "stn_armor_titanium": {
        "tex_set": "loc_white_cladding",
        "uv_scale": 0.085,
        "tint": (0.86, 0.89, 0.93),
        "rough": 0.28,
        "metal": 0.44,
        "normal_strength": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocWhiteCladding",
    },
    "stn_truss_steel": {
        "tex_set": "loc_industrial_steel",
        "uv_scale": 0.22,
        "tint": (0.64, 0.70, 0.78),
        "rough": 0.40,
        "metal": 0.84,
        "normal_strength": 0.90,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "stn_radiator_carbon": {
        "tex_set": "loc_industrial_steel",
        "uv_scale": 0.14,
        "tint": (0.36, 0.40, 0.47),
        "rough": 0.32,
        "metal": 0.66,
        "normal_strength": 1.10,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "stn_cryo_chrome": {
        "tex_set": "loc_white_cladding",
        "uv_scale": 0.14,
        "tint": (0.86, 0.89, 0.93),
        "rough": 0.20,
        "metal": 0.92,
        "normal_strength": 0.70,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocWhiteCladding",
    },
    "stn_viewport_curtain": {
        "tex_set": "loc_curtain_glass",
        "uv_scale": 0.09,
        "tint": (0.94, 0.98, 1.04),
        "rough": 0.06,
        "metal": 0.22,
        "emissive": (1.0, 0.95, 0.88),
        "emi_strength": 4.4,
        "normal_strength": 0.90,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocCurtainGlass",
    },
    "stn_trim_mega": {
        "tex_set": "loc_trim_arch",
        "uv_scale": 1.0,
        "tint": (1.0, 1.0, 1.0),
        "rough": 0.40,
        "metal": 0.58,
        "emissive": (1.0, 1.0, 1.0),
        "emi_strength": 6.5,
        "normal_strength": 0.95,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocTrimArch",
    },
    "stn_radiator_glow": {
        "tex_set": "loc_trim_arch",
        "uv_scale": 1.0,
        "tint": (1.0, 0.96, 0.90),
        "rough": 0.36,
        "metal": 0.55,
        "emissive": (1.0, 0.68, 0.24),
        "emi_strength": 15.0,
        "normal_strength": 0.95,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocTrimArch",
    },
    "stn_interior_deck": {
        "tex_set": "loc_interior_finish",
        "uv_scale": 0.25,
        "tint": (0.88, 0.90, 0.92),
        "rough": 0.34,
        "metal": 0.14,
        "normal_strength": 0.85,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocInteriorFinish",
    },
    "stn_glass_panoramic": {
        "tex_set": None,
        "uv_scale": 1.0,
        "tint": (0.12, 0.26, 0.36),
        "rough": 0.02,
        "metal": 0.02,
        "alpha": 0.08,
        "ior": 1.32,
        "glass_shadow_bypass": True,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocCurtainGlass",
    },
    "stn_glow_amber": {
        "tex_set": None,
        "uv_scale": 1.0,
        "tint": (1.00, 0.50, 0.09),
        "rough": 0.18,
        "metal": 0.0,
        "emissive": (1.00, 0.46, 0.07),
        "emi_strength": 10.5,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocEmissive_Amber",
    },
    "stn_glow_cyan": {
        "tex_set": None,
        "uv_scale": 1.0,
        "tint": (0.20, 0.86, 1.00),
        "rough": 0.16,
        "metal": 0.0,
        "emissive": (0.22, 0.88, 1.00),
        "emi_strength": 8.5,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocEmissive_Cyan",
    },
    "stn_glow_warm": {
        "tex_set": None,
        "uv_scale": 1.0,
        "tint": (1.00, 0.86, 0.62),
        "rough": 0.18,
        "metal": 0.0,
        "emissive": (1.00, 0.84, 0.56),
        "emi_strength": 6.5,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocEmissive_Warm",
    },
    "stn_glow_red": {
        "tex_set": None,
        "uv_scale": 1.0,
        "tint": (1.00, 0.15, 0.08),
        "rough": 0.18,
        "metal": 0.0,
        "emissive": (1.00, 0.13, 0.06),
        "emi_strength": 14.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocEmissive_Beacon",
    },
}


def get_station_material(name: str, load_textures: bool = True) -> bpy.types.Material:
    """Returns a PBR material wired to Tier-0 2K textures (supports both stn_* and loc_* names)."""
    if name in ATOMIC_MATERIAL_SPECS:
        return ensure_atomic_material(name, load_textures=load_textures)

    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    spec = STATION_MATERIAL_SPECS[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tint = spec["tint"]
    alpha = spec.get("alpha", 1.0)
    mat.diffuse_color = (tint[0], tint[1], tint[2], alpha)
    mat.metallic = spec.get("metal", 0.0)
    mat.roughness = spec.get("rough", 0.5)

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (120, 0)

    bsdf.inputs["Base Color"].default_value = (tint[0], tint[1], tint[2], 1.0)
    bsdf.inputs["Metallic"].default_value = spec.get("metal", 0.0)
    bsdf.inputs["Roughness"].default_value = spec.get("rough", 0.5)
    if "ior" in spec and "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = spec["ior"]
    if alpha < 0.99:
        bsdf.inputs["Alpha"].default_value = alpha
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.22
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.15
            bsdf.inputs["Coat Roughness"].default_value = 0.02
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"

    # For architectural panoramic glass, let shadow rays pass cleanly so orbital sun enters the Galleria!
    if spec.get("glass_shadow_bypass", False):
        lp = nt.nodes.new("ShaderNodeLightPath")
        lp.location = (120, 260)
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        transp.location = (120, 140)
        mix_sh = nt.nodes.new("ShaderNodeMixShader")
        mix_sh.location = (380, 60)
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
        tc.location = (-960, 0)
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.location = (-760, 0)
        sc = spec.get("uv_scale", 1.0)
        mp.inputs["Scale"].default_value = (sc, sc, 1.0)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

        if os.path.exists(col_path):
            n_col = nt.nodes.new("ShaderNodeTexImage")
            n_col.location = (-480, 280)
            n_col.image = _load_image_cached(col_path, "sRGB")
            nt.links.new(mp.outputs["Vector"], n_col.inputs["Vector"])
            if tint != (1.0, 1.0, 1.0):
                mix_t = nt.nodes.new("ShaderNodeMix")
                mix_t.data_type = "RGBA"
                mix_t.blend_type = "MULTIPLY"
                mix_t.location = (-180, 280)
                mix_t.inputs["Factor"].default_value = 1.0
                mix_t.inputs[7].default_value = (tint[0], tint[1], tint[2], 1.0)
                nt.links.new(n_col.outputs["Color"], mix_t.inputs[6])
                nt.links.new(mix_t.outputs[2], bsdf.inputs["Base Color"])
            else:
                nt.links.new(n_col.outputs["Color"], bsdf.inputs["Base Color"])

        if os.path.exists(orm_path):
            n_orm = nt.nodes.new("ShaderNodeTexImage")
            n_orm.location = (-480, -20)
            n_orm.image = _load_image_cached(orm_path, "Non-Color")
            nt.links.new(mp.outputs["Vector"], n_orm.inputs["Vector"])
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            sep.location = (-220, -20)
            nt.links.new(n_orm.outputs["Color"], sep.inputs["Color"])
            if name in ("stn_cryo_chrome", "stn_radiator_carbon"):
                # Modulate roughness slightly while preserving metallic feel
                rmap = nt.nodes.new("ShaderNodeMapRange")
                rmap.location = (-40, 20)
                rmap.inputs["From Min"].default_value = 0.0
                rmap.inputs["From Max"].default_value = 1.0
                r_base = spec["rough"]
                rmap.inputs["To Min"].default_value = max(0.08, r_base - 0.08)
                rmap.inputs["To Max"].default_value = min(0.75, r_base + 0.14)
                nt.links.new(sep.outputs["Green"], rmap.inputs["Value"])
                nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])
            else:
                nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
                if name in ("stn_armor_charcoal", "stn_armor_slate", "stn_truss_steel", "stn_armor_titanium"):
                    # Keep crisp metallic sheen while respecting ORM rivets/seams
                    mmap = nt.nodes.new("ShaderNodeMapRange")
                    mmap.location = (-40, -140)
                    m_hi = spec["metal"]
                    mmap.inputs["To Min"].default_value = max(0.10, m_hi * 0.45)
                    mmap.inputs["To Max"].default_value = m_hi
                    nt.links.new(sep.outputs["Blue"], mmap.inputs["Value"])
                    nt.links.new(mmap.outputs["Result"], bsdf.inputs["Metallic"])
                else:
                    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

        if os.path.exists(nor_path):
            n_nor = nt.nodes.new("ShaderNodeTexImage")
            n_nor.location = (-480, -320)
            n_nor.image = _load_image_cached(nor_path, "Non-Color")
            nt.links.new(mp.outputs["Vector"], n_nor.inputs["Vector"])
            sep_n = nt.nodes.new("ShaderNodeSeparateColor")
            sep_n.location = (-240, -320)
            nt.links.new(n_nor.outputs["Color"], sep_n.inputs["Color"])
            inv_g = nt.nodes.new("ShaderNodeMath")
            inv_g.operation = "SUBTRACT"
            inv_g.location = (-80, -340)
            inv_g.inputs[0].default_value = 1.0
            nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])
            comb_n = nt.nodes.new("ShaderNodeCombineColor")
            comb_n.location = (60, -320)
            nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
            nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
            nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.location = (220, -320)
            nmap.inputs["Strength"].default_value = spec.get("normal_strength", 0.90)
            nt.links.new(comb_n.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

        if spec.get("emissive") is not None and os.path.exists(emi_path):
            n_emi = nt.nodes.new("ShaderNodeTexImage")
            n_emi.location = (-480, -580)
            n_emi.image = _load_image_cached(emi_path, "sRGB")
            nt.links.new(mp.outputs["Vector"], n_emi.inputs["Vector"])
            em = spec["emissive"]
            if em != (1.0, 1.0, 1.0):
                mix_e = nt.nodes.new("ShaderNodeMix")
                mix_e.data_type = "RGBA"
                mix_e.blend_type = "MULTIPLY"
                mix_e.location = (-180, -580)
                mix_e.inputs["Factor"].default_value = 1.0
                mix_e.inputs[7].default_value = (em[0], em[1], em[2], 1.0)
                nt.links.new(n_emi.outputs["Color"], mix_e.inputs[6])
                nt.links.new(mix_e.outputs[2], bsdf.inputs["Emission Color"])
            else:
                nt.links.new(n_emi.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = spec.get("emi_strength", 4.0)
    elif spec.get("emissive") is not None:
        em = spec["emissive"]
        bsdf.inputs["Emission Color"].default_value = (em[0], em[1], em[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = spec.get("emi_strength", 5.0)

    return mat


# ---------------------------------------------------------------------------
# High-Detail Hard-Surface Orbital Station Builder (2K PBR + Trim UVs + Atomic)
# ---------------------------------------------------------------------------

class StationBuilder:
    """Hard-surface bmesh builder for AAA orbital station mega-structures with exact trim-band & arc UVs."""

    def __init__(self, name: str):
        self.name = name
        self.bm = bmesh.new()
        self.col_bm = bmesh.new()
        self.uv_layer = self.bm.loops.layers.uv.verify()
        self.tb_layer = self.bm.faces.layers.int.new("trim_band")
        self.u0_layer = self.bm.faces.layers.float.new("trim_u0")
        self.u1_layer = self.bm.faces.layers.float.new("trim_u1")
        self.custom_uv_layer = self.bm.faces.layers.int.new("custom_uv")
        self.mat_map: Dict[str, int] = {}
        self.mat_list: List[str] = []
        self.sockets: List[dict] = []
        self.interior_bounds: List[dict] = []
        self.atomic_placements: List[Tuple[str, Matrix]] = []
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
                f[self.custom_uv_layer] = cuv

    def add_socket(
        self,
        name: str,
        pos: Tuple[float, float, float],
        rot_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        kind: str = "docking",
    ) -> None:
        self.sockets.append({
            "name": name,
            "pos": [round(pos[0], 3), round(pos[1], 3), round(pos[2], 3)],
            "rot_deg": [round(rot_deg[0], 2), round(rot_deg[1], 2), round(rot_deg[2], 2)],
            "kind": kind,
        })

    def add_interior_bounds(
        self,
        name: str,
        bmin: Tuple[float, float, float],
        bmax: Tuple[float, float, float],
    ) -> None:
        self.interior_bounds.append({
            "name": name,
            "min": [round(c, 3) for c in bmin],
            "max": [round(c, 3) for c in bmax],
        })

    def add_atomic(
        self,
        part_name: str,
        pos: Tuple[float, float, float],
        rot_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: Tuple[float, float, float] = (1.0, 1.0, 1.0),
    ) -> None:
        """Schedules a genuine Pillar 2A Tier-1 atomic.py module to be composed directly into this assembly!"""
        m = self._xform(pos, rot_deg) @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
        self.atomic_placements.append((part_name, m))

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
        """Lofts between multiple 3D rings with optional cylindrical/arc UV parameterization."""
        if len(rings) < 2:
            return
        n = len(rings[0])
        m = len(rings)
        v_rings = [[self.bm.verts.new(Vector(p)) for p in ring] for ring in rings]
        created: List[bmesh.types.BMFace] = []

        # Compute cumulative arc lengths along ring index (U) and profile index (V) when arc_uv=True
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
                                ua = u_dist[i] * 0.14 * uv_u_scale
                                ub = u_dist[i + 1] * 0.14 * uv_u_scale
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
            # Loft as crisp cylindrical rings so trim bands / curtains wrap cleanly around circumference!
            d = axis.normalized()
            ref = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.92 else Vector((1.0, 0.0, 0.0))
            e1 = d.cross(ref).normalized()
            e2 = d.cross(e1).normalized()
            ring0, ring1 = [], []
            for i in range(segs):
                ang = 2.0 * math.pi * i / segs
                ca, sa = math.cos(ang), math.sin(ang)
                ring0.append(tuple(v0 + (e1 * ca + e2 * sa) * r0))
                ring1.append(tuple(v1 + (e1 * ca + e2 * sa) * r1))
            # Build side quads with explicit cylindrical UVs (U = circumference, V = axis)
            vr0 = [self.bm.verts.new(Vector(p)) for p in ring0]
            vr1 = [self.bm.verts.new(Vector(p)) for p in ring1]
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
                            ua = (i / segs) * circum * 0.14
                            ub = ((i + 1) / segs) * circum * 0.14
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
        smooth: bool = True,
        trim_band: int = -1,
    ) -> None:
        """Thick beveled-style hollow ring annulus (docking collar, condenser ring, sensor halo)."""
        cx, cy, cz = center
        prof = [
            (r_in, z_bot),
            (r_out, z_bot),
            (r_out, z_top),
            (r_in, z_top),
        ]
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
        ret = bmesh.ops.create_uvsphere(
            self.bm,
            u_segments=u_segs,
            v_segments=v_segs,
            radius=radius,
            matrix=m,
        )
        faces = list({f for v in ret["verts"] for f in v.link_faces})
        self._tag_faces(faces, mat, smooth=smooth)

    def parabolic_dish(
        self,
        center: Tuple[float, float, float],
        aim_dir: Tuple[float, float, float],
        radius: float,
        depth: float,
        mat: str = "stn_armor_titanium",
        segs: int = 20,
        rings_n: int = 4,
    ) -> None:
        """Crisp parabolic deep-space telemetry dish with central feed horn tripod."""
        c = Vector(center)
        d = Vector(aim_dir).normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        e1 = d.cross(ref).normalized()
        e2 = d.cross(e1).normalized()
        thick = max(0.18, radius * 0.05)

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
        # Feed horn & tripod struts
        horn_tip = c + d * (depth * 1.45)
        self.cylinder(tuple(c), tuple(horn_tip), radius * 0.08, radius * 0.04, 10, "stn_armor_charcoal")
        self.cylinder(tuple(horn_tip), tuple(horn_tip + d * (radius * 0.16)), radius * 0.12, radius * 0.08, 10, "stn_glow_cyan")
        for k in range(3):
            ang = 2.0 * math.pi * k / 3.0
            rim_p = c + (e1 * math.cos(ang) + e2 * math.sin(ang)) * (radius * 0.82) + d * (depth * 0.67)
            self.cylinder(tuple(rim_p), tuple(horn_tip), radius * 0.028, radius * 0.022, 6, "stn_truss_steel", smooth=False)

    def truss_beam(
        self,
        p0: Tuple[float, float, float],
        p1: Tuple[float, float, float],
        width: float,
        height: float,
        bays: int,
        mat: str = "stn_truss_steel",
        chord_r: float = 0.45,
        brace_r: float = 0.22,
        node_collars: bool = True,
    ) -> None:
        """Crisp 4-chord triangulated aerospace space-frame truss with bolted node gussets."""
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
        corners_local = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]

        def pt(t: float, cx: float, cy: float) -> Tuple[float, float, float]:
            v = v0 + fwd * (t * length) + right * cx + up * cy
            return (v.x, v.y, v.z)

        # 4 longitudinal main chords
        for cx, cy in corners_local:
            self.cylinder(pt(0.0, cx, cy), pt(1.0, cx, cy), chord_r, chord_r, 8, mat, smooth=False)

        # Transverse ribs, X-bracing diagonals & node gusset sleeves per bay
        for i in range(bays + 1):
            t = i / bays
            for k in range(4):
                c0 = corners_local[k]
                c1 = corners_local[(k + 1) % 4]
                self.cylinder(pt(t, c0[0], c0[1]), pt(t, c1[0], c1[1]), brace_r, brace_r, 6, mat, smooth=False)
                if node_collars and (i % 2 == 0 or i == bays):
                    p_node = Vector(pt(t, c0[0], c0[1]))
                    self.cylinder(
                        tuple(p_node - fwd * (chord_r * 1.15)),
                        tuple(p_node + fwd * (chord_r * 1.15)),
                        chord_r * 1.38,
                        chord_r * 1.38,
                        8,
                        "stn_armor_slate",
                        smooth=False,
                    )
            if i < bays:
                t_next = (i + 1) / bays
                for k in range(4):
                    c0 = corners_local[k]
                    c1 = corners_local[(k + 1) % 4]
                    if (i + k) % 2 == 0:
                        self.cylinder(pt(t, c0[0], c0[1]), pt(t_next, c1[0], c1[1]), brace_r * 0.82, brace_r * 0.82, 6, mat, smooth=False)
                    else:
                        self.cylinder(pt(t, c1[0], c1[1]), pt(t_next, c0[0], c0[1]), brace_r * 0.82, brace_r * 0.82, 6, mat, smooth=False)

    @staticmethod
    def regular_poly(n: int, rx: float, ry: float, rot_rad: float = 0.0) -> List[Tuple[float, float]]:
        return [
            (rx * math.cos(rot_rad + 2.0 * math.pi * i / n), ry * math.sin(rot_rad + 2.0 * math.pi * i / n))
            for i in range(n)
        ]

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
                # If face is taller than wide on vertical trim strips (e.g. radiator edges!), swap U/V so strip runs along long axis!
                tall_vertical = (dv > du * 1.8) and (tu0 == 0.0 and tu1 == 1.0) and (tb in (0, 1, 3, 9))
                for l, cu, cv in zip(f.loops, us, vs):
                    if tall_vertical:
                        nu = (cv - min_v) * 0.16
                        nv = (cu - min_u) / du
                        l[uv_layer].uv = (nu, v0 + nv * (v1 - v0))
                    else:
                        nu = (cu - min_u) / du
                        nv = (cv - min_v) / dv
                        if tu0 == 0.0 and tu1 == 1.0:
                            u_val = cu * 0.14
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
        """Bakes UE5 M_LocMaster-compatible 'Wear' vertex color attribute (R=convex, G=concave, B=0)."""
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
                        if ang > 0.25:
                            delta = f1.calc_center_median() - f0.calc_center_median()
                            val = min(1.0, (ang - 0.25) / 1.15)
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

    def _build_composed_atomic_obj(self, load_textures: bool) -> Tuple[Optional[bpy.types.Object], Optional[bpy.types.Object]]:
        """Instantiates all scheduled Tier-1 atomic.py modules via Pillar 2A's KitBuilder pipeline."""
        if not self.atomic_placements:
            return None, None
        kb = KitBuilder(f"{self.name}_atomic")
        for part_name, mat4 in self.atomic_placements:
            spec = atomic_kit.ATOMIC_PARTS[part_name]
            kb.push_xform(mat4)
            spec["build"](kb)
            kb.pop_xform()
        return kb.finish(load_textures=load_textures)

    def build(self, load_textures: bool = True) -> Tuple[bpy.types.Object, bpy.types.Object, dict]:
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        self._project_box_and_trim_uvs(self.bm)

        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        for mname in self.mat_list:
            mesh.materials.append(get_station_material(mname, load_textures=load_textures))
        mesh.update()

        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        # Preserve explicit face smoothing + crisp sharp edges + Weighted Normals
        mesh.set_sharp_from_angle(angle=math.radians(38.0))
        mod = obj.modifiers.new("WEIGHTED_NORMAL", "WEIGHTED_NORMAL")
        mod.keep_sharp = True
        mod.weight = 65
        mod.mode = "FACE_AREA"
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
        self._bake_wear_vertex_colors(obj.data)

        # Compose any Tier-1 atomic.py interior/greeble assemblies seamlessly into this object!
        atomic_obj, atomic_col = self._build_composed_atomic_obj(load_textures=load_textures)
        if atomic_obj is not None:
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            atomic_obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.join()
            obj = bpy.context.view_layer.objects.active
            obj.name = self.name
            obj.data.name = self.name
            bpy.ops.object.material_slot_remove_unused()

        # Build clean collision object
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
        if atomic_col is not None:
            bpy.ops.object.select_all(action="DESELECT")
            col_obj.select_set(True)
            atomic_col.select_set(True)
            bpy.context.view_layer.objects.active = col_obj
            bpy.ops.object.join()
            col_obj = bpy.context.view_layer.objects.active
            col_obj.name = f"{self.name}_c"
            col_obj.data.name = f"{self.name}_c"

        obj.data.calc_loop_triangles()
        col_obj.data.calc_loop_triangles()

        verts = obj.data.vertices
        if verts:
            xs = [v.co.x for v in verts]
            ys = [v.co.y for v in verts]
            zs = [v.co.z for v in verts]
            bmin = [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)]
            bmax = [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)]
            dims = [round(bmax[i] - bmin[i], 3) for i in range(3)]
        else:
            bmin, bmax, dims = [0, 0, 0], [0, 0, 0], [0, 0, 0]

        tris = len(obj.data.loop_triangles)
        col_tris = len(col_obj.data.loop_triangles)
        mats = [m.name for m in obj.data.materials if m is not None]

        meta = {
            "name": self.name,
            "category": "orbital_station",
            "dimensions_m": dims,
            "bounds": {"min": bmin, "max": bmax},
            "triangles": tris,
            "collision_triangles": col_tris,
            "materials": mats,
            "sockets": self.sockets,
            "interior_bounds": self.interior_bounds,
        }
        return obj, col_obj, meta


# ---------------------------------------------------------------------------
# 1. stn_central_core (~95 x 95 x 90 m | ~50k-72k tris)
#    Armored Station Nexus + Walkable Multi-Level Galleria Atrium (Tier-1 Atomic!)
# ---------------------------------------------------------------------------

def build_stn_central_core(load_textures: bool = True) -> Tuple[bpy.types.Object, bpy.types.Object, dict]:
    b = StationBuilder("stn_central_core")

    # =========================================================================
    # A. EXTERIOR ARMORED LOWER & UPPER DRUMS (48-seg smooth aerospace hull!)
    # =========================================================================
    N_DRUM = 48
    lower_rings = [
        [(p[0], p[1], -44.0) for p in b.regular_poly(N_DRUM, 16.5, 16.5)],
        [(p[0], p[1], -39.0) for p in b.regular_poly(N_DRUM, 21.0, 21.0)],
        [(p[0], p[1], -28.0) for p in b.regular_poly(N_DRUM, 31.5, 31.5)],
        [(p[0], p[1], -15.5) for p in b.regular_poly(N_DRUM, 40.5, 40.5)],
        [(p[0], p[1], -11.5) for p in b.regular_poly(N_DRUM, 42.2, 42.2)],
        [(p[0], p[1], -1.2)  for p in b.regular_poly(N_DRUM, 45.2, 45.2)],
    ]
    b.prism_loft(lower_rings, "stn_armor_charcoal", cap_start=True, cap_end=True, smooth=True)
    b.add_col_box((0.0, 0.0, -22.5), (74.0, 74.0, 42.8))

    # Upper armored command citadel & sail-mount crown (z = 19.6..46.0 m)
    upper_rings = [
        [(p[0], p[1], 19.6) for p in b.regular_poly(N_DRUM, 45.2, 45.2)],
        [(p[0], p[1], 24.5) for p in b.regular_poly(N_DRUM, 43.4, 43.4)],
        [(p[0], p[1], 29.8) for p in b.regular_poly(N_DRUM, 37.8, 37.8)],
        [(p[0], p[1], 36.2) for p in b.regular_poly(N_DRUM, 30.2, 30.2)],
        [(p[0], p[1], 41.5) for p in b.regular_poly(N_DRUM, 23.5, 23.5)],
        [(p[0], p[1], 46.0) for p in b.regular_poly(N_DRUM, 18.8, 18.8)],
    ]
    b.prism_loft(upper_rings, "stn_armor_charcoal", cap_start=True, cap_end=True, smooth=True)
    b.add_col_box((0.0, 0.0, 32.8), (72.0, 72.0, 26.4))

    # Continuous Illuminated ATC Observation Deck Curtain-Glass Ribbons on Upper & Lower Citadel!
    b.cylinder((0.0, 0.0, 25.0), (0.0, 0.0, 28.8), 42.4, 39.2, 48, "stn_viewport_curtain", cap=False, smooth=True, radial_uv=True)
    b.cylinder((0.0, 0.0, -14.2), (0.0, 0.0, -11.8), 41.8, 42.8, 48, "stn_viewport_curtain", cap=False, smooth=True, radial_uv=True)

    # Bolted Titanium Collar Flanges & Recessed Thermal Radiator Louver Belts (Band 5 & Band 9!)
    b.cylinder((0.0, 0.0, -44.2), (0.0, 0.0, -41.6), 18.2, 18.2, 48, "stn_trim_mega", cap=False, smooth=True, trim_band=5)
    b.cylinder((0.0, 0.0, 43.2), (0.0, 0.0, 46.2), 20.6, 19.6, 48, "stn_trim_mega", cap=False, smooth=True, trim_band=5)
    b.cylinder((0.0, 0.0, 20.2), (0.0, 0.0, 22.0), 45.6, 45.4, 48, "stn_trim_mega", cap=False, smooth=True, trim_band=2)
    b.cylinder((0.0, 0.0, -2.8), (0.0, 0.0, -1.2), 45.6, 45.6, 48, "stn_trim_mega", cap=False, smooth=True, trim_band=2)
    b.cylinder((0.0, 0.0, 30.2), (0.0, 0.0, 31.8), 37.9, 36.6, 48, "stn_radiator_glow", cap=False, smooth=True, trim_band=9)
    b.cylinder((0.0, 0.0, -25.0), (0.0, 0.0, -23.0), 34.4, 35.8, 48, "stn_radiator_glow", cap=False, smooth=True, trim_band=9)

    # Layered Armored Cladding Plates, Radiator Fin Banks, RCS Thrusters & Sensor Turrets (12 Sectors!)
    for k in range(12):
        deg = k * 30.0 + 15.0
        ang = math.radians(deg)
        ca, sa = math.cos(ang), math.sin(ang)
        # Upper sloped bright titanium composite armor shields (high contrast vs dark charcoal core!)
        b.box((ca * 39.2, sa * 39.2, 23.0), (4.6, 11.2, 4.4), "stn_armor_titanium", rot_deg=(0.0, 18.0, deg), bevel=0.35)
        b.box((ca * 33.4, sa * 33.4, 34.2), (5.8, 8.8, 6.2), "stn_armor_slate", rot_deg=(0.0, 26.0, deg), bevel=0.30)
        # Recessed cooling louver panel inside each upper sector
        b.box((ca * 36.2, sa * 36.2, 34.2), (0.7, 5.4, 3.6), "stn_trim_mega", rot_deg=(0.0, 26.0, deg), trim_band=1)

        if k % 2 == 0:
            # Dorsal Thermal Radiator Fin Blade with glowing Band-9 edge vents!
            b.box((ca * 27.5, sa * 27.5, 39.0), (9.5, 1.5, 9.2), "stn_armor_titanium", rot_deg=(0.0, 14.0, deg), bevel=0.18)
            b.box((ca * 32.2, sa * 32.2, 39.0), (0.85, 1.1, 7.6), "stn_radiator_glow", rot_deg=(0.0, 14.0, deg), trim_band=9)
        else:
            # Telemetry radar / sensor dome pod + parabolic relay dish
            b.cylinder((ca * 27.0, sa * 27.0, 38.0), (ca * 31.0, sa * 31.0, 41.2), 2.5, 1.6, 16, "stn_armor_titanium")
            b.cylinder((ca * 30.8, sa * 30.8, 41.0), (ca * 31.8, sa * 31.8, 41.8), 1.65, 1.65, 16, "stn_glow_cyan")
            if k in (1, 5, 9):
                b.parabolic_dish((ca * 24.5, sa * 24.5, 43.2), (ca * 0.85, sa * 0.85, 0.52), 3.4, 1.1, "stn_armor_titanium", segs=16, rings_n=3)

        # Lower armored engineering cowls & RCS attitude thruster clusters
        b.box((ca * 36.5, sa * 36.5, -19.0), (6.4, 9.4, 8.6), "stn_armor_slate", rot_deg=(0.0, -24.0, deg), bevel=0.32)
        b.box((ca * 27.2, sa * 27.2, -33.2), (5.2, 7.0, 6.4), "stn_armor_titanium", rot_deg=(0.0, -30.0, deg), bevel=0.28)
        # Dual RCS thruster nozzles
        for dz in (-2.0, 2.0):
            b.cylinder((ca * 39.0, sa * 39.0, -19.0 + dz), (ca * 41.6, sa * 41.6, -19.0 + dz), 1.15, 0.72, 12, "stn_armor_charcoal")

    # 6 Monumental Exterior Structural Buttress Ribs framing the Galleria + Radial Spoke Collars
    for k in range(6):
        deg = k * 60.0
        ang = math.radians(deg)
        ca, sa = math.cos(ang), math.sin(ang)
        # Stepped armored vertical buttress fin
        b.box((ca * 42.2, sa * 42.2, 9.4), (8.2, 4.8, 24.8), "stn_armor_slate", rot_deg=(0.0, 0.0, deg), bevel=0.42, collide=True)
        b.box((ca * 46.0, sa * 46.0, 9.4), (2.4, 3.0, 21.0), "stn_armor_titanium", rot_deg=(0.0, 0.0, deg), bevel=0.22)
        # Recessed thermal radiator louver slot down exterior buttress spine (Band 9!)
        b.box((ca * 47.2, sa * 47.2, 9.4), (0.55, 1.35, 16.5), "stn_radiator_glow", rot_deg=(0.0, 0.0, deg), trim_band=9)
        # Upper & lower hydraulic damper pistons flanking each buttress
        for side_s in (-1.0, 1.0):
            tx, ty = -sa * side_s * 2.8, ca * side_s * 2.8
            b.cylinder((ca * 42.5 + tx, sa * 42.5 + ty, -1.0), (ca * 42.5 + tx, sa * 42.5 + ty, 20.0), 0.42, 0.42, 10, "stn_truss_steel")
            b.cylinder((ca * 42.5 + tx, sa * 42.5 + ty, 6.0), (ca * 42.5 + tx, sa * 42.5 + ty, 13.0), 0.62, 0.62, 10, "stn_armor_titanium")

        # Heavy Bolted Radial Ring-Spoke Docking Collar Socket (z = -7.0 m)
        b.cylinder((ca * 36.5, sa * 36.5, -7.0), (ca * 46.8, sa * 46.8, -7.0), 5.0, 4.4, 24, "stn_armor_titanium")
        b.cylinder((ca * 45.2, sa * 45.2, -7.0), (ca * 47.0, sa * 47.0, -7.0), 4.65, 4.65, 24, "stn_trim_mega", trim_band=5)
        b.cylinder((ca * 46.8, sa * 46.8, -7.0), (ca * 47.4, sa * 47.4, -7.0), 4.15, 4.15, 24, "stn_glow_cyan")

    # =========================================================================
    # B. WALKABLE MULTI-LEVEL GALLERIA ATRIUM INTERIOR (z = 0.0..19.6 m, R = 37 m)
    #    Composed directly with Pillar 2A's Tier-1 atomic.py architectural kit!
    # =========================================================================
    # 1. Main Galleria Concourse Floor Deck (z = 0.0 m) & Upper Ceiling Pressure Vault (z = 19.6 m)
    b.cylinder((0.0, 0.0, -1.2), (0.0, 0.0, -0.02), 44.5, 44.5, 48, "stn_interior_deck", smooth=True)
    b.cylinder((0.0, 0.0, 19.6), (0.0, 0.0, 20.8), 44.5, 44.5, 48, "stn_armor_slate", smooth=True)
    b.add_col_box((0.0, 0.0, -0.6), (86.0, 86.0, 1.2))

    # Recessed metallic expansion rings & crisp architectural floor guidance inlays (kept clear of Tier-1 tiles!)
    for r_fl, mat_f, w_fl in ((31.2, "stn_glow_cyan", 0.20), (11.2, "stn_glow_cyan", 0.18)):
        b.hollow_ring((0.0, 0.0, 0.0), r_fl + w_fl, r_fl - w_fl, -0.02, 0.018, 48, mat_f, smooth=True)
    for r_tr in (33.6, 26.8):
        b.hollow_ring((0.0, 0.0, 0.0), r_tr + 0.32, r_tr - 0.32, -0.02, 0.015, 48, "stn_trim_mega", smooth=True, trim_band=5)

    # REAL Tier-1 `int_concourse_floor` Promenade Tiles inlaid flush along the hero viewing sightline!
    for gx in (-4.0, 0.0, 4.0):
        for gy in (14.0, 18.0, 22.0):
            b.add_atomic("int_concourse_floor", (gx, gy, 0.02))
    for gx, gy in ((-16.0, 4.0), (-12.0, 8.0), (12.0, 8.0), (16.0, 4.0)):
        b.add_atomic("int_concourse_floor", (gx, gy, 0.02))

    # 2. Huge 240° Canted Multi-Pane Panoramic Armored Observation Windows looking out at Space & Rings!
    n_panes = 24
    for i in range(n_panes):
        a0 = math.radians(-30.0 + i * (240.0 / n_panes))
        a1 = math.radians(-30.0 + (i + 1) * (240.0 / n_panes))
        ca0, sa0 = math.cos(a0), math.sin(a0)
        ca1, sa1 = math.cos(a1), math.sin(a1)
        r_bot, r_sill, r_mid, r_top = 36.2, 38.6, 40.4, 37.6

        # Angled lower bulkhead sill apron (z = 0..1.35 m)
        b.prism_loft(
            [
                [(r_bot * ca0, r_bot * sa0, 0.0), (r_bot * ca1, r_bot * sa1, 0.0)],
                [(r_sill * ca0, r_sill * sa0, 1.35), (r_sill * ca1, r_sill * sa1, 1.35)],
            ],
            "stn_armor_titanium",
            cap_start=False,
            cap_end=False,
            closed_ring=False,
        )
        # Crystal-clear canted panoramic observation glass (z = 1.35..18.8 m)
        b.prism_loft(
            [
                [(r_sill * ca0, r_sill * sa0, 1.35), (r_sill * ca1, r_sill * sa1, 1.35)],
                [(r_mid * ca0, r_mid * sa0, 10.6), (r_mid * ca1, r_mid * sa1, 10.6)],
                [(r_top * ca0, r_top * sa0, 18.8), (r_top * ca1, r_top * sa1, 18.8)],
            ],
            "stn_glass_panoramic",
            cap_start=False,
            cap_end=False,
            closed_ring=False,
        )
        # Heavy angled dark-steel structural mullions framing every pane
        mull_r = 0.62 if (i % 3 == 0) else 0.34
        b.cylinder((r_bot * ca0, r_bot * sa0, 0.0), (r_mid * ca0, r_mid * sa0, 10.6), mull_r, mull_r * 0.90, 8, "stn_armor_charcoal", smooth=False)
        b.cylinder((r_mid * ca0, r_mid * sa0, 10.6), (r_top * ca0, r_top * sa0, 19.6), mull_r * 0.90, mull_r * 1.05, 8, "stn_armor_charcoal", smooth=False)
        # Horizontal structural transom girders at z = 6.2 m and z = 12.2 m
        b.cylinder((r_mid * ca0, r_mid * sa0, 10.6), (r_mid * ca1, r_mid * sa1, 10.6), 0.38, 0.38, 8, "stn_armor_titanium", smooth=False)
        b.cylinder(((r_sill + r_mid) * 0.5 * ca0, (r_sill + r_mid) * 0.5 * sa0, 5.8), ((r_sill + r_mid) * 0.5 * ca1, (r_sill + r_mid) * 0.5 * sa1, 5.8), 0.22, 0.22, 6, "stn_armor_charcoal", smooth=False)
        # Warm architectural sill cove light + safety viewing rail
        b.cylinder(((r_bot - 0.35) * ca0, (r_bot - 0.35) * sa0, 1.38), ((r_bot - 0.35) * ca1, (r_bot - 0.35) * sa1, 1.38), 0.11, 0.11, 6, "stn_glow_warm")
        b.cylinder(((r_bot - 0.65) * ca0, (r_bot - 0.65) * sa0, 1.12), ((r_bot - 0.65) * ca1, (r_bot - 0.65) * sa1, 1.12), 0.055, 0.055, 6, "stn_armor_titanium")

    # 3. Rear Concourse Civic Wall (120° arc on -Y side) built with REAL Tier-1 `atomic.py` Modules!
    # Solid curved armored backing bulkhead behind the Tier-1 storefronts & elevator banks
    for i in range(7):
        deg = 210.0 + i * 20.0
        ang = math.radians(deg)
        ca, sa = math.cos(ang), math.sin(ang)
        b.box((ca * 35.8, sa * 35.8, 9.8), (4.6, 12.6, 19.6), "stn_armor_slate", rot_deg=(0.0, 0.0, deg), bevel=0.25, collide=True)
        # Illuminated upper concourse soffit rib
        b.box((ca * 33.0, sa * 33.0, 15.6), (1.4, 11.4, 1.2), "stn_armor_titanium", rot_deg=(0.0, 0.0, deg), bevel=0.12)
        b.box((ca * 32.2, sa * 32.2, 15.0), (0.3, 10.6, 0.35), "stn_glow_cyan", rot_deg=(0.0, 0.0, deg))

    # Place real Pillar 2A Tier-1 `int_elevator_frame`, `wall_lobby_entrance`, `flair_wall_lightbox`,
    # `wall_civic_cladding`, and `int_ops_console_bank` around the concourse arc!
    # Note: atomic wall bays face exterior +Y; rotating by (deg - 270) aims +Y radially INWARD toward center (0,0)!
    rear_bays = [
        (220.0, "wall_lobby_entrance", True),
        (236.0, "wall_civic_cladding", False),
        (252.0, "int_elevator_frame",  False),
        (266.0, "int_elevator_frame",  False),
        (280.0, "int_elevator_frame",  False),
        (294.0, "int_elevator_frame",  False),
        (308.0, "wall_civic_cladding", False),
        (324.0, "wall_lobby_entrance", True),
    ]
    for deg, part_name, add_sign in rear_bays:
        ang = math.radians(deg)
        ca, sa = math.cos(ang), math.sin(ang)
        r_bay = 32.2
        inward_yaw = deg + 90.0  # +Y local points toward (-ca, -sa), i.e. inward!
        # Ground floor bay (z = 0..3.6 m) — scaled 1.15x vertically for monumental Galleria scale
        b.add_atomic(part_name, (ca * r_bay, sa * r_bay, 0.0), (0.0, 0.0, inward_yaw), (1.25, 1.25, 1.25))
        if add_sign:
            b.add_atomic("flair_wall_lightbox", (ca * (r_bay - 0.55), sa * (r_bay - 0.55), 4.65), (0.0, 0.0, inward_yaw), (1.25, 1.25, 1.25))
        # Upper mezzanine-level concourse facade (z = 7.4 m)
        upper_part = "wall_lobby_entrance" if part_name == "int_elevator_frame" else "wall_civic_cladding"
        b.add_atomic(upper_part, (ca * r_bay, sa * r_bay, 7.4), (0.0, 0.0, inward_yaw), (1.25, 1.25, 1.25))

    # Tier-1 `int_ops_console_bank` Port Control & Flight Dispatch Desks on Concourse & Mezzanine!
    # Positioned so operators & screens face cleanly into the promenade vista!
    b.add_atomic("int_ops_console_bank", (14.0, -10.5, 0.0),  (0.0, 0.0, 128.0), (1.15, 1.15, 1.15))
    b.add_atomic("int_ops_console_bank", (-9.5, 16.5, 0.0),   (0.0, 0.0, -142.0),(1.15, 1.15, 1.15))
    b.add_atomic("int_ops_console_bank", (11.5, 15.5, 0.0),   (0.0, 0.0, 148.0), (1.15, 1.15, 1.15))
    b.add_atomic("int_ops_console_bank", (24.5, -14.5, 7.4),  (0.0, 0.0, 130.0), (1.10, 1.10, 1.10))
    # Mezzanine lounge glass partitions
    b.add_atomic("int_glass_partition",  (-24.5, -10.5, 7.4), (0.0, 0.0, -25.0), (1.1, 1.1, 1.1))
    b.add_atomic("int_glass_partition",  (24.5, -10.5, 7.4),  (0.0, 0.0, 25.0),  (1.1, 1.1, 1.1))

    # 4. Sweeping Curved Upper Mezzanine Balcony (z = 7.4 m, 220° wrap) + Tier-1 `int_modular_stairs`!
    mez_segs = 24
    for i in range(mez_segs):
        a0 = math.radians(160.0 + i * (220.0 / mez_segs))
        a1 = math.radians(160.0 + (i + 1) * (220.0 / mez_segs))
        ca0, sa0 = math.cos(a0), math.sin(a0)
        ca1, sa1 = math.cos(a1), math.sin(a1)
        r_in, r_out = 21.8, 32.8
        # Sculpted chamfered balcony deck slab (titanium outer fascia + interior finish deck)
        b.prism_loft(
            [
                [(r_in * ca0, r_in * sa0, 6.75), (r_out * ca0, r_out * sa0, 6.75),
                 (r_out * ca0, r_out * sa0, 7.40), (r_in * ca0, r_in * sa0, 7.40)],
                [(r_in * ca1, r_in * sa1, 6.75), (r_out * ca1, r_out * sa1, 6.75),
                 (r_out * ca1, r_out * sa1, 7.40), (r_in * ca1, r_in * sa1, 7.40)],
            ],
            "stn_armor_titanium",
            cap_start=(i == 0),
            cap_end=(i == mez_segs - 1),
        )
        # Walkable interior floor surface on top of mezzanine
        b.prism_loft(
            [
                [((r_in + 0.35) * ca0, (r_in + 0.35) * sa0, 7.41), (r_out * ca0, r_out * sa0, 7.41)],
                [((r_in + 0.35) * ca1, (r_in + 0.35) * sa1, 7.41), (r_out * ca1, r_out * sa1, 7.41)],
            ],
            "stn_interior_deck",
            cap_start=False,
            cap_end=False,
            closed_ring=False,
        )
        # Clear glass safety balustrade + brushed titanium handrail + glowing amber cove strip under fascia
        b.prism_loft(
            [
                [(r_in * ca0, r_in * sa0, 7.42), (r_in * ca1, r_in * sa1, 7.42)],
                [(r_in * ca0, r_in * sa0, 8.62), (r_in * ca1, r_in * sa1, 8.62)],
            ],
            "stn_glass_panoramic",
            cap_start=False,
            cap_end=False,
            closed_ring=False,
        )
        b.cylinder((r_in * ca0, r_in * sa0, 8.66), (r_in * ca1, r_in * sa1, 8.66), 0.08, 0.08, 8, "stn_armor_titanium")
        b.cylinder(((r_in + 0.25) * ca0, (r_in + 0.25) * sa0, 6.72), ((r_in + 0.25) * ca1, (r_in + 0.25) * sa1, 6.72), 0.12, 0.12, 6, "stn_glow_amber")
        if i % 4 == 0:
            # Tapered architectural support column with capital & base plinth
            cx, cy = 24.0 * ca0, 24.0 * sa0
            b.cylinder((cx, cy, 0.0), (cx, cy, 0.55), 0.85, 0.72, 12, "stn_armor_charcoal")
            b.cylinder((cx, cy, 0.55), (cx, cy, 6.75), 0.58, 0.68, 12, "stn_armor_titanium")
            # Glass balustrade stanchion post
            b.cylinder((r_in * ca0, r_in * sa0, 7.40), (r_in * ca0, r_in * sa0, 8.68), 0.07, 0.07, 6, "stn_armor_charcoal")
        if i % 4 == 2:
            # Walkable mezzanine collision box
            am = 0.5 * (a0 + a1)
            b.add_col_box((27.0 * math.cos(am), 27.0 * math.sin(am), 7.05), (11.0, 12.0, 0.7), rot_deg=(0.0, 0.0, math.degrees(am)))

    # Twin Grand Multi-Flight Staircases using REAL Tier-1 `int_modular_stairs` climbing z = 0 -> 7.4 m!
    for sx in (-1.0, 1.0):
        # Lower flight (0 -> 3.6 m, scaled 2x vertical step or stacked 2 flights for 7.2 m rise!)
        b.add_atomic("int_modular_stairs", (sx * 22.8, 3.5, 0.0),  (0.0, 0.0, 180.0), (1.35, 1.45, 2.05))
        b.add_atomic("int_modular_stairs", (sx * 22.8, -2.5, 3.7), (0.0, 0.0, 180.0), (1.35, 1.45, 2.05))

    # 5. Overhead Arched Galleria Ceiling Light Trusses & Tier-1 `int_ceiling_truss` Coffer Bays!
    # Under-mezzanine lit structural ceiling bays
    for deg in (225.0, 270.0, 315.0):
        ang = math.radians(deg)
        b.add_atomic("int_ceiling_truss", (27.5 * math.cos(ang), 27.5 * math.sin(ang), 3.15), (0.0, 0.0, deg + 90.0), (1.35, 1.35, 1.0))
    # Grand overhead vault ceiling light truss coffers spanning the panoramic concourse (z = 15.8..19.4 m!)
    for deg in (20.0, 65.0, 115.0, 160.0):
        ang = math.radians(deg)
        b.add_atomic("int_ceiling_truss", (22.0 * math.cos(ang), 22.0 * math.sin(ang), 14.2), (0.0, 0.0, deg + 90.0), (2.2, 2.2, 1.45))

    # 12 Monumental Arched Steel Vault Ribs arching from Central Pillar to Panoramic Window Header!
    for k in range(12):
        ang = math.radians(k * 30.0)
        ca, sa = math.cos(ang), math.sin(ang)
        pts_arch = [
            (ca * 5.2,  sa * 5.2,  16.8),
            (ca * 13.0, sa * 13.0, 18.6),
            (ca * 24.5, sa * 24.5, 19.1),
            (ca * 36.8, sa * 36.8, 18.4),
        ]
        for j in range(len(pts_arch) - 1):
            b.cylinder(pts_arch[j], pts_arch[j + 1], 0.56, 0.52, 8, "stn_armor_charcoal", smooth=False)
            # Slim warm recessed LED arch spline tucked below each rib
            p_a = (pts_arch[j][0], pts_arch[j][1], pts_arch[j][2] - 0.58)
            p_b = (pts_arch[j + 1][0], pts_arch[j + 1][1], pts_arch[j + 1][2] - 0.58)
            b.cylinder(p_a, p_b, 0.09, 0.09, 6, "stn_glow_warm")

    # 6. Hero Central Core Atrium Pillar & Multi-Ring Holographic Orbital Map (x=0, y=0, z=0..19.6 m)
    b.cylinder((0.0, 0.0, 0.0), (0.0, 0.0, 1.25), 6.8, 6.2, 32, "stn_armor_charcoal", smooth=True)
    b.hollow_ring((0.0, 0.0, 0.0), 6.4, 5.9, 1.25, 1.40, 32, "stn_glow_cyan", smooth=True)
    b.add_col_box((0.0, 0.0, 9.8), (11.5, 11.5, 19.6))
    b.cylinder((0.0, 0.0, 1.25), (0.0, 0.0, 19.6), 3.6, 3.6, 24, "stn_armor_slate", smooth=True)
    b.cylinder((0.0, 0.0, 16.5), (0.0, 0.0, 19.6), 4.2, 6.6, 24, "stn_armor_charcoal", smooth=True)
    # 6 Sculpted Titanium Column Fins + Glowing Cyan Data Conduits up central pillar
    for k in range(6):
        deg = k * 60.0
        ang = math.radians(deg)
        ca, sa = math.cos(ang), math.sin(ang)
        b.box((ca * 4.1, sa * 4.1, 10.2), (1.35, 1.05, 17.8), "stn_armor_titanium", rot_deg=(0.0, 0.0, deg), bevel=0.12)
        b.cylinder((ca * 3.7, sa * 3.7, 1.6), (ca * 3.7, sa * 3.7, 18.8), 0.14, 0.14, 8, "stn_glow_cyan")
    # Suspended Multi-Ring Orbital Holo-Display & Architectural Ceiling Light Halo Rings (sleek & crisp!)
    for hz, hr, th, hmat in (
        (5.6,  7.4, 0.10, "stn_glow_cyan"),
        (9.8,  9.2, 0.12, "stn_glow_amber"),
        (13.8, 7.6, 0.10, "stn_glow_cyan"),
        (18.5, 16.0, 0.16, "stn_glow_warm"),
        (18.5, 29.0, 0.18, "stn_glow_cyan"),
    ):
        b.hollow_ring((0.0, 0.0, 0.0), hr + th, hr - th, hz - th, hz + th, 48, hmat, smooth=True)

    # Sculpted Observation Promenade Benches & Wayfinding Holo-Pylons facing the Grand Windows
    for k in range(5):
        deg = 22.0 + k * 34.0
        ang = math.radians(deg)
        ca, sa = math.cos(ang), math.sin(ang)
        b.box((ca * 28.0, sa * 28.0, 0.56), (1.9, 5.4, 0.58), "stn_armor_titanium", rot_deg=(0.0, 0.0, deg), bevel=0.10, collide=True)
        b.box((ca * 28.0, sa * 28.0, 0.18), (2.05, 5.55, 0.16), "stn_glow_cyan", rot_deg=(0.0, 0.0, deg))
        if k in (1, 3):
            # Illuminated glass & titanium orbital info kiosk
            b.box((ca * 17.0, sa * 17.0, 1.35), (0.85, 2.2, 2.7), "stn_armor_charcoal", rot_deg=(0.0, 0.0, deg), bevel=0.08, collide=True)
            b.box((ca * 16.5, sa * 16.5, 1.65), (0.12, 1.85, 1.55), "stn_glow_cyan", rot_deg=(0.0, 0.0, deg))

    # Assembly Sockets & Interior Walkable Bounds
    b.add_socket("dorsal_sail_mount", (0.0, 0.0, 44.5), (0.0, 0.0, 0.0), "sail_mount")
    b.add_socket("ventral_mast_mount", (0.0, 0.0, -43.5), (0.0, 0.0, 0.0), "ventral_mast")
    for k in range(6):
        ang = math.radians(k * 60.0)
        b.add_socket(f"hab_ring_strut_{k}", (47.0 * math.cos(ang), 47.0 * math.sin(ang), -7.0), (0.0, 0.0, k * 60.0), "ring_strut")
    for k in range(4):
        ang = math.radians(k * 90.0)
        b.add_socket(f"docking_arm_{k}", (45.0 * math.cos(ang), 45.0 * math.sin(ang), 0.0), (0.0, 0.0, k * 90.0), "docking_arm")
    b.add_interior_bounds("galleria_atrium", (-36.0, -36.0, 0.0), (36.0, 36.0, 19.2))

    return b.build(load_textures=load_textures)


# ---------------------------------------------------------------------------
# 2. stn_solar_sail_pair (~28 x 60 x 195 m | ~25k-40k tris)
#    Twin Articulated Thermal-Radiator / Photovoltaic Wing Pylons
# ---------------------------------------------------------------------------

def build_stn_solar_sail_pair(load_textures: bool = True) -> Tuple[bpy.types.Object, bpy.types.Object, dict]:
    b = StationBuilder("stn_solar_sail_pair")

    # 1. Heavy Articulated Gimbal Root Yoke & Rotation Collar (z = 0..28 m)
    b.cylinder((0.0, 0.0, 0.0), (0.0, 0.0, 10.5), 16.2, 13.4, 32, "stn_armor_charcoal", smooth=True)
    b.cylinder((0.0, 0.0, 2.2), (0.0, 0.0, 4.6), 16.4, 15.8, 32, "stn_trim_mega", cap=False, smooth=True, trim_band=5)
    b.cylinder((0.0, 0.0, 8.2), (0.0, 0.0, 10.2), 14.0, 13.8, 32, "stn_radiator_glow", cap=False, smooth=True, trim_band=9)
    b.box((0.0, 0.0, 14.5), (30.5, 38.0, 9.2), "stn_armor_slate", bevel=0.85, collide=True)
    b.box((0.0, 0.0, 14.5), (31.4, 24.0, 4.6), "stn_armor_titanium", bevel=0.45)

    # Heavy Cross-Braced Warren Truss Root Saddles + Coolant Transfer Pipes
    for sy in (-13.5, 0.0, 13.5):
        b.truss_beam((-11.8, sy, 10.5), (11.8, sy, 10.5), 3.6, 3.4, 4, "stn_truss_steel", chord_r=0.42, brace_r=0.22)
        b.truss_beam((-11.8, sy, 23.5), (11.8, sy, 23.5), 3.0, 3.0, 4, "stn_truss_steel", chord_r=0.38, brace_r=0.20)
    for sx in (-1.0, 1.0):
        for sy in (-7.0, 7.0):
            b.cylinder((sx * 6.0, sy, 8.0), (sx * 11.5, sy, 24.0), 1.05, 0.92, 12, "stn_armor_titanium")
            b.cylinder((sx * 9.0, sy, 15.2), (sx * 9.4, sy, 16.4), 1.32, 1.32, 12, "stn_trim_mega", trim_band=5)

    # 2. Twin Dramatic Swept Dihedral Armored Thermal-Radiator Wing Pylons (z = 16..195 m)
    for sx in (-1.0, 1.0):
        # Tapered swept wing core slab (recessed slightly so physical heat-exchanger ribs & armor spine sit proud!)
        z_stops = [16.0, 58.0, 110.0, 160.0, 191.0]
        rings = []
        for z in z_stops:
            t = (z - 16.0) / 175.0
            xc = sx * (11.2 + 6.4 * (t ** 1.12))
            hy = 25.5 - 9.8 * t
            hx = 2.05 - 0.55 * t
            z_front = z + (5.8 if z > 184.0 else 0.0)
            z_back = z - (4.2 if z > 184.0 else 0.0)
            rings.append([
                (xc - hx, -hy + 2.4, z_back),
                (xc + hx, -hy + 2.4, z_back),
                (xc + hx * 0.60, -hy, z_back),
                (xc + hx * 0.60, hy, z_front),
                (xc + hx, hy - 2.4, z_front),
                (xc - hx, hy - 2.4, z_front),
                (xc - hx * 0.60, hy, z_front),
                (xc - hx * 0.60, -hy, z_back),
            ])
        b.prism_loft(rings, "stn_radiator_carbon", cap_start=True, cap_end=True)
        b.add_col_box((sx * 14.2, 0.0, 104.0), (7.5, 42.0, 178.0))

        # Heavy Chamfered Composite Armor Central Spine Boom & Fore/Aft Structural Spar Channels
        for sp_y, sp_w, sp_mat in ((0.0, 5.8, "stn_armor_titanium"), (-11.0, 2.2, "stn_armor_slate"), (11.0, 2.2, "stn_armor_slate")):
            sp_rings = []
            for z in (16.0, 102.0, 186.0):
                t = (z - 16.0) / 170.0
                xc = sx * (11.2 + 6.4 * (t ** 1.12))
                yc = sp_y * (1.0 - 0.32 * t)
                dx = (3.1 - 0.75 * t) if sp_y == 0.0 else (2.45 - 0.55 * t)
                dy = sp_w * 0.5 * (1.0 - 0.25 * t)
                sp_rings.append([
                    (xc - dx, yc - dy, z),
                    (xc + dx, yc - dy, z),
                    (xc + dx, yc + dy, z),
                    (xc - dx, yc + dy, z),
                ])
            b.prism_loft(sp_rings, sp_mat, cap_start=True, cap_end=True)

        # Dense Physical Ribbed Heat-Exchanger Fin Arrays (34 tiered beveled louver ribs along 175 m height!)
        for idx_rib in range(34):
            z_rib = 22.0 + idx_rib * 4.95
            t = (z_rib - 16.0) / 175.0
            xc = sx * (11.2 + 6.4 * (t ** 1.12))
            hy = 25.5 - 9.8 * t
            hx = 2.05 - 0.55 * t
            if idx_rib % 4 == 0:
                # Major structural cross-bulkhead armor rib + glowing thermal exhaust manifold!
                b.box((xc, 0.0, z_rib), (hx * 2.90, hy * 2.04, 1.90), "stn_armor_slate", bevel=0.18)
                b.box((xc + sx * (hx * 1.50), 0.0, z_rib), (0.50, hy * 1.65, 0.95), "stn_radiator_glow", trim_band=9)
                b.box((xc - sx * (hx * 1.50), 0.0, z_rib), (0.50, hy * 1.52, 0.85), "stn_radiator_glow", trim_band=9)
            else:
                # Crisp physical beveled radiator heat-exchanger fin blade (fore & aft banks!)
                b.box((xc, 0.0, z_rib), (hx * 2.52, hy * 1.94, 0.68), "stn_armor_charcoal", bevel=0.08)

        # Articulated Root Hydraulic Pitch-Actuator Cylinders & Armor Fairings at Wing Base
        for sy_a in (-14.5, -6.5, 6.5, 14.5):
            b.cylinder((sx * 8.2, sy_a, 14.0), (sx * 13.8, sy_a, 34.0), 0.85, 0.62, 12, "stn_armor_titanium", smooth=True)
            b.cylinder((sx * 10.6, sy_a, 22.0), (sx * 11.4, sy_a, 25.0), 1.08, 1.08, 12, "stn_trim_mega", trim_band=5)

        # Glowing Amber-Orange Thermal Radiator Leading & Trailing Edge Banks (`stn_radiator_glow` Band 9!)
        for edge_sign, z_top_e in ((1.0, 195.5), (-1.0, 185.8)):
            edge_rings = []
            shroud_rings = []
            for k_e in range(10):
                t = k_e / 9.0
                z = 18.0 + (z_top_e - 18.0) * t
                xc = sx * (11.2 + 6.4 * (t ** 1.12))
                ye = edge_sign * (25.8 - 9.8 * t)
                hx = 1.45 - 0.35 * t
                edge_rings.append([
                    (xc - hx, ye - edge_sign * 0.4, z),
                    (xc + hx, ye - edge_sign * 0.4, z),
                    (xc + hx * 0.65, ye + edge_sign * 1.1, z),
                    (xc - hx * 0.65, ye + edge_sign * 1.1, z),
                ])
                shroud_rings.append([
                    (xc - hx * 1.25, ye - edge_sign * 1.6, z),
                    (xc + hx * 1.25, ye - edge_sign * 1.6, z),
                    (xc + hx * 1.15, ye - edge_sign * 0.3, z),
                    (xc - hx * 1.15, ye - edge_sign * 0.3, z),
                ])
            b.prism_loft(edge_rings, "stn_radiator_glow", cap_start=True, cap_end=True, trim_band=9, arc_uv=True)
            b.prism_loft(shroud_rings, "stn_armor_titanium", cap_start=True, cap_end=True)

        # Luminous Crown Thermal Cap + Hazard Band + Crimson Aviation Tip Strobe
        b.box((sx * 17.2, 0.0, 181.5), (4.8, 32.8, 3.8), "stn_trim_mega", bevel=0.22, trim_band=0, trim_u=(0.0, 0.48))
        b.box((sx * 17.2, 0.0, 186.5), (3.8, 31.4, 2.2), "stn_radiator_glow", trim_band=9)
        b.cylinder((sx * 17.6, 15.8, 195.0), (sx * 17.6, 15.8, 200.5), 0.38, 0.16, 10, "stn_armor_titanium")
        b.cylinder((sx * 17.6, 15.8, 200.0), (sx * 17.6, 15.8, 201.4), 0.44, 0.26, 10, "stn_glow_red")

        # Canted Mid-Height Articulated Lateral Cooling Winglets + Open Truss Brace Struts (z = 54..96 m)!
        b.box((sx * 26.8, 0.0, 72.0), (19.5, 26.0, 2.4), "stn_radiator_carbon", rot_deg=(0.0, sx * -26.0, 0.0), bevel=0.22)
        b.box((sx * 26.8, 0.0, 72.0), (20.4, 3.2, 3.0), "stn_armor_titanium", rot_deg=(0.0, sx * -26.0, 0.0), bevel=0.18)
        for wy in (-8.5, -3.5, 3.5, 8.5):
            b.box((sx * 26.8, wy, 72.0), (19.0, 0.9, 2.75), "stn_armor_slate", rot_deg=(0.0, sx * -26.0, 0.0))
        b.box((sx * 35.6, 0.0, 76.4), (1.1, 25.4, 1.6), "stn_radiator_glow", rot_deg=(0.0, sx * -26.0, 0.0), trim_band=9)
        # Diagonal truss brace strut supporting winglet from sail root
        b.truss_beam((sx * 12.8, 0.0, 42.0), (sx * 27.5, 0.0, 70.0), 2.6, 2.4, 5, "stn_truss_steel", chord_r=0.28, brace_r=0.14)

    # 3. Inter-Wing Canyon Dorsal ATC Telemetry Spine & Illuminated Sensor Halo Ring!
    b.truss_beam((0.0, 0.0, 18.0), (0.0, 0.0, 148.0), 5.2, 5.2, 13, "stn_truss_steel", chord_r=0.40, brace_r=0.20)
    b.cylinder((0.0, 0.0, 148.0), (0.0, 0.0, 198.0), 1.85, 0.24, 16, "stn_armor_titanium")
    b.cylinder((0.0, 0.0, 197.2), (0.0, 0.0, 199.2), 0.50, 0.28, 12, "stn_glow_cyan")
    # 32-seg Armored Comms Sensor Halo Ring bridging the canyon at z = 98 m + 4 Parabolic Relays
    b.hollow_ring((0.0, 0.0, 98.0), 12.2, 10.2, -1.35, 1.35, 32, "stn_armor_titanium", smooth=True)
    b.hollow_ring((0.0, 0.0, 98.0), 12.6, 12.15, -0.45, 0.45, 32, "stn_glow_cyan", smooth=True)
    for k in range(4):
        ang = math.radians(45.0 + k * 90.0)
        ca, sa = math.cos(ang), math.sin(ang)
        b.parabolic_dish((ca * 12.2, sa * 12.2, 98.0), (ca, sa, 0.25), 2.6, 0.85, "stn_armor_titanium", segs=16, rings_n=3)

    # 3 Heavy Inter-Sail Stabilizing Cross-Trusses at z = 54, 108, 152 m
    for tz, span_x in ((54.0, 11.8), (108.0, 13.8), (152.0, 15.6)):
        b.truss_beam((-span_x, 0.0, tz), (span_x, 0.0, tz), 3.6, 3.0, 5, "stn_truss_steel", chord_r=0.34, brace_r=0.18)

    b.add_socket("root_mount", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), "sail_mount")
    return b.build(load_textures=load_textures)


# ---------------------------------------------------------------------------
# 3. stn_hab_ring_segment (60 deg Arc, R = 140 m -> 280 m Diameter Ring!)
#    Target: ~20k-35k tris | Silky-Smooth 144-seg Full Ring + Illuminated Decks
# ---------------------------------------------------------------------------

def build_stn_hab_ring_segment(load_textures: bool = True) -> Tuple[bpy.types.Object, bpy.types.Object, dict]:
    b = StationBuilder("stn_hab_ring_segment")

    R = 140.0
    arc_deg = 60.0
    segs = 24  # 2.5 deg steps -> 144 smooth segments around full 360 deg ring!
    a_start = math.radians(-arc_deg * 0.5)
    a_end = math.radians(arc_deg * 0.5)

    # 1. Multi-Tier Faceted Pressurized Habitation Ring Hull (30 m radial width x 20 m height)
    # Recessed upper/lower spine trenches + beveled armored hull shoulders
    hull_profile = [
        (-14.2, -5.6),
        (-9.6,  -9.6),
        (-3.2,  -9.6),
        (-2.2,  -7.8),  # Ventral mechanical trench!
        (2.2,   -7.8),
        (3.2,   -9.6),
        (10.2,  -9.6),
        (15.4,  -5.0),
        (15.4,   5.0),
        (10.2,   9.6),
        (3.6,    9.6),
        (2.4,    7.6),  # Dorsal mechanical spine trench!
        (-2.4,   7.6),
        (-3.6,   9.6),
        (-9.6,   9.6),
        (-14.2,  5.6),
    ]
    rings_main = []
    rings_upper_cladding = []
    rings_outer_win_hi = []
    rings_outer_win_lo = []
    rings_inner_win = []
    rings_dorsal_louver = []

    for i in range(segs + 1):
        ang = a_start + (a_end - a_start) * (i / segs)
        ca, sa = math.cos(ang), math.sin(ang)
        rings_main.append([((R + dr) * ca, (R + dr) * sa, z) for dr, z in hull_profile])
        # Stepped Bright Titanium Composite Upper Promenade Shell
        rings_upper_cladding.append([
            ((R + 4.0) * ca,  (R + 4.0) * sa,  9.4),
            ((R + 10.6) * ca, (R + 10.6) * sa, 9.4),
            ((R + 9.4) * ca,  (R + 9.4) * sa,  12.4),
            ((R + 4.8) * ca,  (R + 4.8) * sa,  12.4),
        ])
        # Continuous Curved Multi-Pane Illuminated Observation Viewport Ribbons (`stn_viewport_curtain` + `_emi`!)
        rings_outer_win_hi.append([
            ((R + 15.55) * ca, (R + 15.55) * sa, 0.7),
            ((R + 15.55) * ca, (R + 15.55) * sa, 4.3),
        ])
        rings_outer_win_lo.append([
            ((R + 15.55) * ca, (R + 15.55) * sa, -4.1),
            ((R + 15.55) * ca, (R + 15.55) * sa, -0.7),
        ])
        rings_inner_win.append([
            ((R - 14.35) * ca, (R - 14.35) * sa, -2.4),
            ((R - 14.35) * ca, (R - 14.35) * sa, 2.4),
        ])
        # Glowing thermal radiator trim ribbon tucked cleanly along outer upper armor eave (Band 9)
        rings_dorsal_louver.append([
            ((R + 10.8) * ca, (R + 10.8) * sa, 8.8),
            ((R + 11.4) * ca, (R + 11.4) * sa, 9.6),
        ])

    b.prism_loft(rings_main, "stn_armor_charcoal", cap_start=True, cap_end=True, smooth=True, arc_uv=True, uv_u_scale=0.65, uv_v_scale=0.65)
    b.prism_loft(rings_upper_cladding, "stn_armor_titanium", cap_start=True, cap_end=True, smooth=True, arc_uv=True, uv_u_scale=0.55, uv_v_scale=0.55)
    b.prism_loft(rings_outer_win_hi, "stn_viewport_curtain", cap_start=False, cap_end=False, closed_ring=False, smooth=True, arc_uv=True, uv_u_scale=0.85, uv_v_scale=0.85)
    b.prism_loft(rings_outer_win_lo, "stn_viewport_curtain", cap_start=False, cap_end=False, closed_ring=False, smooth=True, arc_uv=True, uv_u_scale=0.85, uv_v_scale=0.85)
    b.prism_loft(rings_inner_win, "stn_viewport_curtain", cap_start=False, cap_end=False, closed_ring=False, smooth=True, arc_uv=True, uv_u_scale=0.85, uv_v_scale=0.85)
    b.prism_loft(rings_dorsal_louver, "stn_radiator_glow", cap_start=False, cap_end=False, closed_ring=False, smooth=True, trim_band=9, arc_uv=True)

    # Collision boxes along the 60° arc (4 chordal hulls)
    for k in range(4):
        ang = a_start + (a_end - a_start) * ((k + 0.5) / 4.0)
        ca, sa = math.cos(ang), math.sin(ang)
        b.add_col_box((R * ca, R * sa, 0.0), (30.0, 38.0, 20.0), rot_deg=(0.0, 0.0, math.degrees(ang)))

    # 2. Recessed Mechanical Spine Trench Pipelines & Subtle Architectural Trim Strips
    for dr_p, z_p, rad_p, pmat in (
        (-1.1, 8.5, 0.55, "stn_armor_titanium"),
        (0.0,  8.7, 0.62, "stn_armor_slate"),
        (1.1,  8.5, 0.55, "stn_armor_titanium"),
        (-1.0, -8.5, 0.55, "stn_armor_titanium"),
        (1.0,  -8.5, 0.55, "stn_armor_titanium"),
        (15.6, 0.0, 0.24, "stn_glow_amber"),
        (9.6,  11.0, 0.22, "stn_glow_cyan"),
        (-14.4, 3.0, 0.22, "stn_glow_cyan"),
    ):
        for i in range(segs):
            a0 = a_start + (a_end - a_start) * (i / segs)
            a1 = a_start + (a_end - a_start) * ((i + 1) / segs)
            b.cylinder(
                ((R + dr_p) * math.cos(a0), (R + dr_p) * math.sin(a0), z_p),
                ((R + dr_p) * math.cos(a1), (R + dr_p) * math.sin(a1), z_p),
                rad_p,
                rad_p,
                8,
                pmat,
                smooth=False,
            )

    # 3. External Armored Structural Compression Ribs (5 bulkheads every 12 deg) + Window Mullions (every 5 deg)
    for deg in (-24.0, -12.0, 0.0, 12.0, 24.0):
        ang = math.radians(deg)
        ca, sa = math.cos(ang), math.sin(ang)
        # Main clamping compression arch
        b.box((R * ca, R * sa, 0.0), (33.2, 3.8, 22.0), "stn_armor_slate", rot_deg=(0.0, 0.0, deg), bevel=0.38)
        b.box(((R + 16.4) * ca, (R + 16.4) * sa, 0.0), (2.2, 2.8, 12.8), "stn_armor_titanium", rot_deg=(0.0, 0.0, deg), bevel=0.22)
        b.box(((R - 14.8) * ca, (R - 14.8) * sa, 0.0), (1.8, 2.4, 11.4), "stn_armor_titanium", rot_deg=(0.0, 0.0, deg), bevel=0.18)
        if deg != 0.0:
            # Hazard stripe marker & dorsal cooling pod on rib
            b.box(((R + 17.55) * ca, (R + 17.55) * sa, 4.4), (0.35, 2.2, 2.2), "stn_trim_mega", rot_deg=(0.0, 0.0, deg), trim_band=0, trim_u=(0.0, 0.48))
            b.box(((R - 5.5) * ca, (R - 5.5) * sa, 11.2), (8.6, 3.4, 3.2), "stn_armor_titanium", rot_deg=(0.0, 0.0, deg), bevel=0.20)
            b.box(((R - 5.5) * ca, (R - 5.5) * sa, 12.85), (7.0, 2.2, 0.45), "stn_trim_mega", rot_deg=(0.0, 0.0, deg), trim_band=1)
            b.cylinder(((R + 7.2) * ca, (R + 7.2) * sa, 12.4), ((R + 7.2) * ca, (R + 7.2) * sa, 19.2), 0.28, 0.10, 8, "stn_armor_titanium")

    # Fine vertical window armor mullions & exterior hull armor cladding plates every 3° along curve!
    for m_i in range(19):
        deg = -27.0 + m_i * 3.0
        if abs(deg) in (0.0, 12.0, 24.0):
            continue
        ang = math.radians(deg)
        ca, sa = math.cos(ang), math.sin(ang)
        b.box(((R + 15.7) * ca, (R + 15.7) * sa, 0.0), (0.88, 0.76, 9.6), "stn_armor_charcoal", rot_deg=(0.0, 0.0, deg), bevel=0.08)
        b.box(((R - 14.5) * ca, (R - 14.5) * sa, 0.0), (0.78, 0.68, 5.8), "stn_armor_charcoal", rot_deg=(0.0, 0.0, deg), bevel=0.08)
        # Beveled lower outer hull armor plates & ventral spine cross-girders
        b.box(((R + 13.0) * ca, (R + 13.0) * sa, -7.2), (4.6, 5.2, 2.2), "stn_armor_slate", rot_deg=(0.0, 32.0, deg), bevel=0.14)
        if m_i % 2 == 0:
            b.box((R * ca, R * sa, 9.4), (7.6, 1.4, 1.2), "stn_armor_titanium", rot_deg=(0.0, 0.0, deg), bevel=0.10)
            b.box((R * ca, R * sa, -9.4), (7.6, 1.4, 1.2), "stn_armor_slate", rot_deg=(0.0, 0.0, deg), bevel=0.10)

    # Recessed Dorsal Service Equipment Modules (Tier-1 `flair_exhaust_louver` & `flair_pipe_manifold`!)
    for deg in (-18.0, 18.0):
        ang = math.radians(deg)
        ca, sa = math.cos(ang), math.sin(ang)
        b.add_atomic("flair_exhaust_louver", ((R - 7.0) * ca, (R - 7.0) * sa, 9.6), (0.0, 0.0, deg + 90.0), (1.8, 1.8, 1.8))
        b.add_atomic("flair_pipe_manifold",  ((R - 10.0) * ca, (R - 10.0) * sa, 9.6), (0.0, 0.0, deg - 90.0), (1.6, 1.6, 1.6))

    # 4. Central Segment Dorsal/Ventral Pressurized Docking Collar Nodes & Outer EVA Airlock Pod (deg = 0)
    for sz in (-1.0, 1.0):
        b.cylinder((R, 0.0, sz * 9.2), (R, 0.0, sz * 15.2), 6.8, 5.6, 32, "stn_armor_titanium", smooth=True)
        b.cylinder((R, 0.0, sz * 13.8), (R, 0.0, sz * 15.4), 5.9, 5.9, 32, "stn_trim_mega", cap=False, smooth=True, trim_band=5)
        b.cylinder((R, 0.0, sz * 15.0), (R, 0.0, sz * 15.8), 5.3, 5.3, 32, "stn_glow_cyan", smooth=True)
        b.cylinder((R, 0.0, sz * 15.5), (R, 0.0, sz * 16.1), 4.0, 4.0, 32, "stn_armor_charcoal", smooth=True)

    # Outer Radial Armored Shuttle/EVA Docking Airlock Bay Pod at deg = 0
    b.box((R + 18.6, 0.0, 4.0), (11.5, 16.4, 2.8), "stn_armor_titanium", bevel=0.35, collide=True)
    b.box((R + 18.6, 0.0, -6.6), (11.5, 16.4, 2.8), "stn_armor_titanium", bevel=0.35, collide=True)
    for sy in (-1.0, 1.0):
        b.box((R + 18.6, sy * 6.9, -1.3), (11.5, 2.8, 8.2), "stn_armor_slate", bevel=0.28, collide=True)
        b.box((R + 24.45, sy * 6.3, -1.3), (0.4, 1.1, 7.2), "stn_trim_mega", trim_band=0, trim_u=(0.0, 0.48))
    b.box((R + 16.0, 0.0, -1.3), (1.4, 11.4, 7.6), "stn_armor_charcoal")
    b.box((R + 18.8, 0.0, -5.0), (8.2, 11.2, 0.4), "stn_trim_mega", trim_band=6)
    b.box((R + 20.6, 0.0, -1.3), (0.24, 11.0, 7.2), "stn_glass_panoramic")
    b.box((R + 24.0, 0.0, 2.5), (0.42, 11.6, 0.48), "stn_glow_amber")
    b.box((R + 24.0, 0.0, -5.1), (0.42, 11.6, 0.48), "stn_glow_cyan")

    # 5. Twin Heavy Inward Space-Frame Radial Spoke Trusses + Pressurized Crew Transit Tubes!
    for deg in (-15.0, 15.0):
        ang = math.radians(deg)
        ca, sa = math.cos(ang), math.sin(ang)
        p_in = (46.0 * ca, 46.0 * sa, -7.0)
        p_out = (126.5 * ca, 126.5 * sa, -1.5)
        b.truss_beam(p_in, p_out, 5.0, 4.6, 8, "stn_truss_steel", chord_r=0.46, brace_r=0.24)
        # Pressurized titanium crew transit tube with bolted collar rings along spoke!
        b.cylinder(p_in, p_out, 1.85, 1.85, 16, "stn_armor_titanium", smooth=True)
        for frac in (0.20, 0.40, 0.60, 0.80):
            v_c = Vector(p_in).lerp(Vector(p_out), frac)
            v_d = (Vector(p_out) - Vector(p_in)).normalized()
            b.cylinder(tuple(v_c - v_d * 1.1), tuple(v_c + v_d * 1.1), 2.22, 2.22, 16, "stn_trim_mega", trim_band=5)

    b.add_socket("ring_seam_neg", (R * math.cos(a_start), R * math.sin(a_start), 0.0), (0.0, 0.0, -30.0), "ring_seam")
    b.add_socket("ring_seam_pos", (R * math.cos(a_end), R * math.sin(a_end), 0.0), (0.0, 0.0, 30.0), "ring_seam")
    b.add_socket("dorsal_collar", (R, 0.0, 15.8), (0.0, 0.0, 0.0), "docking_collar")
    b.add_socket("ventral_collar", (R, 0.0, -15.8), (180.0, 0.0, 0.0), "docking_collar")

    return b.build(load_textures=load_textures)


# ---------------------------------------------------------------------------
# 4. stn_docking_arm (~26 x 185 x 22 m | ~25k-40k tris)
#    Open Aerospace Space-Frame Boom, Twin Hangar Bay Pod, Cranes & Terminal Pad
# ---------------------------------------------------------------------------

def build_stn_docking_arm(load_textures: bool = True) -> Tuple[bpy.types.Object, bpy.types.Object, dict]:
    b = StationBuilder("stn_docking_arm")

    # Extends along +Y from y = 0.0 (ring attachment collar) to y = 186.0 m (outer telemetry needle!)
    # 1. Open Cross-Braced Aerospace Space-Frame Spine (y = 0..158 m)
    b.truss_beam((0.0, 0.0, 0.0), (0.0, 158.0, 0.0), 7.8, 6.8, 16, "stn_truss_steel", chord_r=0.52, brace_r=0.25)
    b.add_col_box((0.0, 79.0, 0.0), (8.6, 158.0, 7.6))

    # Twin Pressurized Titanium Crew/Cargo Transfer Tunnels + Approach Strobe Rails!
    for sx in (-1.0, 1.0):
        b.cylinder((sx * 2.6, 0.0, 4.1), (sx * 2.6, 144.0, 4.1), 1.45, 1.45, 16, "stn_armor_titanium", smooth=True)
        for ry in range(18, 142, 16):
            b.cylinder((sx * 2.6, float(ry) - 0.9, 4.1), (sx * 2.6, float(ry) + 0.9, 4.1), 1.72, 1.72, 16, "stn_trim_mega", trim_band=5)
        # Flanking approach strobe rail booms
        b.cylinder((sx * 4.4, 6.0, -2.8), (sx * 4.4, 146.0, -2.8), 0.24, 0.24, 8, "stn_glow_cyan")
        for ry in range(16, 148, 12):
            b.box((sx * 4.6, float(ry), -2.8), (0.65, 1.1, 0.65), "stn_glow_amber")

    # Root Mounting Collar & Armored Transition Gusset (y = 0..15 m)
    b.box((0.0, 7.0, 0.0), (15.6, 14.0, 12.8), "stn_armor_charcoal", bevel=0.65, collide=True)
    b.box((0.0, 7.0, 0.0), (16.4, 4.4, 13.4), "stn_armor_titanium", bevel=0.35)
    b.box((0.0, 12.2, 0.0), (16.0, 1.8, 11.4), "stn_radiator_glow", trim_band=9)
    b.box((0.0, 2.2, 0.0), (16.0, 1.6, 11.4), "stn_trim_mega", trim_band=0, trim_u=(0.0, 0.48))

    # 2. Pressurized Twin Hangar Bay Pod (y = 42..86 m — 7 m Deep Recessed Flyable Bays!)
    hy = 64.0
    # Solid central pressure divider spine + heavy stepped top/bottom armor decks
    b.box((0.0, hy, -0.4), (11.6, 42.0, 15.2), "stn_armor_charcoal", bevel=0.55, collide=True)
    b.box((0.0, hy, 6.4),  (27.2, 43.2, 3.6),  "stn_armor_charcoal", bevel=0.50, collide=True)
    b.box((0.0, hy, -6.8), (27.2, 43.2, 3.4),  "stn_armor_charcoal", bevel=0.50, collide=True)
    b.box((0.0, hy, 8.8),  (19.2, 34.0, 2.4),  "stn_armor_titanium", bevel=0.38)
    # Armored front/rear hangar bulkhead end-caps + recessed cooling louvers & stencil ID plates!
    for sy in (-1.0, 1.0):
        b.box((0.0, hy + sy * 17.6, -0.2), (27.0, 7.8, 13.6), "stn_armor_slate", bevel=0.45, collide=True)
        b.box((0.0, hy + sy * 21.6, 0.2),  (16.0, 0.6, 5.2),  "stn_trim_mega", trim_band=1)
        b.box((0.0, hy + sy * 21.6, 5.2),  (14.0, 0.5, 2.0),  "stn_trim_mega", trim_band=8, trim_u=(0.0, 0.22))

    # Deep Recessed Flyable Hangar Bay Portals on BOTH +/-X Faces!
    for sx in (-1.0, 1.0):
        # Cantilevered armored blast brow hood & landing sill apron
        b.box((sx * 14.2, hy, 6.0),  (3.6, 30.0, 2.4), "stn_armor_titanium", bevel=0.25)
        b.box((sx * 14.2, hy, -6.2), (3.6, 30.0, 2.0), "stn_armor_titanium", bevel=0.25)
        # Perforated catwalk grating interior hangar floor + hazard threshold strip (Band 6 & Band 0!)
        b.box((sx * 9.8, hy, -5.0), (8.2, 27.6, 0.42), "stn_trim_mega", trim_band=6)
        b.box((sx * 14.2, hy, -5.1), (1.8, 27.4, 0.45), "stn_trim_mega", trim_band=0, trim_u=(0.0, 0.48))
        # Overhead hangar ceiling structural light ribs & floor approach guide bars
        for ry in (-9.0, -3.0, 3.0, 9.0):
            b.box((sx * 9.8, hy + ry, 4.4), (7.2, 1.05, 0.55), "stn_armor_charcoal")
            b.box((sx * 9.8, hy + ry, 4.05), (6.6, 0.55, 0.28), "stn_glow_warm")
            b.box((sx * 9.8, hy + ry, -4.72), (6.8, 0.45, 0.16), "stn_glow_amber")
        # Back interior hangar service bulkhead + fuel/umbilical manifolds + illuminated bay banner
        b.box((sx * 5.9, hy, -0.2), (0.4, 25.0, 8.8), "stn_armor_slate")
        b.box((sx * 6.2, hy, 2.2),  (0.3, 19.0, 1.3), "stn_glow_warm")
        for py_u in (-8.0, 8.0):
            b.cylinder((sx * 6.3, hy + py_u, -4.8), (sx * 6.3, hy + py_u, 4.2), 0.48, 0.48, 10, "stn_armor_titanium")
        # Translucent atmospheric containment shield + luminous cyan/amber portal frame
        b.box((sx * 12.6, hy, -0.2), (0.22, 27.4, 9.6), "stn_glass_panoramic")
        b.box((sx * 14.8, hy, 4.8),  (0.45, 28.4, 0.58), "stn_glow_amber")
        b.box((sx * 14.8, hy, -5.2), (0.45, 28.4, 0.58), "stn_glow_cyan")
        for dy in (-13.8, 13.8):
            b.box((sx * 14.6, hy + dy, -0.2), (0.95, 1.35, 10.6), "stn_trim_mega", trim_band=0, trim_u=(0.0, 0.48))

    # External Articulated Dorsal Cargo Clamp Cranes & Tier-1 Aerospace Service Modules atop Hangar Pod!
    for cy_c in (hy - 11.5, hy + 11.5):
        b.box((0.0, cy_c, 10.4), (16.8, 1.2, 1.0), "stn_truss_steel", bevel=0.1)
        for sx in (-1.0, 1.0):
            b.box((sx * 8.2, cy_c, 12.4), (1.8, 2.2, 3.6), "stn_armor_titanium", bevel=0.15)
            # Cantilevered articulated crane boom reaching out over hangar approach!
            b.truss_beam((sx * 8.2, cy_c, 13.8), (sx * 16.5, cy_c, 11.4), 1.4, 1.4, 4, "stn_truss_steel", chord_r=0.18, brace_r=0.09, node_collars=False)
            b.box((sx * 16.5, cy_c, 10.2), (1.4, 1.8, 1.8), "stn_trim_mega", trim_band=0, trim_u=(0.0, 0.48))

    # Real Pillar 2A Tier-1 `flair_pipe_manifold`, `flair_exhaust_louver` & `roof_radar_mast` detailing!
    b.add_atomic("flair_pipe_manifold",  (0.0, hy - 21.8, -1.8), (0.0, 0.0, 180.0), (2.4, 2.0, 2.4))
    b.add_atomic("flair_pipe_manifold",  (0.0, hy + 21.8, -1.8), (0.0, 0.0, 0.0),   (2.4, 2.0, 2.4))
    b.add_atomic("flair_exhaust_louver", (-10.2, hy - 15.0, 8.2), (0.0, 0.0, 90.0), (1.8, 1.8, 1.8))
    b.add_atomic("flair_exhaust_louver", (10.2,  hy + 15.0, 8.2), (0.0, 0.0, -90.0),(1.8, 1.8, 1.8))
    b.add_atomic("roof_radar_mast",      (9.5,   hy - 6.0, 9.9),  (0.0, 0.0, -35.0),(1.8, 1.8, 1.8))

    # Armored Boom Side-Shroud Rib Collars & Cryo Transfer Pipes along open truss sections
    for by_r in (20.0, 30.0, 96.0, 106.0):
        b.box((0.0, by_r, 0.0), (10.2, 2.6, 9.2), "stn_armor_slate", bevel=0.25)
        b.box((0.0, by_r, 4.9), (9.0, 1.6, 1.2), "stn_armor_titanium", bevel=0.12)
        for sx in (-1.0, 1.0):
            b.box((sx * 5.2, by_r, 0.0), (0.45, 1.8, 5.4), "stn_radiator_glow", trim_band=9)

    # Dorsal Hangar ATC Control Blister with Illuminated `stn_viewport_curtain` Windows!
    b.cylinder((0.0, hy, 9.8), (0.0, hy, 14.8), 4.6, 3.6, 20, "stn_armor_titanium", smooth=True)
    b.cylinder((0.0, hy, 11.4), (0.0, hy, 13.4), 4.35, 3.95, 20, "stn_viewport_curtain", cap=False, smooth=True, radial_uv=True)
    b.cylinder((0.0, hy, 14.8), (0.0, hy, 22.8), 0.36, 0.12, 10, "stn_armor_titanium")
    b.cylinder((0.0, hy, 22.4), (0.0, hy, 23.6), 0.36, 0.22, 10, "stn_glow_red")

    # 3. Outer Docking Terminal & Ship Landing Pad (y = 116..156 m)
    py = 136.0
    # Octagonal chamfered armored landing pad platform (28 x 38 m)
    pad_poly = [
        (-10.5, py - 19.0), (10.5, py - 19.0), (14.5, py - 14.5), (14.5, py + 14.5),
        (10.5, py + 19.0), (-10.5, py + 19.0), (-14.5, py + 14.5), (-14.5, py - 14.5),
    ]
    b.prism_loft(
        [
            [(x, y, -2.4) for x, y in pad_poly],
            [(x, y,  4.2) for x, y in pad_poly],
        ],
        "stn_armor_slate",
        cap_start=True,
        cap_end=True,
    )
    b.add_col_box((0.0, py, 0.9), (28.0, 37.0, 6.6))
    # Bolted steel landing deck surface + hazard apron borders + PAD A stencil!
    b.box((0.0, py, 4.35), (22.4, 30.0, 0.38), "stn_armor_charcoal", bevel=0.12)
    b.box((0.0, py - 13.8, 4.56), (18.4, 1.8, 0.10), "stn_trim_mega", trim_band=0, trim_u=(0.0, 0.48))
    b.box((0.0, py + 13.8, 4.56), (18.4, 1.8, 0.10), "stn_trim_mega", trim_band=0, trim_u=(0.0, 0.48))
    b.box((0.0, py, 4.56), (8.6, 3.8, 0.10), "stn_trim_mega", trim_band=8, trim_u=(0.33, 0.50))

    # Recessed Amber/Cyan Landing Perimeter Bars, Corner Strobe Pylons & Articulated Ship Umbilical Arms!
    for sx in (-1.0, 1.0):
        b.box((sx * 10.6, py, 4.56), (0.65, 25.0, 0.18), "stn_glow_amber")
        for sy in (-13.6, 13.6):
            b.cylinder((sx * 12.6, py + sy, 4.0), (sx * 12.6, py + sy, 8.6), 0.52, 0.32, 10, "stn_armor_titanium")
            b.cylinder((sx * 12.6, py + sy, 8.4), (sx * 12.6, py + sy, 9.3), 0.46, 0.32, 10, "stn_glow_cyan")
        # Articulated Ship-Docking Umbilical Gantry Arm canted over landing pad!
        b.box((sx * 13.2, py, 7.2), (2.4, 4.4, 6.2), "stn_armor_titanium", bevel=0.2)
        b.truss_beam((sx * 12.4, py, 9.6), (sx * 6.8, py, 8.2), 1.6, 1.6, 4, "stn_truss_steel", chord_r=0.18, brace_r=0.09, node_collars=False)
        b.cylinder((sx * 7.2, py, 8.2), (sx * 6.2, py, 8.2), 1.05, 1.05, 12, "stn_trim_mega", trim_band=5)
        # Underslung station-keeping thruster pods
        b.cylinder((sx * 9.0, py, -2.2), (sx * 9.0, py, -9.2), 3.4, 2.2, 16, "stn_armor_charcoal", smooth=True)
        b.cylinder((sx * 9.0, py, -9.0), (sx * 9.0, py, -9.9), 2.0, 1.8, 16, "stn_glow_cyan", smooth=True)

    # Pad Traffic Control Kiosk
    b.box((-11.8, py - 9.0, 7.2), (4.8, 9.2, 5.8), "stn_armor_charcoal", bevel=0.28, collide=True)
    b.box((-9.3,  py - 9.0, 7.8), (0.35, 7.4, 2.8), "stn_viewport_curtain")

    # 4. Outer Tapered Telemetry & Approach Beacon Needle (y = 156..186 m)
    b.truss_beam((0.0, 154.0, 0.0), (0.0, 171.0, 0.0), 3.6, 3.2, 4, "stn_truss_steel", chord_r=0.28, brace_r=0.14)
    b.cylinder((0.0, 170.0, 0.0), (0.0, 186.0, 0.0), 1.05, 0.16, 12, "stn_armor_titanium", smooth=True)
    b.parabolic_dish((0.0, 168.0, 3.4), (0.0, 0.85, 0.52), 2.6, 0.85, "stn_armor_titanium", segs=16, rings_n=3)
    b.cylinder((-11.5, 172.5, 0.0), (11.5, 172.5, 0.0), 0.24, 0.24, 8, "stn_armor_titanium")
    b.cylinder((0.0, 172.5, -8.0), (0.0, 172.5, 8.0), 0.24, 0.24, 8, "stn_armor_titanium")
    b.cylinder((0.0, 185.2, 0.0), (0.0, 186.8, 0.0), 0.45, 0.24, 10, "stn_glow_red")

    b.add_socket("arm_root", (0.0, 0.0, 0.0), (0.0, 0.0, 180.0), "docking_arm")
    b.add_socket("hangar_bay_east", (14.2, hy, -0.2), (0.0, 0.0, 0.0), "hangar_portal")
    b.add_socket("hangar_bay_west", (-14.2, hy, -0.2), (0.0, 0.0, 180.0), "hangar_portal")
    b.add_socket("outer_landing_pad", (0.0, py, 4.6), (0.0, 0.0, 0.0), "landing_pad")

    return b.build(load_textures=load_textures)


# ---------------------------------------------------------------------------
# 5. stn_ventral_fuel_mast (~38 x 38 x 215 m | ~30k-50k tris)
#    Counter-Ring, 32-Seg Cryo Spheres in Hex Truss Cages & Lattice Beacon Needle
# ---------------------------------------------------------------------------

def build_stn_ventral_fuel_mast(load_textures: bool = True) -> Tuple[bpy.types.Object, bpy.types.Object, dict]:
    b = StationBuilder("stn_ventral_fuel_mast")

    # Descends vertically from z = 0.0 (core ventral socket) down to z = -215.0 m!
    # 1. Heavy 32-Seg Armored Upper Neck & Reactor Interface Collar (z = 0..-36 m)
    b.cylinder((0.0, 0.0, 0.0), (0.0, 0.0, -12.5), 14.8, 10.4, 32, "stn_armor_charcoal", smooth=True)
    b.cylinder((0.0, 0.0, -2.5), (0.0, 0.0, -5.2), 14.4, 13.6, 32, "stn_trim_mega", cap=False, smooth=True, trim_band=5)
    b.cylinder((0.0, 0.0, -9.5), (0.0, 0.0, -11.8), 11.8, 11.0, 32, "stn_radiator_glow", cap=False, smooth=True, trim_band=9)
    b.cylinder((0.0, 0.0, -12.5), (0.0, 0.0, -36.0), 8.2, 6.8, 24, "stn_armor_slate", smooth=True)
    # 8 radial structural gusset fins around upper reactor neck
    for k in range(8):
        deg = k * 45.0
        ang = math.radians(deg)
        b.box((math.cos(ang) * 9.5, math.sin(ang) * 9.5, -18.0), (4.6, 1.3, 18.0), "stn_armor_titanium", rot_deg=(0.0, 0.0, deg), bevel=0.15)

    # Heavy 16-Bay Open Space-Frame Engineering Spine (z = -12..-164 m)
    b.truss_beam((0.0, 0.0, -12.0), (0.0, 0.0, -164.0), 8.6, 8.6, 16, "stn_truss_steel", chord_r=0.52, brace_r=0.25)
    b.add_col_box((0.0, 0.0, -84.0), (15.0, 15.0, 164.0))

    # Central Glowing Cyan Plasma / Cryo-Condenser Core Column + Armored Containment Baffle Rings!
    b.cylinder((0.0, 0.0, -16.0), (0.0, 0.0, -160.0), 1.95, 1.55, 20, "stn_glow_cyan", smooth=True)
    for rz in range(-28, -158, 14):
        b.hollow_ring((0.0, 0.0, float(rz)), 4.2, 2.2, -0.75, 0.75, 24, "stn_armor_titanium", smooth=True)
        if rz in (-64, -106, -148):
            # Glowing blue-amber reactor condenser baffle ring!
            b.hollow_ring((0.0, 0.0, float(rz)), 6.2, 4.4, -0.95, 0.95, 32, "stn_radiator_glow", smooth=True, trim_band=9)
            b.hollow_ring((0.0, 0.0, float(rz)), 6.5, 6.1, -0.35, 0.35, 32, "stn_glow_cyan", smooth=True)

    # 2. Secondary Counter-Rotating Engineering & Condenser Ring at z = -46 m (R = 48 m, 48-seg smooth!)
    rc = 48.0
    zc = -46.0
    c_segs = 48
    cr_profile = [
        (-4.6, -3.0),
        (4.6,  -3.0),
        (5.6,  -0.9),
        (5.6,   0.9),
        (4.6,   3.0),
        (-4.6,  3.0),
        (-5.6,  0.9),
        (-5.6, -0.9),
    ]
    c_rings = []
    c_rad_out = []
    c_glow_in = []
    for i in range(c_segs + 1):
        ang = 2.0 * math.pi * i / c_segs
        ca, sa = math.cos(ang), math.sin(ang)
        c_rings.append([((rc + dr) * ca, (rc + dr) * sa, zc + dz) for dr, dz in cr_profile])
        c_rad_out.append([
            ((rc + 5.75) * ca, (rc + 5.75) * sa, zc - 0.85),
            ((rc + 5.75) * ca, (rc + 5.75) * sa, zc + 0.85),
        ])
        c_glow_in.append([
            ((rc - 5.75) * ca, (rc - 5.75) * sa, zc - 0.55),
            ((rc - 5.75) * ca, (rc - 5.75) * sa, zc + 0.55),
        ])
    b.prism_loft(c_rings, "stn_armor_charcoal", cap_start=False, cap_end=False, smooth=True)
    b.prism_loft(c_rad_out, "stn_radiator_glow", cap_start=False, cap_end=False, closed_ring=False, smooth=True, trim_band=9, arc_uv=True)
    b.prism_loft(c_glow_in, "stn_glow_cyan", cap_start=False, cap_end=False, closed_ring=False, smooth=True)

    # 12 External Titanium Compression Clamp Ribs around Counter-Ring + 4 Spoke Trusses & Transfer Pipes
    for k in range(12):
        deg = k * 30.0
        ang = math.radians(deg)
        ca, sa = math.cos(ang), math.sin(ang)
        b.box((rc * ca, rc * sa, zc), (12.2, 2.2, 7.0), "stn_armor_titanium", rot_deg=(0.0, 0.0, deg), bevel=0.22)
    for k in range(4):
        ang = math.radians(45.0 + k * 90.0)
        ca, sa = math.cos(ang), math.sin(ang)
        b.truss_beam((6.0 * ca, 6.0 * sa, zc), ((rc - 4.8) * ca, (rc - 4.8) * sa, zc), 2.8, 2.6, 5, "stn_truss_steel", chord_r=0.30, brace_r=0.15)
        b.cylinder((6.0 * ca, 6.0 * sa, zc + 1.8), ((rc - 4.8) * ca, (rc - 4.8) * sa, zc + 1.8), 0.72, 0.72, 10, "stn_armor_titanium")

    # 3. Twin Vertical Clusters of Smooth 32-Segment Ribbed Cryogenic Propellant Spheres in Hex Truss Cages!
    tank_zs = (-76.0, -98.0, -120.0, -142.0)
    tank_r = 7.6
    tank_off = 13.6
    for tz in tank_zs:
        # Heavy horizontal fuel manifold yoke + twin overhead transfer pipelines
        b.box((0.0, 0.0, tz), (tank_off * 2.0, 6.8, 4.4), "stn_armor_slate", bevel=0.38, collide=True)
        for dy_p in (-2.4, 2.4):
            b.cylinder((-tank_off, dy_p, tz + 3.4), (tank_off, dy_p, tz + 3.4), 0.78, 0.78, 10, "stn_armor_titanium")
            b.cylinder((-tank_off, dy_p, tz - 3.4), (tank_off, dy_p, tz - 3.4), 0.68, 0.68, 10, "stn_armor_titanium")

        for sx in (-1.0, 1.0):
            tx = sx * tank_off
            # Smooth 32x20 gleaming metallic cryogenic propellant sphere!
            b.sphere((tx, 0.0, tz), tank_r, 32, 20, "stn_cryo_chrome", smooth=True)
            b.add_col_box((tx, 0.0, tz), (tank_r * 1.95, tank_r * 1.95, tank_r * 1.95))

            # Bolted Equatorial Titanium Pressure Collar (Band 5) + Amber Cryo Status Strip
            b.cylinder((tx, 0.0, tz - 0.85), (tx, 0.0, tz + 0.85), tank_r * 1.045, tank_r * 1.045, 32, "stn_trim_mega", cap=False, smooth=True, trim_band=5)
            b.cylinder((tx, 0.0, tz - 0.22), (tx, 0.0, tz + 0.22), tank_r * 1.062, tank_r * 1.062, 32, "stn_glow_amber", cap=False, smooth=True)

            # Polar cryogenic pressure relief valve domes (top & bottom)
            for sz in (-1.0, 1.0):
                b.cylinder((tx, 0.0, tz + sz * (tank_r - 0.5)), (tx, 0.0, tz + sz * (tank_r + 1.35)), 2.2, 1.35, 16, "stn_armor_charcoal", smooth=True)
                b.cylinder((tx, 0.0, tz + sz * (tank_r + 1.1)), (tx, 0.0, tz + sz * (tank_r + 1.55)), 1.55, 1.55, 16, "stn_trim_mega", trim_band=5)

            # Open Hexagonal Structural Steel Truss Cage locking every sphere!
            cage_r = tank_r + 0.88
            cage_h = tank_r * 0.78
            hex_pts_top = []
            hex_pts_bot = []
            for k in range(6):
                ang = math.radians(k * 60.0 + 30.0)
                px = tx + cage_r * math.cos(ang)
                py = cage_r * math.sin(ang)
                hex_pts_top.append((px, py, tz + cage_h))
                hex_pts_bot.append((px, py, tz - cage_h))
                # Vertical cage stanchion
                b.cylinder((px, py, tz - cage_h), (px, py, tz + cage_h), 0.30, 0.30, 8, "stn_truss_steel", smooth=False)
            for k in range(6):
                kn = (k + 1) % 6
                # Upper & lower hex perimeter beams + diagonal sway struts
                b.cylinder(hex_pts_top[k], hex_pts_top[kn], 0.32, 0.32, 8, "stn_armor_slate", smooth=False)
                b.cylinder(hex_pts_bot[k], hex_pts_bot[kn], 0.32, 0.32, 8, "stn_armor_slate", smooth=False)
                if k % 2 == 0:
                    b.cylinder(hex_pts_bot[k], hex_pts_top[kn], 0.18, 0.18, 6, "stn_truss_steel", smooth=False)
                else:
                    b.cylinder(hex_pts_top[k], hex_pts_bot[kn], 0.18, 0.18, 6, "stn_truss_steel", smooth=False)
            # Fuel feeder manifold connecting sphere pole back into central spine!
            b.cylinder((tx, 0.0, tz + tank_r + 1.0), (sx * 4.2, 0.0, tz + tank_r + 1.0), 0.62, 0.62, 10, "stn_armor_titanium")

    # 4 Secondary Auxiliary Cryogenic Buffer Spheres on +/-Y axis (24x16 smooth!)
    for tz in (-87.0, -131.0):
        for sy in (-1.0, 1.0):
            ty = sy * 10.6
            b.sphere((0.0, ty, tz), 4.6, 24, 16, "stn_cryo_chrome", smooth=True)
            b.cylinder((0.0, ty, tz - 0.55), (0.0, ty, tz + 0.55), 4.82, 4.82, 24, "stn_trim_mega", cap=False, smooth=True, trim_band=5)
            b.cylinder((0.0, sy * 4.2, tz), (0.0, ty - sy * 4.2, tz), 1.15, 1.15, 10, "stn_armor_slate")

    # 4. Towering Ventral Lattice Comms & Navigation Beacon Needle (z = -160..-215 m)
    b.cylinder((0.0, 0.0, -158.0), (0.0, 0.0, -174.0), 5.2, 2.2, 20, "stn_armor_charcoal", smooth=True)
    b.truss_beam((0.0, 0.0, -162.0), (0.0, 0.0, -196.0), 4.0, 4.0, 6, "stn_truss_steel", chord_r=0.28, brace_r=0.14)
    b.cylinder((0.0, 0.0, -174.0), (0.0, 0.0, -215.0), 1.45, 0.18, 12, "stn_armor_titanium", smooth=True)
    # 4 Swept Armored Lattice Fin Stabilizers + Deep-Space Telemetry Dishes
    for k in range(4):
        deg = k * 90.0
        ang = math.radians(deg)
        ca, sa = math.cos(ang), math.sin(ang)
        b.box((ca * 5.2, sa * 5.2, -176.0), (8.8, 0.95, 24.0), "stn_armor_slate", rot_deg=(0.0, 0.0, deg), bevel=0.15)
        b.box((ca * 9.5, sa * 9.5, -176.0), (0.55, 0.65, 20.0), "stn_radiator_glow", rot_deg=(0.0, 0.0, deg), trim_band=9)
        if k in (0, 2):
            b.parabolic_dish((ca * 5.6, sa * 5.6, -162.0), (ca * 0.88, sa * 0.88, -0.46), 3.2, 1.0, "stn_armor_titanium", segs=16, rings_n=3)
    # Crimson Ventral Tip Navigation Strobe
    b.cylinder((0.0, 0.0, -213.8), (0.0, 0.0, -215.6), 0.50, 0.26, 12, "stn_glow_red")

    b.add_socket("top_core_mount", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), "ventral_mast")
    b.add_socket("ventral_tip_beacon", (0.0, 0.0, -215.5), (180.0, 0.0, 0.0), "beacon")

    return b.build(load_textures=load_textures)


# ---------------------------------------------------------------------------
# Build All 5 Tier-2 Station Assemblies + Full ~650 m `stn_assembled_orbital`
# ---------------------------------------------------------------------------

def build_station_kit(load_textures: bool = True) -> Tuple[Dict[str, Tuple[bpy.types.Object, bpy.types.Object, dict]], bpy.types.Object, dict]:
    """Builds all 5 modular orbital station sub-assemblies plus the full ~650 m `stn_assembled_orbital`."""
    builders = {
        "stn_central_core": build_stn_central_core,
        "stn_solar_sail_pair": build_stn_solar_sail_pair,
        "stn_hab_ring_segment": build_stn_hab_ring_segment,
        "stn_docking_arm": build_stn_docking_arm,
        "stn_ventral_fuel_mast": build_stn_ventral_fuel_mast,
    }
    kit: Dict[str, Tuple[bpy.types.Object, bpy.types.Object, dict]] = {}
    for name, fn in builders.items():
        kit[name] = fn(load_textures=load_textures)

    # Assemble `stn_assembled_orbital` (~650 m diameter Concord Highport Orbital Station!)
    asm_col = bpy.data.collections.new("stn_assembled_orbital")
    bpy.context.scene.collection.children.link(asm_col)

    def place(
        asset_name: str,
        loc: Tuple[float, float, float],
        rot_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: Tuple[float, float, float] = (1.0, 1.0, 1.0),
        tag: str = "",
    ) -> bpy.types.Object:
        src_obj = kit[asset_name][0]
        inst = bpy.data.objects.new(f"orbital_{asset_name}_{tag}", src_obj.data)
        inst.location = Vector(loc)
        inst.rotation_euler = Euler((math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])), "XYZ")
        inst.scale = Vector(scale)
        asm_col.objects.link(inst)
        return inst

    # 1. Armored Central Nexus Core (with Walkable Galleria Atrium at origin!)
    place("stn_central_core", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), tag="core")

    # 2. Towering Twin Dorsal Thermal-Radiator Wing Pylons (z = +44.5..245 m)
    place("stn_solar_sail_pair", (0.0, 0.0, 44.5), (0.0, 0.0, 18.0), tag="dorsal_sails")

    # 3. Seamless 280 m Diameter Rotating Habitation & Promenade Ring (6 x 60° modular arcs!)
    for k in range(6):
        place("stn_hab_ring_segment", (0.0, 0.0, -2.0), (0.0, 0.0, k * 60.0), tag=f"ring_{k}")

    # 4. Cruciform Radial Docking & Hangar Arms (4 booms extending from R=140 out to R=326 -> ~652 m span!)
    for idx, deg in enumerate((0.0, 90.0, 180.0, 270.0)):
        rad = math.radians(deg)
        r_attach = 140.0
        place(
            "stn_docking_arm",
            (r_attach * math.cos(rad), r_attach * math.sin(rad), -3.5),
            (0.0, 0.0, deg - 90.0),
            tag=f"arm_{idx}",
        )

    # 5. Ventral Cryogenic Fuel Mast, Counter-Ring & 12 Spherical Tanks (z = -43.5..-259 m)
    place("stn_ventral_fuel_mast", (0.0, 0.0, -43.5), (0.0, 0.0, 22.0), tag="ventral_mast")

    # 6. Underslung Capital Freight & Drydock Keel Spine (gives grounded asymmetric mega-silhouette!)
    kb = StationBuilder("stn_orbital_keel")
    kb.box((0.0, -82.0, -25.0), (28.0, 96.0, 17.5), "stn_armor_charcoal", bevel=1.2)
    kb.box((0.0, -124.0, -25.0), (22.0, 30.0, 15.0), "stn_armor_titanium", bevel=0.9)
    kb.box((0.0, -82.0, -15.6), (18.0, 74.0, 2.2), "stn_armor_slate", bevel=0.4)
    # Recessed Capital Drydock Hangar Bays along keel flanks
    for sx in (-1.0, 1.0):
        kb.box((sx * 14.0, -80.0, -25.0), (1.0, 52.0, 10.4), "stn_armor_slate")
        kb.box((sx * 14.3, -80.0, -25.0), (0.25, 48.0, 8.2), "stn_glass_panoramic")
        kb.box((sx * 14.5, -80.0, -20.2), (0.55, 52.5, 0.85), "stn_radiator_glow", trim_band=9)
        kb.box((sx * 14.5, -80.0, -29.8), (0.55, 52.5, 0.85), "stn_glow_cyan")
        for by in (-98.0, -80.0, -62.0):
            kb.box((sx * 14.4, by, -25.0), (1.1, 1.8, 10.6), "stn_armor_titanium")
    kb.truss_beam((0.0, -28.0, -23.0), (0.0, -134.0, -6.5), 6.4, 5.4, 8, "stn_truss_steel", chord_r=0.48, brace_r=0.24)
    keel_obj, keel_col, _ = kb.build(load_textures=load_textures)
    bpy.context.scene.collection.objects.unlink(keel_obj)
    asm_col.objects.link(keel_obj)
    bpy.data.objects.remove(keel_col, do_unlink=True)

    # Parent Empty for clean GLB export of `stn_assembled_orbital`
    asm_root = bpy.data.objects.new("stn_assembled_orbital", None)
    asm_col.objects.link(asm_root)
    for obj in list(asm_col.objects):
        if obj is not asm_root:
            obj.parent = asm_root

    asm_tris = sum(
        len(o.data.loop_triangles)
        for o in asm_col.objects
        if o.type == "MESH"
    )
    asm_meta = {
        "name": "stn_assembled_orbital",
        "category": "orbital_station_assembled",
        "dimensions_m": [652.0, 652.0, 505.0],
        "instance_count": len([o for o in asm_col.objects if o.type == "MESH"]),
        "triangles_instanced_total": asm_tris,
    }
    return kit, asm_root, asm_meta


def write_station_manifest(
    out_dir: str,
    kit: Dict[str, Tuple[bpy.types.Object, bpy.types.Object, dict]],
    asm_meta: dict,
) -> str:
    os.makedirs(out_dir, exist_ok=True)
    manifest = {
        "kit": "concord_orbital_station",
        "version": 2,
        "units": "meters",
        "pbr_textures_dir": "SourceAssets/generated/location_textures",
        "assets": {name: meta for name, (_, _, meta) in kit.items()},
        "assembled_station": asm_meta,
    }
    path = os.path.join(out_dir, "station_kit.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    return path

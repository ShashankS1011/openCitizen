"""High-Detail Hero City / Civic Architectural Sub-Assembly Kit (Tier 2 — Pillar 2C).

Original futuristic neo-arctic aerospace capital identity (Highspire / Meridian):
  1. city_hero_spire        (~70 x 55 x 248 m, ~50k-75k tris) — Sovereign Triple-Flange
                             Hero Skyscraper with swept exoskeleton piers, illuminated
                             2K PBR curtain-wall atrium, cantilevered sky-bridges,
                             winged halo crown & walkable Tier-1 composed Grand Concourse Lobby.
  2. city_tower_tapered     (~36 x 36 x 146 m, ~24k-38k tris) — Stepped Exoskeleton Corporate Tower.
  3. city_tower_blade       (~28 x 48 x 174 m, ~24k-38k tris) — Cantilevered Fin-Blade Skyscraper
                             with recessed sky-garden notches & slashed aerospace crown.
  4. city_needle_spire      (~24 x 24 x 198 m, ~22k-36k tris) — Octagonal Observation Needle Spire
                             with 8 tapering ribs, recessed louver collars & sky-observatory pod.
  5. city_plaza_dome        (~80 x 80 x 31 m,  ~35k-55k tris) — Monumental Ribbed Geodesic Civic
                             Transit Dome with Tier-1 perimeter concourse & terraced plaza.
  6. city_transit_viaduct   (~14 x 48 x 26 m,  ~12k-20k tris) — Cantilevered Y-Pylon Elevated
                             Maglev Causeway with illuminated guideways & glass windscreens.
  7. city_spaceport_hangar  (~64 x 56 x 25 m,  ~28k-42k tris) — Walkable Terraced Civic Spaceport
                             Hangar with chamfered blast-door portal, gantry trusses & ATC tower.
  8. city_skyline_demo      (~650 m wide) — Full snow-draped lakeside alpine skyline composition.

All macro surfaces bind to Pillar 2A's 2048x2048 PBR texture maps
(`SourceAssets/generated/location_textures/`) with DirectX->OpenGL normal G-flip,
ORM roughness/metallic unpacking, lit `_emi` curtain-wall windows, and trim-sheet UV bands.
Walkable ground podiums, lobbies, plazas, hangars, and rooftop penthouses directly compose
Tier-1 `loc_kit.atomic` modules with full bevels, weighted normals, and collision hulls.
"""

from __future__ import annotations

import json
import math
import os
import random
import sys
from typing import Dict, List, Optional, Sequence, Tuple

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

from loc_kit import atomic as atomic_kit  # noqa: E402
from loc_kit import geom as loc_geom  # noqa: E402


# ---------------------------------------------------------------------------
# Tier-0 2K PBR Material Library (Macro Skyscraper + Civic Architectural Scale)
# ---------------------------------------------------------------------------

CITY_MATERIAL_SPECS: Dict[str, dict] = {
    # Crisp neo-arctic aerospace white composite cladding (2K panel seams + bevel normals)
    "city_white_cladding": {
        "tex_set": "loc_white_cladding",
        "uv_scale": 0.11,
        "tint": (0.95, 0.97, 1.00),
        "rough": 0.30,
        "metal": 0.14,
        "normal_strength": 0.95,
    },
    # Cool platinum secondary composite cladding for multi-tone architectural layering
    "city_platinum_cladding": {
        "tex_set": "loc_white_cladding",
        "uv_scale": 0.125,
        "tint": (0.72, 0.77, 0.84),
        "rough": 0.34,
        "metal": 0.28,
        "normal_strength": 0.90,
    },
    # Deep aerospace gunmetal titanium exoskeleton & mechanical fascia
    "city_dark_titanium": {
        "tex_set": "loc_industrial_steel",
        "uv_scale": 0.13,
        "tint": (0.24, 0.28, 0.35),
        "rough": 0.34,
        "metal": 0.82,
        "normal_strength": 0.90,
    },
    # Mid slate-steel structural ribs, spandrels, mullions & hangar frames
    "city_slate_steel": {
        "tex_set": "loc_industrial_steel",
        "uv_scale": 0.16,
        "tint": (0.40, 0.45, 0.52),
        "rough": 0.38,
        "metal": 0.76,
        "normal_strength": 0.85,
    },
    # Bright brushed silver-titanium alloy (spires, columns, elevator trim)
    "city_brushed_alloy": {
        "tex_set": "loc_industrial_steel",
        "uv_scale": 0.24,
        "tint": (0.76, 0.81, 0.87),
        "rough": 0.24,
        "metal": 0.90,
        "normal_strength": 0.55,
    },
    # 2K skyscraper curtain-wall glazing with glowing warm/cool interior office windows (`_emi`)!
    # uv_scale=0.044 -> 1 tile (~6 floors x 8 bays) spans ~22.7 m => ~3.8 m floor-to-floor!
    "city_curtain_glass": {
        "tex_set": "loc_curtain_glass",
        "uv_scale": 0.044,
        "tint": (0.78, 0.90, 1.04),
        "rough": 0.05,
        "metal": 0.18,
        "coat": 0.92,
        "coat_rough": 0.03,
        "emi_tex": True,
        "emi_strength": 3.4,
        "normal_strength": 1.0,
    },
    # Denser high-detail illuminated glass for mid-tower sky-bridges, atriums & needle shafts
    "city_curtain_glass_dense": {
        "tex_set": "loc_curtain_glass",
        "uv_scale": 0.062,
        "tint": (0.82, 0.94, 1.06),
        "rough": 0.05,
        "metal": 0.18,
        "coat": 0.95,
        "coat_rough": 0.03,
        "emi_tex": True,
        "emi_strength": 4.0,
        "normal_strength": 1.0,
    },
    # Architectural low-iron clear glazing (dome panels, lobby arches, balustrades, windscreens)
    "city_clear_glass": {
        "tex_set": None,
        "procedural": "arch_glass",
        "tint": (0.48, 0.74, 0.90),
        "rough": 0.03,
        "metal": 0.0,
        "alpha": 0.30,
        "ior": 1.52,
    },
    # Reflective frozen alpine ice / bay water surface
    "city_frozen_ice": {
        "tex_set": "loc_concrete_deck",
        "uv_scale": 0.035,
        "tint": (0.14, 0.25, 0.38),
        "rough": 0.12,
        "metal": 0.10,
        "coat": 0.85,
        "coat_rough": 0.06,
        "normal_strength": 0.28,
    },
    # Terraced civic concrete plazas, retaining quays & viaduct pedestals
    "city_concrete_plaza": {
        "tex_set": "loc_concrete_deck",
        "uv_scale": 0.16,
        "tint": (0.86, 0.88, 0.91),
        "rough": 0.76,
        "metal": 0.02,
        "normal_strength": 0.85,
    },
    # Heavy anti-slip planetary spaceport hangar landing deck
    "city_hangar_deck": {
        "tex_set": "loc_industrial_steel",
        "uv_scale": 0.15,
        "tint": (0.34, 0.38, 0.43),
        "rough": 0.48,
        "metal": 0.55,
        "normal_strength": 0.95,
    },
    # Polished architectural dark slate-marble concourse inlays
    "city_lobby_marble": {
        "tex_set": "loc_interior_finish",
        "uv_scale": 0.24,
        "tint": (0.32, 0.37, 0.44),
        "rough": 0.14,
        "metal": 0.08,
        "coat": 0.75,
        "coat_rough": 0.06,
        "normal_strength": 0.45,
    },
    # Clean bright interior acoustic wall finish
    "city_interior_finish": {
        "tex_set": "loc_interior_finish",
        "uv_scale": 0.25,
        "tint": (0.94, 0.95, 0.97),
        "rough": 0.38,
        "metal": 0.05,
        "normal_strength": 0.70,
    },
    # 10-band architectural trim sheet (cooling louvers, girders, hazard stripes, light strips)
    "city_trim_arch": {
        "tex_set": "loc_trim_arch",
        "uv_scale": 1.0,
        "tint": (1.0, 1.0, 1.0),
        "rough": 0.38,
        "metal": 0.55,
        "emi_tex": True,
        "emi_strength": 4.2,
        "normal_strength": 0.95,
    },
    # Warm Scandinavian acoustic cedar timber for luxury lobby ceilings & concierge inlays
    "city_nordic_timber": {
        "tex_set": None,
        "procedural": "timber",
        "tint": (0.44, 0.26, 0.14),
        "rough": 0.38,
        "metal": 0.0,
    },
    # Crisp wind-packed polar snow with micro-sparkle bump & subtle subsurface depth
    "city_snow_cap": {
        "tex_set": None,
        "procedural": "snow",
        "tint": (0.91, 0.95, 0.99),
        "rough": 0.50,
        "metal": 0.0,
    },
    # Deep teal architectural accent glass/enamel for reception monolith & signage
    "city_accent_teal": {
        "tex_set": "loc_interior_finish",
        "uv_scale": 0.35,
        "tint": (0.07, 0.36, 0.48),
        "rough": 0.22,
        "metal": 0.45,
        "normal_strength": 0.35,
    },
    # Calibrated architectural emissives (clean Cycles AgX bloom without blowout)
    "city_glow_cyan": {
        "tex_set": None,
        "tint": (0.20, 0.86, 1.00),
        "rough": 0.18,
        "metal": 0.0,
        "emission": (0.20, 0.86, 1.00),
        "emi_strength": 6.0,
    },
    "city_glow_warm": {
        "tex_set": None,
        "tint": (1.00, 0.82, 0.52),
        "rough": 0.18,
        "metal": 0.0,
        "emission": (1.00, 0.80, 0.48),
        "emi_strength": 5.2,
    },
    "city_glow_amber": {
        "tex_set": None,
        "tint": (1.00, 0.52, 0.10),
        "rough": 0.20,
        "metal": 0.0,
        "emission": (1.00, 0.50, 0.08),
        "emi_strength": 7.2,
    },
    "city_glow_red": {
        "tex_set": None,
        "tint": (1.00, 0.14, 0.08),
        "rough": 0.18,
        "metal": 0.0,
        "emission": (1.00, 0.14, 0.07),
        "emi_strength": 9.5,
    },
}


def get_city_material(name: str, load_textures: bool = True) -> bpy.types.Material:
    """Returns a Cycles/GLB-ready Principled BSDF material wired to Tier-0 2K PBR textures."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    if name in loc_geom.MATERIAL_SPECS:
        return loc_geom.ensure_material(name, load_textures=load_textures)

    spec = CITY_MATERIAL_SPECS[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tint = spec["tint"]
    bsdf.inputs["Base Color"].default_value = (tint[0], tint[1], tint[2], 1.0)
    bsdf.inputs["Metallic"].default_value = spec.get("metal", 0.0)
    bsdf.inputs["Roughness"].default_value = spec.get("rough", 0.5)

    if "ior" in spec and "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = spec["ior"]
    if "coat" in spec and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = spec["coat"]
        bsdf.inputs["Coat Roughness"].default_value = spec.get("coat_rough", 0.05)
    if "transmission" in spec and "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = spec["transmission"]
    if "alpha" in spec and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = spec["alpha"]
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"

    tex_set = spec.get("tex_set")
    if load_textures and tex_set is not None:
        tex_dir = loc_geom.TEX_DIR
        col_path = os.path.join(tex_dir, f"{tex_set}_col.png")
        nor_path = os.path.join(tex_dir, f"{tex_set}_nor.png")
        orm_path = os.path.join(tex_dir, f"{tex_set}_orm.png")
        emi_path = os.path.join(tex_dir, f"{tex_set}_emi.png")

        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-960, 0)
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.location = (-760, 0)
        sc = spec.get("uv_scale", 1.0)
        mp.inputs["Scale"].default_value = (sc, sc, 1.0)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

        if os.path.exists(col_path):
            n_col = nt.nodes.new("ShaderNodeTexImage")
            n_col.location = (-480, 260)
            n_col.image = loc_geom._load_image_cached(col_path, "sRGB")
            nt.links.new(mp.outputs["Vector"], n_col.inputs["Vector"])
            col_out = n_col.outputs["Color"]

            # Lift dark quadrants of loc_white_cladding for clean, luminous neo-arctic macro composite
            # while preserving every crisp 2K panel seam, normal bevel, and subtle tonal variation!
            if name in ("city_white_cladding", "city_platinum_cladding"):
                lift_mix = nt.nodes.new("ShaderNodeMix")
                lift_mix.data_type = "RGBA"
                lift_mix.blend_type = "MIX"
                lift_mix.location = (-280, 260)
                lift_mix.inputs["Factor"].default_value = 0.68 if name == "city_white_cladding" else 0.50
                lift_mix.inputs[7].default_value = (0.93, 0.95, 0.98, 1.0) if name == "city_white_cladding" else (0.64, 0.70, 0.78, 1.0)
                nt.links.new(col_out, lift_mix.inputs[6])
                col_out = lift_mix.outputs[2]

            if tint != (1.0, 1.0, 1.0):
                mix_t = nt.nodes.new("ShaderNodeMix")
                mix_t.data_type = "RGBA"
                mix_t.blend_type = "MULTIPLY"
                mix_t.location = (-120, 260)
                mix_t.inputs["Factor"].default_value = 1.0
                mix_t.inputs[7].default_value = (tint[0], tint[1], tint[2], 1.0)
                nt.links.new(col_out, mix_t.inputs[6])
                nt.links.new(mix_t.outputs[2], bsdf.inputs["Base Color"])
            else:
                nt.links.new(col_out, bsdf.inputs["Base Color"])

        if os.path.exists(orm_path):
            n_orm = nt.nodes.new("ShaderNodeTexImage")
            n_orm.location = (-480, -20)
            n_orm.image = loc_geom._load_image_cached(orm_path, "Non-Color")
            nt.links.new(mp.outputs["Vector"], n_orm.inputs["Vector"])
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            sep.location = (-220, -20)
            nt.links.new(n_orm.outputs["Color"], sep.inputs["Color"])
            # For polished marble/ice/glass overrides, keep calibrated low roughness while using ORM metallic
            if name in ("city_lobby_marble", "city_frozen_ice"):
                mul_r = nt.nodes.new("ShaderNodeMath")
                mul_r.operation = "MULTIPLY"
                mul_r.location = (-40, -20)
                mul_r.inputs[1].default_value = 0.25 if name == "city_lobby_marble" else 0.18
                nt.links.new(sep.outputs["Green"], mul_r.inputs[0])
                nt.links.new(mul_r.outputs["Value"], bsdf.inputs["Roughness"])
            else:
                nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
            if name not in ("city_frozen_ice", "city_lobby_marble"):
                nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

        if os.path.exists(nor_path):
            n_nor = nt.nodes.new("ShaderNodeTexImage")
            n_nor.location = (-480, -300)
            n_nor.image = loc_geom._load_image_cached(nor_path, "Non-Color")
            nt.links.new(mp.outputs["Vector"], n_nor.inputs["Vector"])
            # DirectX normal maps -> flip G channel for OpenGL/Blender Cycles
            sep_n = nt.nodes.new("ShaderNodeSeparateColor")
            sep_n.location = (-240, -300)
            nt.links.new(n_nor.outputs["Color"], sep_n.inputs["Color"])
            inv_g = nt.nodes.new("ShaderNodeMath")
            inv_g.operation = "SUBTRACT"
            inv_g.location = (-90, -320)
            inv_g.inputs[0].default_value = 1.0
            nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])
            comb_n = nt.nodes.new("ShaderNodeCombineColor")
            comb_n.location = (40, -300)
            nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
            nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
            nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.location = (180, -300)
            nmap.inputs["Strength"].default_value = spec.get("normal_strength", 0.85)
            nt.links.new(comb_n.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

        if spec.get("emi_tex") and os.path.exists(emi_path):
            n_emi = nt.nodes.new("ShaderNodeTexImage")
            n_emi.location = (-480, -580)
            n_emi.image = loc_geom._load_image_cached(emi_path, "sRGB")
            nt.links.new(mp.outputs["Vector"], n_emi.inputs["Vector"])
            nt.links.new(n_emi.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = spec.get("emi_strength", 3.0)

    elif spec.get("procedural") == "arch_glass":
        # Fast, crystal-clear Cycles architectural glazing (Transparent + Fresnel Glossy, zero refractive fireflies!)
        nt.links.clear()
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        transp.inputs["Color"].default_value = (0.76, 0.89, 0.96, 1.0)
        glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
        glossy.inputs["Color"].default_value = (0.82, 0.93, 1.00, 1.0)
        glossy.inputs["Roughness"].default_value = 0.03
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.24
        mix_sh = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lw.outputs["Fresnel"], mix_sh.inputs["Fac"])
        nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
        nt.links.new(glossy.outputs["BSDF"], mix_sh.inputs[2])
        nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    elif spec.get("procedural") == "snow":
        # Micro-sparkle wind-packed alpine snow
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise_big = nt.nodes.new("ShaderNodeTexNoise")
        noise_big.inputs["Scale"].default_value = 0.22
        noise_big.inputs["Detail"].default_value = 5.0
        noise_big.inputs["Roughness"].default_value = 0.55
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.16
        bump.inputs["Distance"].default_value = 0.15
        nt.links.new(tc.outputs["Object"], noise_big.inputs["Vector"])
        nt.links.new(noise_big.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = 0.12
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.18
            bsdf.inputs["Coat Roughness"].default_value = 0.25

    elif spec.get("procedural") == "timber":
        # Warm Scandinavian architectural cedar wood grain
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1.8, 0.35, 1.8)
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 6.5
        noise.inputs["Detail"].default_value = 7.0
        noise.inputs["Distortion"].default_value = 0.45
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.25
        ramp.color_ramp.elements[0].color = (0.28, 0.15, 0.075, 1.0)
        ramp.color_ramp.elements[1].position = 0.78
        ramp.color_ramp.elements[1].color = (0.54, 0.34, 0.18, 1.0)
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.12
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if "emission" in spec:
        em = spec["emission"]
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (em[0], em[1], em[2], 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = spec.get("emi_strength", 4.0)

    mat.diffuse_color = (tint[0], tint[1], tint[2], spec.get("alpha", 1.0))
    mat.metallic = spec.get("metal", 0.0)
    mat.roughness = spec.get("rough", 0.5)
    return mat


# ---------------------------------------------------------------------------
# Tier-1 Atomic Template Cache (Build Each Atomic Part Once -> Compose Fast!)
# ---------------------------------------------------------------------------

_ATOMIC_CACHE: Dict[str, Tuple[bpy.types.Mesh, Optional[bpy.types.Mesh]]] = {}


def reset_atomic_cache() -> None:
    """Clears cached template meshes (call after bpy.ops.wm.read_factory_settings)."""
    _ATOMIC_CACHE.clear()


def _get_atomic_template(part_name: str, load_textures: bool = True) -> Tuple[bpy.types.Mesh, Optional[bpy.types.Mesh]]:
    cached = _ATOMIC_CACHE.get(part_name)
    if cached is not None:
        vis_m, col_m = cached
        # Validate mesh datablock still exists in current bpy.data
        if vis_m and vis_m.name in bpy.data.meshes:
            return vis_m, col_m

    obj, col_obj, _ = atomic_kit.build_part(part_name, load_textures=load_textures)
    vis_mesh = obj.data
    vis_mesh.name = f"_tmpl_{part_name}"
    vis_mesh.use_fake_user = True
    bpy.data.objects.remove(obj, do_unlink=True)

    col_mesh = None
    if col_obj is not None:
        col_mesh = col_obj.data
        col_mesh.name = f"_tmpl_{part_name}_c"
        col_mesh.use_fake_user = True
        bpy.data.objects.remove(col_obj, do_unlink=True)

    _ATOMIC_CACHE[part_name] = (vis_mesh, col_mesh)
    return vis_mesh, col_mesh


# ---------------------------------------------------------------------------
# High-Detail City Architectural Builder (Macro + Trim-UV + Tier-1 Composition)
# ---------------------------------------------------------------------------

class CityBuilder:
    """Builds a single Tier-2 Hero City asset combining beveled PBR macro architecture
    with directly composed Tier-1 `loc_kit.atomic` sub-assemblies & simplified collision."""

    def __init__(self, name: str, load_textures: bool = True):
        self.name = name
        self.load_textures = load_textures
        self.bm = bmesh.new()
        self.tb_layer = self.bm.faces.layers.int.new("trim_band")
        self.u0_layer = self.bm.faces.layers.float.new("trim_u0")
        self.u1_layer = self.bm.faces.layers.float.new("trim_u1")
        self.uv_du_layer = self.bm.faces.layers.float.new("uv_du")
        self.uv_dv_layer = self.bm.faces.layers.float.new("uv_dv")

        self.col_bm = bmesh.new()
        self.mat_map: Dict[str, int] = {}
        self.mat_list: List[str] = []
        self.atomic_placements: List[Tuple[str, Matrix, bool]] = []

        self.sockets: List[dict] = []
        self.interior_bounds: List[dict] = []
        self.snow_roof_masks: List[dict] = []
        self.atomic_counts: Dict[str, int] = {}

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
        mat: str,
        trim_band: int = -1,
        trim_u: Tuple[float, float] = (0.0, 1.0),
        uv_offset: Tuple[float, float] = (0.0, 0.0),
        smooth: bool = False,
    ) -> None:
        mi = self._mat_idx(mat)
        tb = int(trim_band)
        u0, u1 = float(trim_u[0]), float(trim_u[1])
        du, dv = float(uv_offset[0]), float(uv_offset[1])
        for f in faces:
            if f.is_valid:
                f.material_index = mi
                f[self.tb_layer] = tb
                f[self.u0_layer] = u0
                f[self.u1_layer] = u1
                f[self.uv_du_layer] = du
                f[self.uv_dv_layer] = dv
                f.smooth = smooth

    def add_socket(
        self,
        name: str,
        pos: Tuple[float, float, float],
        rot_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        kind: str = "generic",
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

    def add_snow_roof(
        self,
        name: str,
        center: Tuple[float, float, float],
        size_xy: Tuple[float, float],
        normal_z_min: float = 0.72,
    ) -> None:
        self.snow_roof_masks.append({
            "name": name,
            "center": [round(c, 3) for c in center],
            "size_xy": [round(size_xy[0], 3), round(size_xy[1], 3)],
            "normal_z_min": normal_z_min,
        })

    @staticmethod
    def _xform(
        center: Tuple[float, float, float],
        rot_deg: Optional[Tuple[float, float, float]] = None,
        scale: Optional[Tuple[float, float, float]] = None,
    ) -> Matrix:
        m = Matrix.Translation(Vector(center))
        if rot_deg is not None:
            e = Euler((math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])), "XYZ")
            m = m @ e.to_matrix().to_4x4()
        if scale is not None:
            m = m @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
        return m

    def place_atomic(
        self,
        part_name: str,
        pos: Tuple[float, float, float],
        rot_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: Tuple[float, float, float] = (1.0, 1.0, 1.0),
        collide: bool = True,
    ) -> None:
        """Schedules a Tier-1 `loc_kit.atomic` sub-assembly at exact world transform."""
        m = self._xform(pos, rot_deg, scale)
        self.atomic_placements.append((part_name, m, collide))
        self.atomic_counts[part_name] = self.atomic_counts.get(part_name, 0) + 1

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
        uv_offset: Tuple[float, float] = (0.0, 0.0),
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
                offset=min(bevel, min(sx, sy, sz) * 0.38),
                segments=bevel_segs,
                affect="EDGES",
                clamp_overlap=True,
            )
            faces = list(set(faces) | set(bev["faces"]))
        self._tag_faces(faces, mat, trim_band=trim_band, trim_u=trim_u, uv_offset=uv_offset, smooth=False)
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
        uv_offset: Tuple[float, float] = (0.0, 0.0),
    ) -> None:
        if len(rings) < 2:
            return
        n = len(rings[0])
        v_rings = [[self.bm.verts.new(Vector(p)) for p in ring] for ring in rings]
        created: List[bmesh.types.BMFace] = []
        for i in range(len(v_rings) - 1):
            r0, r1 = v_rings[i], v_rings[i + 1]
            span = n if closed_ring else n - 1
            for j in range(span):
                jn = (j + 1) % n
                try:
                    f = self.bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
                    created.append(f)
                except ValueError:
                    pass
        if cap_start and closed_ring and n >= 3:
            try:
                created.append(self.bm.faces.new(list(reversed(v_rings[0]))))
            except ValueError:
                pass
        if cap_end and closed_ring and n >= 3:
            try:
                created.append(self.bm.faces.new(v_rings[-1]))
            except ValueError:
                pass
        if created:
            bmesh.ops.recalc_face_normals(self.bm, faces=created)
            self._tag_faces(created, mat, trim_band=trim_band, trim_u=trim_u, uv_offset=uv_offset, smooth=smooth)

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
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        axis = v1 - v0
        length = axis.length
        if length < 1e-5:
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
        self._tag_faces(faces, mat, trim_band=trim_band, smooth=False)
        if smooth:
            for f in faces:
                if f.is_valid and len(f.verts) == 4:
                    f.smooth = True

    def poly_extrude_z(
        self,
        pts_2d: Sequence[Tuple[float, float]],
        z0: float,
        z1: float,
        mat: str,
        scale_top: float = 1.0,
        offset_top: Tuple[float, float] = (0.0, 0.0),
        cap0: bool = True,
        cap1: bool = True,
        smooth: bool = False,
        trim_band: int = -1,
        uv_offset: Tuple[float, float] = (0.0, 0.0),
    ) -> None:
        cx = sum(p[0] for p in pts_2d) / len(pts_2d)
        cy = sum(p[1] for p in pts_2d) / len(pts_2d)
        r0 = [(p[0], p[1], z0) for p in pts_2d]
        r1 = [
            (cx + (p[0] - cx) * scale_top + offset_top[0], cy + (p[1] - cy) * scale_top + offset_top[1], z1)
            for p in pts_2d
        ]
        self.prism_loft(
            [r0, r1], mat, cap_start=cap0, cap_end=cap1, closed_ring=True,
            smooth=smooth, trim_band=trim_band, uv_offset=uv_offset,
        )

    @staticmethod
    def chamfer_rect(w: float, d: float, c: float, cx: float = 0.0, cy: float = 0.0) -> List[Tuple[float, float]]:
        hw, hd = w * 0.5, d * 0.5
        c = min(c, hw * 0.45, hd * 0.45)
        return [
            (cx - hw + c, cy - hd),
            (cx + hw - c, cy - hd),
            (cx + hw, cy - hd + c),
            (cx + hw, cy + hd - c),
            (cx + hw - c, cy + hd),
            (cx - hw + c, cy + hd),
            (cx - hw, cy + hd - c),
            (cx - hw, cy - hd + c),
        ]

    @staticmethod
    def regular_poly(
        n: int,
        rx: float,
        ry: float,
        cx: float = 0.0,
        cy: float = 0.0,
        rot_rad: float = 0.0,
    ) -> List[Tuple[float, float]]:
        return [
            (
                cx + rx * math.cos(rot_rad + 2.0 * math.pi * i / n),
                cy + ry * math.sin(rot_rad + 2.0 * math.pi * i / n),
            )
            for i in range(n)
        ]

    def add_curtain_wall(
        self,
        center: Tuple[float, float, float],
        width: float,
        height: float,
        normal_axis: str,
        normal_sign: float,
        cols: int,
        rows: int,
        seed: int = 1,
        glass_mat: str = "city_curtain_glass",
        fin_every: int = 2,
        fin_depth: float = 0.65,
        spandrel_every: int = 2,
    ) -> None:
        """High-detail recessed 2K PBR curtain-wall facade with deep 3D exoskeleton fins,
        floor spandrel ledges, sub-mullions, and randomized UV offsets for unique lit interiors!"""
        rng = random.Random(seed)
        cx, cy, cz = center
        is_x = normal_axis == "x"
        du = rng.uniform(0.0, 22.0)
        dv = rng.uniform(0.0, 22.0)

        # 1. Recessed 2K PBR illuminated curtain-wall glass sheet (with _col/_nor/_orm/_emi)
        if is_x:
            self.box((cx, cy, cz), (0.30, width, height), glass_mat, uv_offset=(du, dv))
        else:
            self.box((cx, cy, cz), (width, 0.30, height), glass_mat, uv_offset=(du, dv))

        # 2. Vertical structural mullions & deep cantilevered exoskeleton fins
        cw = width / max(1, cols)
        rh = height / max(1, rows)
        for i in range(cols + 1):
            u = -width * 0.5 + i * cw
            is_major = (i == 0 or i == cols or (fin_every > 0 and i % fin_every == 0))
            thick = 0.34 if is_major else 0.16
            depth = fin_depth if is_major else 0.34
            m_fin = "city_white_cladding" if (is_major and i % (fin_every * 2) == 0 and i not in (0, cols)) else "city_dark_titanium"
            off = normal_sign * (0.14 + depth * 0.5)
            if is_x:
                self.box((cx + off, cy + u, cz), (depth, thick, height), m_fin, bevel=0.04 if is_major else 0.0)
            else:
                self.box((cx + u, cy + off, cz), (thick, depth, height), m_fin, bevel=0.04 if is_major else 0.0)

        # 3. Horizontal floor spandrel beams & deep sunshade brows
        for r in range(rows + 1):
            v = -height * 0.5 + r * rh
            is_major_sp = (r == 0 or r == rows or (spandrel_every > 0 and r % spandrel_every == 0))
            sh = 0.54 if is_major_sp else 0.28
            sd = 0.56 if is_major_sp else 0.30
            smat = "city_slate_steel" if is_major_sp else "city_dark_titanium"
            off = normal_sign * (0.12 + sd * 0.5)
            if is_x:
                self.box((cx + off, cy, cz + v), (sd, width + 0.16, sh), smat)
            else:
                self.box((cx, cy + off, cz + v), (width + 0.16, sd, sh), smat)

    def add_louver_collar(
        self,
        pts_2d: Sequence[Tuple[float, float]],
        z0: float,
        z1: float,
        glow_mat: Optional[str] = "city_glow_cyan",
        snow_top: bool = True,
    ) -> None:
        """Recessed mechanical penthouse / ventilation louver band with physical louver ribs & trim UV."""
        h = z1 - z0
        # Recessed louver core mapped to trim band 1 (cooling_louvers)
        self.poly_extrude_z(pts_2d, z0, z1, "city_trim_arch", trim_band=1)
        # Top & bottom projecting dark-titanium cornice flanges
        cx = sum(p[0] for p in pts_2d) / len(pts_2d)
        cy = sum(p[1] for p in pts_2d) / len(pts_2d)
        flange_pts = [(cx + (p[0] - cx) * 1.045, cy + (p[1] - cy) * 1.045) for p in pts_2d]
        self.poly_extrude_z(flange_pts, z0, z0 + min(0.55, h * 0.18), "city_dark_titanium")
        self.poly_extrude_z(flange_pts, z1 - min(0.65, h * 0.20), z1, "city_white_cladding")
        if glow_mat:
            glow_pts = [(cx + (p[0] - cx) * 1.052, cy + (p[1] - cy) * 1.052) for p in pts_2d]
            self.poly_extrude_z(glow_pts, z1 - min(0.95, h * 0.30), z1 - min(0.55, h * 0.18), glow_mat)
        if snow_top:
            snow_pts = [(cx + (p[0] - cx) * 1.03, cy + (p[1] - cy) * 1.03) for p in pts_2d]
            self.poly_extrude_z(snow_pts, z1, z1 + 0.32, "city_snow_cap")

    def _apply_uvs(self, bm: bmesh.types.BMesh) -> None:
        """Applies world-scale 1m=1UV box projection (with per-face UV offsets) and exact trim-band UVs."""
        bands = loc_geom.load_trim_bands()
        uv_layer = bm.loops.layers.uv.verify()

        for f in bm.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            tb = f[self.tb_layer]

            if 0 <= tb < len(bands):
                v0, v1 = bands[tb]["v_blender_safe"]
                tu0 = f[self.u0_layer]
                tu1 = f[self.u1_layer]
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
                du_span = max(max_u - min_u, 1e-4)
                dv_span = max(max_v - min_v, 1e-4)
                for l, cu, cv in zip(f.loops, us, vs):
                    nu = (cu - min_u) / du_span
                    nv = (cv - min_v) / dv_span
                    if tu0 == 0.0 and tu1 == 1.0:
                        u_val = cu * 0.25
                    else:
                        u_val = tu0 + nu * (tu1 - tu0)
                    v_val = v0 + nv * (v1 - v0)
                    l[uv_layer].uv = (u_val, v_val)
            else:
                du = f[self.uv_du_layer]
                dv = f[self.uv_dv_layer]
                for l in f.loops:
                    co = l.vert.co
                    if az >= ax and az >= ay:
                        u, v = co.x + du, co.y + dv
                    elif ax >= ay:
                        u, v = (co.y if n.x >= 0 else -co.y) + du, co.z + dv
                    else:
                        u, v = (co.x if n.y >= 0 else -co.x) + du, co.z + dv
                    l[uv_layer].uv = (u, v)

    def build(self) -> Tuple[bpy.types.Object, bpy.types.Object, dict]:
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        self._apply_uvs(self.bm)

        macro_mesh = bpy.data.meshes.new(f"{self.name}_macro")
        self.bm.to_mesh(macro_mesh)
        self.bm.free()
        for mname in self.mat_list:
            macro_mesh.materials.append(get_city_material(mname, load_textures=self.load_textures))
        macro_mesh.update()

        macro_obj = bpy.data.objects.new(f"{self.name}_macro", macro_mesh)
        bpy.context.scene.collection.objects.link(macro_obj)

        # Clean smooth-by-angle shading + Face-Area Weighted Normals so large flat bevelled
        # roofs/beams stay 100% razor-flat and bright white while curved bevels gleam cleanly!
        macro_obj.data.shade_smooth()
        if hasattr(macro_obj.data, "set_sharp_from_angle"):
            macro_obj.data.set_sharp_from_angle(angle=math.radians(32.0))
        wn = macro_obj.modifiers.new("WEIGHTED_NORMAL", "WEIGHTED_NORMAL")
        wn.keep_sharp = True
        wn.weight = 85
        wn.mode = "FACE_AREA"
        bpy.ops.object.select_all(action="DESELECT")
        macro_obj.select_set(True)
        bpy.context.view_layer.objects.active = macro_obj
        bpy.ops.object.modifier_apply(modifier=wn.name)

        # Instantiate and join all composed Tier-1 `loc_kit.atomic` sub-assemblies!
        join_objs = [macro_obj]
        for idx, (part_name, mat4, add_col) in enumerate(self.atomic_placements):
            vis_tmpl, col_tmpl = _get_atomic_template(part_name, load_textures=self.load_textures)
            inst_mesh = vis_tmpl.copy()
            inst_obj = bpy.data.objects.new(f"{self.name}_a{idx}_{part_name}", inst_mesh)
            inst_obj.matrix_world = mat4
            bpy.context.scene.collection.objects.link(inst_obj)
            join_objs.append(inst_obj)

            if add_col and col_tmpl is not None:
                # Copy transformed collision verts/faces into self.col_bm
                tmp_bm = bmesh.new()
                tmp_bm.from_mesh(col_tmpl)
                bmesh.ops.transform(tmp_bm, matrix=mat4, verts=tmp_bm.verts)
                vert_map = {}
                for v in tmp_bm.verts:
                    vert_map[v.index] = self.col_bm.verts.new(v.co)
                for f in tmp_bm.faces:
                    try:
                        self.col_bm.faces.new([vert_map[v.index] for v in f.verts])
                    except ValueError:
                        pass
                tmp_bm.free()

        if len(join_objs) > 1:
            bpy.ops.object.select_all(action="DESELECT")
            for o in join_objs:
                o.select_set(True)
            bpy.context.view_layer.objects.active = macro_obj
            bpy.ops.object.join()

        obj = macro_obj
        obj.name = self.name
        obj.data.name = self.name
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.material_slot_remove_unused()
        obj.data.calc_loop_triangles()

        # Collision mesh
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
        col_mesh.calc_loop_triangles()
        col_obj = bpy.data.objects.new(f"{self.name}_c", col_mesh)
        bpy.context.scene.collection.objects.link(col_obj)

        # Compute bounds & triangle counts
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
        col_tris = len(col_mesh.loop_triangles)

        meta = {
            "name": self.name,
            "category": "hero_city",
            "dimensions_m": dims,
            "bounds": {"min": bmin, "max": bmax},
            "triangles": tris,
            "collision_triangles": col_tris,
            "materials": [m.name for m in obj.data.materials if m is not None],
            "tier1_atomic_parts": dict(self.atomic_counts),
            "sockets": self.sockets,
            "interior_bounds": self.interior_bounds,
            "snow_roof_masks": self.snow_roof_masks,
        }
        return obj, col_obj, meta


# ---------------------------------------------------------------------------
# 1. city_hero_spire (~70 x 55 x 248 m, ~55k-75k tris)
#    Original Iconic "Highspire / Meridian Sovereign Spire" + Tier-1 Grand Lobby
# ---------------------------------------------------------------------------

def build_city_hero_spire(load_textures: bool = True) -> Tuple[bpy.types.Object, bpy.types.Object, dict]:
    b = CityBuilder("city_hero_spire", load_textures=load_textures)

    # --- A. Terraced Civic Podium Apron & Tier-1 Composed Perimeter Plinth (z = -2..0 m) ---
    b.box((0.0, 0.0, -1.35), (76.0, 62.0, 2.30), "city_concrete_plaza", bevel=0.30, collide=True)
    # Recessed dark-marble central concourse underlay slab
    b.box((0.0, 0.0, -0.26), (66.0, 50.0, 0.44), "city_lobby_marble", collide=True)
    # Grand terraced approach stairs on +/-Y
    for sy in (-1, 1):
        b.box((0.0, sy * 29.2, -0.60), (40.0, 5.6, 0.90), "city_concrete_plaza", bevel=0.08, collide=True)
        b.box((0.0, sy * 26.6, -0.22), (34.0, 3.2, 0.42), "city_concrete_plaza", bevel=0.06, collide=True)
        b.box((0.0, sy * 28.0, -0.14), (34.0, 0.25, 0.14), "city_glow_cyan")
        # Tier-1 Civic Plaza Curb & Bollards flanking both entrances!
        for sx in (-1, 1):
            for kx in (20.0, 26.0):
                b.place_atomic(
                    "found_plaza_curb_edge",
                    (sx * kx, sy * 26.8, -0.05),
                    rot_deg=(0.0, 0.0, 0.0 if sy > 0 else 180.0),
                    scale=(1.5, 1.0, 1.0),
                    collide=True,
                )
            b.box((sx * 29.5, sy * 28.0, 0.18), (11.0, 6.2, 0.52), "city_snow_cap", bevel=0.22)

    # --- B. Sweeping Sculpted Triple-Flange Exoskeleton Mega-Piers (z = 0..208 m) ---
    z_levels = [0.0, 12.0, 26.0, 44.0, 64.0, 88.0, 114.0, 140.0, 166.0, 190.0, 208.0]

    def leg_profile(z: float) -> Tuple[float, float, float]:
        t = max(0.0, min(1.0, z / 208.0))
        outer_x = 34.5 - 12.8 * (t ** 1.32)
        inner_x = 16.5 - 8.2 * (t ** 1.15)
        half_y = 24.5 - 6.8 * (t ** 1.22)
        return outer_x, inner_x, half_y

    for side in (-1, 1):
        rings_outer = []
        rings_dark_flute = []
        rings_inner_rib = []
        for z in z_levels:
            ox, ix, hy = leg_profile(z)
            # Sculpted aerodynamic wing-buttress cross-section with chamfered shoulders
            pts = [
                (side * ix, -hy * 0.70, z),
                (side * (ix + 2.8), -hy, z),
                (side * (ox - 3.6), -hy * 0.94, z),
                (side * ox, -hy * 0.44, z),
                (side * ox, hy * 0.44, z),
                (side * (ox - 3.6), hy * 0.94, z),
                (side * (ix + 2.8), hy, z),
                (side * ix, hy * 0.70, z),
            ]
            if side < 0:
                pts = list(reversed(pts))
            rings_outer.append(pts)

            # Deeply recessed dark-titanium outer aerodynamic spine channel
            f_pts = [
                (side * (ox - 0.5), -hy * 0.36, z),
                (side * (ox + 1.55), -hy * 0.22, z),
                (side * (ox + 1.55), hy * 0.22, z),
                (side * (ox - 0.5), hy * 0.36, z),
            ]
            if side < 0:
                f_pts = list(reversed(f_pts))
            rings_dark_flute.append(f_pts)

            # Inner beveled structural frame rib outlining the central atrium canyon
            ir_pts = [
                (side * (ix - 0.85), -hy * 0.72, z),
                (side * (ix + 0.55), -hy * 0.78, z),
                (side * (ix + 0.55), -hy * 0.56, z),
                (side * (ix - 0.85), -hy * 0.52, z),
            ]
            if side < 0:
                ir_pts = list(reversed(ir_pts))
            rings_inner_rib.append(ir_pts)

        b.prism_loft(rings_outer, "city_white_cladding", cap_start=True, cap_end=True)
        b.prism_loft(rings_dark_flute, "city_dark_titanium", cap_start=True, cap_end=True)
        b.prism_loft(rings_inner_rib, "city_platinum_cladding", cap_start=True, cap_end=True)
        # Mirror inner rib to +Y edge
        rings_inner_rib_pos = [
            [(p[0], -p[1], p[2]) for p in (list(reversed(r)))] for r in rings_inner_rib
        ]
        b.prism_loft(rings_inner_rib_pos, "city_platinum_cladding", cap_start=True, cap_end=True)

        # Collision boxes for each curved leg (keeps center lobby completely walkable!)
        for i in range(len(z_levels) - 1):
            z0, z1 = z_levels[i], z_levels[i + 1]
            zm = 0.5 * (z0 + z1)
            ox, ix, hy = leg_profile(zm)
            b.add_col_box((side * 0.5 * (ox + ix), 0.0, zm), (ox - ix, hy * 1.85, z1 - z0))

        # Deeply recessed 2K PBR illuminated curtain-wall glazing bays on +/-Y of each mega-pier
        for sy in (-1, 1):
            for i in range(1, len(z_levels) - 1):
                z0, z1 = z_levels[i], z_levels[i + 1]
                zm = 0.5 * (z0 + z1)
                ox, ix, hy = leg_profile(zm)
                cx = side * (ix + (ox - ix) * 0.52)
                w = (ox - ix) * 0.58
                b.add_curtain_wall(
                    (cx, sy * (hy - 0.22), zm),
                    w,
                    (z1 - z0) * 0.90,
                    "y",
                    float(sy),
                    cols=4,
                    rows=max(2, int((z1 - z0) / 4.2)),
                    seed=100 + side * 17 + sy * 7 + i * 13,
                    fin_every=2,
                    fin_depth=0.72,
                )

        # Outer flank sculpted horizontal setback buttress collars + louver vents + snow shelves
        for fz in (44.0, 88.0, 140.0, 178.0):
            ox_f, ix_f, hy_f = leg_profile(fz)
            b.box((side * (ox_f + 1.25), 0.0, fz), (3.2, hy_f * 1.56, 3.2), "city_dark_titanium", bevel=0.25)
            b.box((side * (ox_f + 2.75), 0.0, fz), (0.35, hy_f * 1.38, 1.8), "city_trim_arch", trim_band=1)
            b.box((side * (ox_f + 2.95), 0.0, fz + 1.15), (0.30, hy_f * 1.44, 0.42), "city_glow_cyan")
            b.box((side * (ox_f + 1.20), 0.0, fz + 1.82), (2.8, hy_f * 1.48, 0.42), "city_snow_cap", bevel=0.14)
            # Cantilevered diagonal aero-brace underneath each flank collar
            b.cylinder(
                (side * (ox_f + 0.2), -hy_f * 0.55, fz - 6.0),
                (side * (ox_f + 2.2), -hy_f * 0.55, fz - 1.2),
                0.52, 0.44, 6, "city_slate_steel", smooth=False,
            )
            b.cylinder(
                (side * (ox_f + 0.2), hy_f * 0.55, fz - 6.0),
                (side * (ox_f + 2.2), hy_f * 0.55, fz - 1.2),
                0.52, 0.44, 6, "city_slate_steel", smooth=False,
            )

        # Continuous luminous cyan inner-canyon architectural accent spine
        for sy in (-1, 1):
            for i in range(1, len(z_levels) - 1):
                z0, z1 = z_levels[i], z_levels[i + 1]
                _, ix0, hy0 = leg_profile(z0)
                _, ix1, hy1 = leg_profile(z1)
                b.cylinder(
                    (side * (ix0 - 0.55), sy * (hy0 * 0.66), z0),
                    (side * (ix1 - 0.55), sy * (hy1 * 0.66), z1),
                    0.28, 0.28, 6, "city_glow_cyan", smooth=False,
                )

    # --- C. Recessed Multi-Tier Illuminated Curtain-Wall Atrium Core (z = 24..196 m) ---
    core_bands = [
        (24.0, 58.0, 62.0),
        (62.0, 108.0, 112.0),
        (112.0, 162.0, 166.0),
        (166.0, 194.0, 198.0),
    ]
    for idx, (z0, z1, z_mech_top) in enumerate(core_bands):
        zm = 0.5 * (z0 + z1)
        _, ix, hy = leg_profile(zm)
        cw = ix * 2.08
        cd = hy * 0.78
        b.box((0.0, 0.0, zm), (cw, cd, z1 - z0), "city_dark_titanium", collide=True)
        for sy in (-1, 1):
            b.add_curtain_wall(
                (0.0, sy * (cd * 0.5 + 0.14), zm),
                cw * 0.94,
                (z1 - z0) * 0.94,
                "y",
                float(sy),
                cols=7,
                rows=max(4, int((z1 - z0) / 4.0)),
                seed=310 + sy * 19 + idx * 31,
                glass_mat="city_curtain_glass",
                fin_every=2,
                fin_depth=0.82,
            )
        # Mechanical louver band between every core section
        if idx < 3:
            b.box((0.0, 0.0, 0.5 * (z1 + z_mech_top)), (cw * 1.02, cd * 1.04, z_mech_top - z1), "city_trim_arch", trim_band=1)

    # --- D. Sculpted Mid-Tower Sky-Bridge & Cantilevered Observation Decks (z = 62, 112, 166 m) ---
    for idx, bz in enumerate((62.0, 112.0, 166.0)):
        _, ix, hy = leg_profile(bz)
        span = ix * 2.18
        depth = hy * (1.28 if idx == 1 else 1.14)
        # Beveled lower structural truss belly
        b.box((0.0, 0.0, bz), (span, depth, 4.4), "city_white_cladding", bevel=0.40, collide=True)
        b.box((0.0, 0.0, bz - 2.35), (span * 0.92, depth * 0.84, 0.75), "city_dark_titanium", bevel=0.15)
        # Panoramic glazed sky-bridge observation gallery
        b.box((0.0, 0.0, bz + 4.1), (span * 0.96, depth * 0.92, 3.8), "city_curtain_glass_dense", uv_offset=(idx * 3.7, 1.2))
        for mx in range(-3, 4):
            u = mx * (span * 0.14)
            for sy in (-1, 1):
                b.box((u, sy * (depth * 0.47), bz + 4.1), (0.34, 0.45, 3.9), "city_dark_titanium")
        # Upper cantilevered bridge brow + warm & cyan architectural light ribbons
        b.box((0.0, 0.0, bz + 6.4), (span * 1.02, depth * 0.98, 1.15), "city_white_cladding", bevel=0.22)
        b.box((0.0, 0.0, bz + 7.15), (span * 0.96, depth * 0.90, 0.35), "city_snow_cap", bevel=0.10)
        for sy in (-1, 1):
            b.box((0.0, sy * (depth * 0.5 + 0.15), bz - 1.35), (span * 0.94, 0.25, 0.48), "city_glow_cyan")
            b.box((0.0, sy * (depth * 0.49 + 0.12), bz + 2.15), (span * 0.88, 0.22, 0.36), "city_glow_warm")

        # Hero mid-tower cantilevered panoramic observation deck prow on -Y at z=112 m!
        if idx == 1:
            prow_y = -depth * 0.5 - 4.5
            b.poly_extrude_z(b.chamfer_rect(18.5, 9.2, 2.8, 0.0, prow_y), bz - 1.4, bz + 1.8, "city_white_cladding", scale_top=1.08)
            b.poly_extrude_z(b.chamfer_rect(17.2, 8.2, 2.4, 0.0, prow_y), bz + 1.8, bz + 5.8, "city_clear_glass")
            b.poly_extrude_z(b.chamfer_rect(19.2, 9.6, 2.8, 0.0, prow_y), bz + 5.8, bz + 6.9, "city_white_cladding", scale_top=0.92)
            b.poly_extrude_z(b.chamfer_rect(17.8, 8.6, 2.4, 0.0, prow_y), bz + 6.9, bz + 7.25, "city_snow_cap")
            b.box((0.0, prow_y - 4.6, bz + 1.75), (12.0, 0.28, 0.40), "city_glow_cyan")
            # Underside diagonal support struts back to core
            for sx in (-6.5, 0.0, 6.5):
                b.cylinder((sx, -depth * 0.35, bz - 8.5), (sx, prow_y - 2.2, bz - 0.8), 0.55, 0.45, 8, "city_dark_titanium")

    # --- E. Original Iconic "Sovereign Halo-Blade" Aerospace Crown & Twin Spires (z = 194..254 m) ---
    ox_c, ix_c, hy_c = leg_profile(206.0)
    # Recessed mechanical penthouse louver belt
    b.add_louver_collar(b.chamfer_rect(ox_c * 1.98, hy_c * 1.86, 3.6), 194.5, 200.5, glow_mat="city_glow_cyan", snow_top=False)
    # Stepped white-composite crown collar
    crown_r0 = b.chamfer_rect(ox_c * 2.04, hy_c * 1.90, 3.8)
    crown_r1 = b.chamfer_rect(ox_c * 1.88, hy_c * 1.66, 3.4)
    b.prism_loft(
        [[(p[0], p[1], 200.5) for p in crown_r0], [(p[0], p[1], 210.0) for p in crown_r1]],
        "city_white_cladding", cap_start=True, cap_end=True,
    )
    b.add_col_box((0.0, 0.0, 208.0), (ox_c * 1.95, hy_c * 1.80, 24.0))

    # 360-degree recessed Sky-Observatory glass gallery with vertical titanium mullions (z = 210..219 m)
    b.poly_extrude_z(b.chamfer_rect(ox_c * 1.68, hy_c * 1.46, 2.8), 209.8, 219.2, "city_curtain_glass_dense")
    for ang_deg in range(0, 360, 20):
        rad = math.radians(ang_deg)
        mx = math.cos(rad) * ox_c * 0.84
        my = math.sin(rad) * hy_c * 0.72
        b.box((mx, my, 214.5), (0.48, 0.48, 9.4), "city_dark_titanium")
    # Sculpted overhanging observatory roof canopy + warm inner soffit + snow cap
    b.poly_extrude_z(b.chamfer_rect(ox_c * 1.96, hy_c * 1.72, 3.4), 219.0, 223.8, "city_white_cladding", scale_top=0.86)
    b.poly_extrude_z(b.chamfer_rect(ox_c * 1.98, hy_c * 1.74, 3.4), 219.2, 219.9, "city_glow_cyan")
    b.box((0.0, 0.0, 224.1), (ox_c * 1.56, hy_c * 1.32, 0.75), "city_snow_cap", bevel=0.22)
    b.add_snow_roof("hero_spire_crown", (0.0, 0.0, 224.5), (ox_c * 1.56, hy_c * 1.32))

    # Rooftop Mechanical Penthouse composed with Tier-1 `atomic.py` roof equipment!
    b.box((0.0, 0.0, 226.4), (20.0, 12.0, 4.6), "city_dark_titanium", bevel=0.32)
    b.box((0.0, 0.0, 228.9), (18.8, 10.8, 0.45), "city_snow_cap", bevel=0.14)
    b.place_atomic("roof_exhaust_turbine", (-5.0, 0.0, 228.8), rot_deg=(0.0, 0.0, 0.0), scale=(1.4, 1.4, 1.4), collide=False)
    b.place_atomic("roof_radar_mast", (5.5, -1.8, 228.8), rot_deg=(0.0, 0.0, -30.0), scale=(1.3, 1.3, 1.3), collide=False)

    # Signature Swept Inward-Curving Aerospace Crown Blades flaring on +/-X (original silhouette!)
    for side in (-1, 1):
        w_rings = [
            [
                (side * (ox_c * 0.84), -10.8, 197.0),
                (side * (ox_c * 1.12), -7.6, 197.0),
                (side * (ox_c * 1.12), 7.6, 197.0),
                (side * (ox_c * 0.84), 10.8, 197.0),
            ],
            [
                (side * (ox_c * 1.02), -8.4, 218.0),
                (side * (ox_c * 1.30), -4.6, 218.0),
                (side * (ox_c * 1.30), 4.6, 218.0),
                (side * (ox_c * 1.02), 8.4, 218.0),
            ],
            [
                (side * (ox_c * 0.80), -5.0, 236.0),
                (side * (ox_c * 1.02), -2.4, 236.0),
                (side * (ox_c * 1.02), 2.4, 236.0),
                (side * (ox_c * 0.80), 5.0, 236.0),
            ],
            [
                (side * (ox_c * 0.56), -2.6, 245.5),
                (side * (ox_c * 0.72), -1.2, 245.5),
                (side * (ox_c * 0.72), 1.2, 245.5),
                (side * (ox_c * 0.56), 2.6, 245.5),
            ],
        ]
        if side < 0:
            w_rings = [list(reversed(r)) for r in w_rings]
        b.prism_loft(w_rings, "city_white_cladding", cap_start=True, cap_end=True)
        # Illuminated leading-edge cyan ribbon sweeping up each wing blade
        b.cylinder((side * (ox_c * 1.14), 0.0, 198.0), (side * (ox_c * 1.32), 0.0, 218.0), 0.36, 0.32, 6, "city_glow_cyan")
        b.cylinder((side * (ox_c * 1.32), 0.0, 218.0), (side * (ox_c * 1.04), 0.0, 236.0), 0.32, 0.24, 6, "city_glow_cyan")
        b.cylinder((side * (ox_c * 1.04), 0.0, 236.0), (side * (ox_c * 0.74), 0.0, 245.5), 0.24, 0.16, 6, "city_glow_cyan")

    # Sculpted Luminous Sovereign Crest Medallion on +/-Y crown faces (clean architectural ring + ribs)
    for sy in (-1, 1):
        fy = sy * (hy_c * 0.90)
        b.box((0.0, fy, 205.2), (16.0, 1.5, 8.6), "city_dark_titanium", bevel=0.28)
        for rx_off in (-5.5, 0.0, 5.5):
            b.box((rx_off, fy + sy * 0.72, 205.2), (0.65, 0.45, 7.2), "city_platinum_cladding")
        b.box((0.0, fy + sy * 0.85, 207.2), (13.2, 0.26, 0.55), "city_glow_cyan")
        b.box((0.0, fy + sy * 0.85, 203.2), (9.6, 0.26, 0.45), "city_glow_warm")

    # Twin Asymmetric Lattice-Braced Communications Spires rising to z = 258 m
    b.box((-11.0, -2.0, 227.5), (5.0, 5.6, 7.0), "city_white_cladding", bevel=0.28)
    b.cylinder((-11.0, -2.0, 231.0), (-11.0, -2.0, 246.0), 1.45, 0.58, 12, "city_brushed_alloy")
    b.cylinder((-11.0, -2.0, 246.0), (-11.0, -2.0, 258.5), 0.58, 0.14, 10, "city_brushed_alloy")
    for rz in (236.0, 243.0, 250.0):
        rr = 2.3 - (rz - 236.0) * 0.07
        b.cylinder((-11.0, -2.0, rz - 0.28), (-11.0, -2.0, rz + 0.28), rr, rr, 14, "city_dark_titanium")
    b.cylinder((-11.0, -2.0, 257.6), (-11.0, -2.0, 259.0), 0.38, 0.22, 10, "city_glow_red")

    b.box((11.5, 2.2, 226.8), (4.4, 5.0, 5.6), "city_dark_titanium", bevel=0.24)
    b.cylinder((11.5, 2.2, 229.6), (11.5, 2.2, 247.0), 0.96, 0.16, 10, "city_brushed_alloy")
    b.cylinder((11.5, 2.2, 246.2), (11.5, 2.2, 247.5), 0.34, 0.20, 8, "city_glow_red")

    # --- F. WALKABLE GRAND CONCOURSE LOBBY (z = 0..24 m) — COMPOSED WITH TIER-1 ATOMIC MODULES! ---
    # 1. Full Tier-1 Concourse Floor Tile Grid (`int_concourse_floor`, 5m x 5m architectural tiles, walkable at z=0.0!)
    for gx in (-7.5, -2.5, 2.5, 7.5):
        for gy in (-17.5, -12.5, -7.5, 7.5, 12.5, 17.5):
            b.place_atomic("int_concourse_floor", (gx, gy, 0.0), scale=(1.25, 1.25, 1.0), collide=False)
    for gx in (-7.5, 7.5):
        for gy in (-2.5, 2.5):
            b.place_atomic("int_concourse_floor", (gx, gy, 0.0), scale=(1.25, 1.25, 1.0), collide=False)

    # 2. Exterior Tier-1 Podium Cladding, Window Bays & Canopies flanking the Grand Arch on +/-Y!
    for sy in (-1, 1):
        rot_ext = 0.0 if sy > 0 else 180.0
        y_pod = sy * 23.8
        for sx in (-1, 1):
            b.place_atomic("wall_window_bay", (sx * 21.0, y_pod, 0.0), rot_deg=(0.0, 0.0, rot_ext), scale=(1.4, 1.0, 1.4), collide=False)
            b.place_atomic("wall_civic_cladding", (sx * 26.6, y_pod, 0.0), rot_deg=(0.0, 0.0, rot_ext), scale=(1.4, 1.0, 1.4), collide=False)
            b.place_atomic("wall_window_bay", (sx * 23.8, y_pod, 5.04), rot_deg=(0.0, 0.0, rot_ext), scale=(1.8, 1.0, 1.4), collide=False)
            b.place_atomic("flair_angled_canopy", (sx * 21.0, y_pod + sy * 0.25, 5.04), rot_deg=(0.0, 0.0, rot_ext), scale=(1.4, 1.1, 1.1), collide=False)

    # 3. Monumental Vaulted Ribbed Glazed Entrance Archways on +/-Y (wide 12m x 7.5m open portal)
    for sy in (-1, 1):
        y_fac = sy * 22.8
        b.box((0.0, y_fac, 23.0), (34.0, 1.5, 2.2), "city_dark_titanium", bevel=0.25, collide=True)
        for sx in (-1, 1):
            b.box((sx * 11.2, y_fac, 11.5), (10.5, 0.28, 22.0), "city_clear_glass")
            b.box((sx * 6.0, y_fac, 11.5), (0.95, 1.85, 22.4), "city_dark_titanium", bevel=0.10, collide=True)
            b.box((sx * 11.2, y_fac, 11.5), (0.48, 1.05, 22.0), "city_slate_steel")
            b.box((sx * 16.0, y_fac, 11.5), (1.30, 1.95, 22.4), "city_dark_titanium", bevel=0.12, collide=True)
            for hz in (4.5, 9.0, 13.5, 18.0):
                b.box((sx * 11.2, y_fac, hz), (10.4, 0.88, 0.42), "city_slate_steel")
        # Upper glazed curtain above wide open portal + glowing architectural transom
        b.box((0.0, y_fac, 7.6), (12.4, 1.65, 0.80), "city_dark_titanium", bevel=0.10, collide=True)
        b.box((0.0, y_fac, 7.18), (11.6, 1.72, 0.22), "city_glow_cyan")
        b.box((0.0, y_fac, 15.2), (11.8, 0.24, 14.6), "city_clear_glass")
        for mx in (-3.0, 0.0, 3.0):
            b.box((mx, y_fac, 15.2), (0.40, 0.85, 14.6), "city_dark_titanium")
        for hz in (11.2, 15.0, 18.8):
            b.box((0.0, y_fac, hz), (11.8, 0.82, 0.36), "city_slate_steel")
        # Sculpted exterior cantilevered entrance canopy awning
        b.box((0.0, sy * 25.8, 7.85), (16.4, 5.6, 0.65), "city_white_cladding", bevel=0.18)
        b.box((0.0, sy * 25.8, 8.28), (15.6, 4.8, 0.24), "city_snow_cap", bevel=0.08)
        b.box((0.0, sy * 25.8, 7.45), (14.6, 4.2, 0.16), "city_glow_warm")

    # 4. Vaulted Ribbed Atrium Ceiling with Nordic Cedar Acoustic Baffles & Sculpted Steel Arches
    b.box((0.0, 0.0, 23.9), (34.0, 46.0, 1.2), "city_dark_titanium", collide=True)
    for cx in (-11.2, -7.5, -3.8, 0.0, 3.8, 7.5, 11.2):
        b.box((cx, 0.0, 23.05), (1.05, 43.2, 0.52), "city_nordic_timber", bevel=0.06)
    for ry in (-16.0, -8.0, 0.0, 8.0, 16.0):
        segs = 14
        for s in range(segs):
            a0 = math.pi * s / segs
            a1 = math.pi * (s + 1) / segs
            p0 = (-15.8 * math.cos(a0), ry, 14.2 + 8.9 * math.sin(a0))
            p1 = (-15.8 * math.cos(a1), ry, 14.2 + 8.9 * math.sin(a1))
            b.cylinder(p0, p1, 0.56, 0.56, 8, "city_dark_titanium", smooth=False)
            p0g = (-15.1 * math.cos(a0), ry, 13.9 + 8.35 * math.sin(a0))
            p1g = (-15.1 * math.cos(a1), ry, 13.9 + 8.35 * math.sin(a1))
            b.cylinder(p0g, p1g, 0.14, 0.14, 6, "city_glow_warm", smooth=False)

    # Suspended Architectural Concentric Halo Chandelier Rings
    for r_ring, z_ring, mat_r in ((9.8, 21.8, "city_glow_warm"), (5.6, 21.3, "city_glow_cyan")):
        segs = 24
        for s in range(segs):
            a0 = 2.0 * math.pi * s / segs
            a1 = 2.0 * math.pi * (s + 1) / segs
            b.cylinder(
                (r_ring * math.cos(a0), r_ring * math.sin(a0), z_ring),
                (r_ring * math.cos(a1), r_ring * math.sin(a1), z_ring),
                0.22, 0.22, 6, mat_r,
            )

    # 5. Tier-1 Composed Mezzanine Balconies, Elevator Banks, Ceiling Trusses & Modular Stairs!
    for sx in (-1, 1):
        rot_in = -90.0 if sx < 0 else 90.0  # Face inward toward center atrium!
        # Ground-floor Tier-1 Elevator Banks (2 recessed brushed-steel lifts per side!)
        for ey in (-9.5, 9.5):
            b.place_atomic("int_elevator_frame", (sx * 15.8, ey, 0.0), rot_deg=(0.0, 0.0, rot_in), scale=(1.15, 1.0, 1.15), collide=True)
        # Tier-1 Civic Cladding bays lining inner atrium walls between lifts
        for wy in (-15.5, 15.5):
            b.place_atomic("wall_civic_cladding", (sx * 15.8, wy, 0.0), rot_deg=(0.0, 0.0, rot_in), scale=(1.2, 1.0, 1.15), collide=False)

        # Tier-1 Overhead Ceiling Truss & LED Bays mounted flush under the mezzanine soffit (z = 7.2 m)!
        for cy in (-11.0, 0.0, 11.0):
            b.place_atomic("int_ceiling_truss", (sx * 13.4, cy, 7.2 - 3.6), scale=(1.15, 1.4, 1.0), collide=False)

        # Upper Mezzanine Gallery Deck (z = 7.2 m) with beveled fascia, timber soffit & glass balustrade
        b.box((sx * 13.4, 0.0, 7.45), (5.4, 40.0, 0.55), "city_dark_titanium", bevel=0.08, collide=True)
        b.box((sx * 13.4, 0.0, 7.16), (5.0, 39.2, 0.12), "city_nordic_timber")
        b.box((sx * 10.8, 0.0, 8.30), (0.12, 39.6, 1.12), "city_clear_glass")
        b.box((sx * 10.8, 0.0, 8.88), (0.22, 39.8, 0.12), "city_brushed_alloy", bevel=0.03)
        b.box((sx * 10.82, 0.0, 7.25), (0.18, 39.2, 0.14), "city_glow_warm")

        # Mezzanine Tier-1 Elevator Frames & Glass Office Partitions
        b.place_atomic("int_elevator_frame", (sx * 15.8, -9.5, 7.72), rot_deg=(0.0, 0.0, rot_in), scale=(1.15, 1.0, 1.15), collide=False)
        b.place_atomic("int_glass_partition", (sx * 13.6, 12.0, 7.72), rot_deg=(0.0, 0.0, rot_in), scale=(1.2, 1.0, 1.1), collide=False)

        # Sculpted Brushed-Alloy Structural Mezzanine Columns with Dark Titanium Plinths
        for cy in (-15.0, -7.5, 7.5, 15.0):
            b.cylinder((sx * 11.2, cy, 0.0), (sx * 11.2, cy, 7.2), 0.40, 0.36, 14, "city_brushed_alloy")
            b.cylinder((sx * 11.2, cy, 0.0), (sx * 11.2, cy, 0.80), 0.52, 0.46, 14, "city_dark_titanium")
            b.cylinder((sx * 11.2, cy, 0.80), (sx * 11.2, cy, 0.92), 0.48, 0.48, 14, "city_glow_cyan")
            b.add_col_box((sx * 11.2, cy, 3.6), (0.85, 0.85, 7.2))

        # Twin Panoramic Glass-Shaft Express Elevator Tubes at y = 0 (z = 0..23.4 m)
        for ey in (-2.6, 2.6):
            b.cylinder((sx * 14.5, ey, 0.0), (sx * 14.5, ey, 23.4), 1.65, 1.65, 16, "city_clear_glass")
            b.cylinder((sx * 15.4, ey, 0.0), (sx * 15.4, ey, 23.4), 0.32, 0.32, 8, "city_dark_titanium")
            cab_z = 2.4 if (sx * ey > 0) else 11.4
            b.cylinder((sx * 14.5, ey, cab_z), (sx * 14.5, ey, cab_z + 3.2), 1.42, 1.42, 16, "city_dark_titanium")
            b.cylinder((sx * 14.5, ey, cab_z + 0.25), (sx * 14.5, ey, cab_z + 0.48), 1.48, 1.48, 16, "city_glow_cyan")
            b.cylinder((sx * 14.5, ey, cab_z + 2.85), (sx * 14.5, ey, cab_z + 3.05), 1.48, 1.48, 16, "city_glow_warm")

        # Sleek Architectural Seating Benches + Wayfinding Kiosks tucked cleanly along colonnade!
        for by in (-13.5, 13.5):
            b.box((sx * 9.0, by, 0.44), (1.6, 4.8, 0.56), "city_dark_titanium", bevel=0.10, collide=True)
            b.box((sx * 9.0, by, 0.76), (1.25, 4.4, 0.10), "city_nordic_timber", bevel=0.03)
            b.box((sx * 9.0, by, 0.10), (1.72, 4.9, 0.12), "city_glow_warm")

    # Tier-1 Modular Staircase Flights ascending cleanly to mezzanine!
    b.place_atomic("int_modular_stairs", (-9.4, -17.5, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=(1.1, 1.3, 1.4), collide=True)
    b.place_atomic("int_modular_stairs", (9.4, 17.5, 0.0), rot_deg=(0.0, 0.0, 180.0), scale=(1.1, 1.3, 1.4), collide=True)

    # 6. Central Sculptural Reception Pavilion, Tier-1 Concierge Consoles & Holographic Monolith!
    # Concentric illuminated architectural floor inlay rings around reception hub
    for r_fl, mat_r in ((10.8, "city_glow_cyan"), (8.2, "city_brushed_alloy"), (6.0, "city_glow_warm")):
        segs = 28
        for s in range(segs):
            a0 = 2.0 * math.pi * s / segs
            a1 = 2.0 * math.pi * (s + 1) / segs
            b.cylinder(
                (r_fl * math.cos(a0), r_fl * math.sin(a0), 0.03),
                (r_fl * math.cos(a1), r_fl * math.sin(a1), 0.03),
                0.12, 0.12, 6, mat_r,
            )

    # Sculpted circular dark-titanium + Nordic cedar reception desk plinth
    b.cylinder((0.0, 0.0, 0.0), (0.0, 0.0, 1.04), 4.65, 4.35, 32, "city_nordic_timber", smooth=True)
    b.add_col_box((0.0, 0.0, 0.55), (8.8, 8.8, 1.1))
    b.cylinder((0.0, 0.0, 1.04), (0.0, 0.0, 1.24), 4.62, 4.58, 32, "city_dark_titanium", smooth=True)
    b.cylinder((0.0, 0.0, 0.10), (0.0, 0.0, 0.24), 4.74, 4.74, 32, "city_glow_cyan", smooth=True)
    # Tier-1 Concierge Ops Console Banks tucked beside reception!
    b.place_atomic("int_ops_console_bank", (-5.4, 0.0, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=(0.85, 0.85, 0.85), collide=True)
    b.place_atomic("int_ops_console_bank", (5.4, 0.0, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=(0.85, 0.85, 0.85), collide=True)

    # Towering Sculpted Architectural Information Monolith (faceted aerospace titanium + glowing telemetry core)
    b.box((0.0, 0.0, 5.8), (2.2, 4.4, 9.8), "city_dark_titanium", bevel=0.24, collide=True)
    b.box((0.0, 0.0, 6.2), (2.38, 3.0, 7.6), "city_accent_teal", bevel=0.06)
    b.box((0.0, 0.0, 6.2), (2.46, 2.3, 6.2), "city_glow_cyan")
    # Horizontal titanium scan-rib louvers across hologram core for crisp scale detail
    for hz in (3.6, 4.8, 6.0, 7.2, 8.4):
        b.box((0.0, 0.0, hz), (2.52, 2.5, 0.12), "city_dark_titanium")
    for sy in (-1, 1):
        b.box((0.0, sy * 2.45, 7.0), (1.15, 0.72, 11.8), "city_white_cladding", bevel=0.16)
        b.box((0.0, sy * 2.86, 7.0), (0.34, 0.16, 10.2), "city_glow_warm")
    # Floating concentric brushed-alloy + glowing halo rings crowning monolith
    for hz, hr, hmat in ((11.4, 3.8, "city_glow_cyan"), (12.9, 2.6, "city_glow_warm")):
        segs = 28
        for s in range(segs):
            a0 = 2.0 * math.pi * s / segs
            a1 = 2.0 * math.pi * (s + 1) / segs
            b.cylinder(
                (hr * math.cos(a0), hr * math.sin(a0), hz),
                (hr * math.cos(a1), hr * math.sin(a1), hz),
                0.11, 0.11, 8, hmat,
            )

    b.add_socket("lobby_entry_south", (0.0, -25.0, 0.0), (0.0, 0.0, 180.0), "pedestrian_portal")
    b.add_socket("lobby_entry_north", (0.0, 25.0, 0.0), (0.0, 0.0, 0.0), "pedestrian_portal")
    b.add_socket("plaza_dock_east", (36.0, 0.0, 0.0), (0.0, 0.0, 90.0), "plaza_connector")
    b.add_socket("plaza_dock_west", (-36.0, 0.0, 0.0), (0.0, 0.0, -90.0), "plaza_connector")
    b.add_interior_bounds("grand_concourse_lobby", (-15.5, -22.5, 0.0), (15.5, 22.5, 23.0))

    return b.build()


# ---------------------------------------------------------------------------
# 2. city_tower_tapered (~36 x 36 x 146 m, ~24k-38k tris)
#    Stepped Exoskeleton Corporate Tower with Tier-1 Podium & Mechanical Louvers
# ---------------------------------------------------------------------------

def build_city_tower_tapered(load_textures: bool = True) -> Tuple[bpy.types.Object, bpy.types.Object, dict]:
    b = CityBuilder("city_tower_tapered", load_textures=load_textures)

    # A. Walkable Ground Podium composed with Tier-1 Atomic Modules (z = 0..10.8 m)
    b.box((0.0, 0.0, -0.55), (38.0, 38.0, 1.10), "city_concrete_plaza", bevel=0.22, collide=True)
    b.box((0.0, 0.0, 0.04), (32.0, 32.0, 0.18), "city_lobby_marble")
    # Walkable Tier-1 concourse floor tiles inside ground lobby
    for gx in (-6.0, -2.0, 2.0, 6.0):
        for gy in (-10.0, 10.0):
            b.place_atomic("int_concourse_floor", (gx, gy, 0.0), collide=False)

    # Corner mega-piers + Tier-1 corner buttresses & shopfront entrances on +/-Y
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box((sx * 14.5, sy * 14.5, 5.6), (6.4, 6.4, 11.2), "city_white_cladding", bevel=0.36, collide=True)
            b.place_atomic("wall_corner_buttress", (sx * 17.6, sy * 17.6, 0.0), scale=(1.2, 1.2, 2.0), collide=False)
    for sy in (-1, 1):
        rot_ext = 0.0 if sy > 0 else 180.0
        y_f = sy * 16.8
        b.place_atomic("wall_lobby_entrance", (0.0, y_f, 0.0), rot_deg=(0.0, 0.0, rot_ext), scale=(1.5, 1.2, 1.5), collide=True)
        b.place_atomic("flair_angled_canopy", (0.0, y_f + sy * 0.4, 5.4), rot_deg=(0.0, 0.0, rot_ext), scale=(2.2, 1.3, 1.2), collide=False)
        for sx in (-1, 1):
            b.place_atomic("wall_window_bay", (sx * 8.0, y_f, 0.0), rot_deg=(0.0, 0.0, rot_ext), collide=True)
            b.place_atomic("wall_civic_cladding", (sx * 8.0, y_f, 3.6), rot_deg=(0.0, 0.0, rot_ext), collide=False)
            b.place_atomic("wall_window_bay", (sx * 4.0, y_f, 5.4), rot_deg=(0.0, 0.0, rot_ext), collide=False)
    for sx in (-1, 1):
        rot_ext = -90.0 if sx > 0 else 90.0
        for py in (-6.0, 0.0, 6.0):
            b.place_atomic("wall_window_bay", (sx * 16.8, py, 0.0), rot_deg=(0.0, 0.0, rot_ext), collide=True)
            b.place_atomic("wall_civic_cladding", (sx * 16.8, py, 3.6), rot_deg=(0.0, 0.0, rot_ext), collide=False)

    # Podium cornice slab + snow terrace ledge
    b.box((0.0, 0.0, 11.4), (36.8, 36.8, 1.6), "city_white_cladding", bevel=0.35, collide=True)
    b.box((0.0, 0.0, 12.38), (35.2, 35.2, 0.44), "city_snow_cap", bevel=0.14)
    b.add_snow_roof("podium_ledge", (0.0, 0.0, 12.6), (35.2, 35.2))
    # Interior central elevator core
    b.box((0.0, 0.0, 5.6), (10.6, 10.6, 11.2), "city_dark_titanium", bevel=0.25, collide=True)
    b.box((0.0, 0.0, 10.4), (16.5, 16.5, 0.25), "city_glow_warm")

    # B. 4 Stepped Tapered Exoskeleton Tiers with Mechanical Louver Bands (z = 12.5..133 m)
    tiers = [
        (12.5, 44.0, 32.0, 29.8, 5.2),
        (48.0, 79.0, 28.8, 26.2, 4.8),
        (83.0, 110.0, 25.0, 22.4, 4.2),
        (114.0, 133.5, 21.4, 18.8, 3.6),
    ]
    for idx, (z0, z1, w0, w1, ch) in enumerate(tiers):
        r0 = b.chamfer_rect(w0, w0, ch)
        r1 = b.chamfer_rect(w1, w1, ch * 0.88)
        b.prism_loft(
            [[(p[0], p[1], z0) for p in r0], [(p[0], p[1], z1) for p in r1]],
            "city_dark_titanium", cap_start=True, cap_end=True,
        )
        zm = 0.5 * (z0 + z1)
        wm = 0.5 * (w0 + w1)
        b.add_col_box((0.0, 0.0, zm), (wm, wm, z1 - z0))

        # 2K PBR Illuminated Curtain-Wall Glazing on all 4 cardinal faces with deep exoskeleton fins
        gw = wm - ch * 1.95
        for axis, sgn in (("x", 1.0), ("x", -1.0), ("y", 1.0), ("y", -1.0)):
            pos = (sgn * (wm * 0.5 + 0.14), 0.0, zm) if axis == "x" else (0.0, sgn * (wm * 0.5 + 0.14), zm)
            b.add_curtain_wall(
                pos,
                gw,
                (z1 - z0) * 0.92,
                axis,
                sgn,
                cols=max(4, int(gw / 3.3)),
                rows=max(4, int((z1 - z0) / 3.8)),
                seed=410 + idx * 37 + (1 if axis == "x" else 11) + int(sgn * 5),
                fin_every=2,
                fin_depth=0.78,
            )

        # Sculpted Chamfered White-Composite Corner Exoskeleton Mega-Buttresses tapering up each tier
        for sx in (-1, 1):
            for sy in (-1, 1):
                c0x, c0y = sx * (w0 * 0.5 - ch * 0.40), sy * (w0 * 0.5 - ch * 0.40)
                c1x, c1y = sx * (w1 * 0.5 - ch * 0.36), sy * (w1 * 0.5 - ch * 0.36)
                rad0 = 2.65 - idx * 0.25
                rad1 = 2.35 - idx * 0.25
                b.cylinder((c0x, c0y, z0), (c1x, c1y, z1 + 1.2), rad0, rad1, 6, "city_white_cladding", smooth=False)
                # Dark vertical shadow channel inset on each corner buttress
                b.cylinder(
                    (c0x * 1.05, c0y * 1.05, z0 + 1.0),
                    (c1x * 1.05, c1y * 1.05, z1 + 0.5),
                    0.48, 0.40, 6, "city_dark_titanium", smooth=False,
                )

        # Recessed Mechanical Louver Setback Floor + Glowing Perimeter Collar + Snow Terrace
        if idx < 3:
            b.add_louver_collar(
                b.chamfer_rect(w1 + 0.4, w1 + 0.4, ch * 0.88),
                z1, z1 + 4.0,
                glow_mat="city_glow_cyan" if idx % 2 == 0 else "city_glow_warm",
                snow_top=True,
            )
            b.add_snow_roof(f"setback_{idx}", (0.0, 0.0, z1 + 4.3), (w1 + 1.4, w1 + 1.4))

    # C. Sculpted Rooftop Crown, Mechanical Penthouse & Tier-1 Roof Equipment (z = 133.5..148 m)
    b.add_louver_collar(b.chamfer_rect(19.2, 19.2, 3.4), 133.5, 136.5, glow_mat="city_glow_cyan", snow_top=False)
    b.poly_extrude_z(b.chamfer_rect(20.4, 20.4, 3.6), 136.5, 140.2, "city_white_cladding", scale_top=0.88)
    b.poly_extrude_z(b.chamfer_rect(17.8, 17.8, 3.2), 140.2, 140.75, "city_snow_cap")
    b.add_snow_roof("crown_roof", (0.0, 0.0, 140.75), (17.8, 17.8))

    # Rooftop penthouse with Tier-1 exhaust turbine & radar mast
    b.box((-2.2, 0.0, 142.4), (7.6, 8.8, 3.4), "city_dark_titanium", bevel=0.25)
    b.box((-2.2, 0.0, 144.2), (7.0, 8.2, 0.35), "city_snow_cap", bevel=0.10)
    b.place_atomic("roof_exhaust_turbine", (-2.5, 1.5, 144.3), scale=(1.1, 1.1, 1.1), collide=False)
    b.place_atomic("roof_radar_mast", (3.8, -2.5, 140.5), scale=(1.2, 1.2, 1.2), collide=False)
    b.cylinder((4.6, 3.4, 140.5), (4.6, 3.4, 149.5), 0.52, 0.12, 10, "city_brushed_alloy")
    b.cylinder((4.6, 3.4, 148.8), (4.6, 3.4, 149.8), 0.32, 0.18, 8, "city_glow_red")

    b.add_socket("entry_south", (0.0, -18.5, 0.0), (0.0, 0.0, 180.0), "pedestrian_portal")
    b.add_socket("entry_north", (0.0, 18.5, 0.0), (0.0, 0.0, 0.0), "pedestrian_portal")
    b.add_interior_bounds("podium_lobby", (-12.0, -15.5, 0.0), (12.0, 15.5, 11.0))

    return b.build()


# ---------------------------------------------------------------------------
# 3. city_tower_blade (~28 x 48 x 174 m, ~26k-38k tris)
#    Cantilevered Fin-Blade Skyscraper with Articulated Spine Sides & Sky-Notches
# ---------------------------------------------------------------------------

def build_city_tower_blade(load_textures: bool = True) -> Tuple[bpy.types.Object, bpy.types.Object, dict]:
    b = CityBuilder("city_tower_blade", load_textures=load_textures)

    # A. Walkable Tier-1 Composed Arcade Podium (z = 0..11.6 m)
    b.box((0.0, 0.0, -0.55), (30.0, 48.0, 1.10), "city_concrete_plaza", bevel=0.22, collide=True)
    b.box((0.0, 0.0, 0.04), (26.0, 44.0, 0.18), "city_lobby_marble")
    b.box((0.0, 0.0, 5.6), (15.5, 28.0, 11.2), "city_dark_titanium", bevel=0.25, collide=True)
    # Tier-1 arcade bays along +/-X
    for sx in (-1, 1):
        rot_ext = -90.0 if sx > 0 else 90.0
        for py in (-16.0, -8.0, 8.0, 16.0):
            b.place_atomic("wall_window_bay", (sx * 10.6, py, 0.0), rot_deg=(0.0, 0.0, rot_ext), collide=True)
            b.place_atomic("wall_civic_cladding", (sx * 10.6, py, 3.6), rot_deg=(0.0, 0.0, rot_ext), collide=False)
        b.place_atomic("wall_lobby_entrance", (sx * 10.6, 0.0, 0.0), rot_deg=(0.0, 0.0, rot_ext), scale=(1.5, 1.1, 1.5), collide=True)
        # Sculpted exterior arcade colonnade piers
        for py in (-19.5, -10.5, 0.0, 10.5, 19.5):
            b.box((sx * 12.6, py, 5.6), (2.2, 2.4, 11.2), "city_white_cladding", bevel=0.18, collide=True)
        b.box((sx * 13.4, 0.0, 10.9), (0.28, 43.0, 0.34), "city_glow_warm")

    b.box((0.0, 0.0, 11.8), (29.2, 47.2, 1.6), "city_white_cladding", bevel=0.35, collide=True)
    b.box((0.0, 0.0, 12.75), (27.8, 45.8, 0.42), "city_snow_cap", bevel=0.12)

    # B. Sculpted Stepped-Blade Core with Dramatic Diagonal Slashed Crown (z = 12.6..162 m)
    blade_z = [12.6, 48.0, 86.0, 124.0, 160.0]
    rings = []
    for z in blade_z:
        t = (z - 12.6) / 147.4
        hw = 13.6 - 2.6 * t
        hd = 22.4 - 2.4 * t
        if z > 152.0:
            pts = [
                (-hw + 2.4, -hd, 134.0),
                (hw - 2.4, -hd, 134.0),
                (hw, -hd + 3.2, 138.0),
                (hw, hd - 3.2, 158.0),
                (hw - 2.4, hd, 160.5),
                (-hw + 2.4, hd, 160.5),
                (-hw, hd - 3.2, 158.0),
                (-hw, -hd + 3.2, 138.0),
            ]
        else:
            pts = [(p[0], p[1], z) for p in b.chamfer_rect(hw * 2.0, hd * 2.0, 3.2)]
        rings.append(pts)

    b.prism_loft(rings, "city_dark_titanium", cap_start=True, cap_end=True)
    b.add_col_box((0.0, 0.0, 76.0), (24.0, 42.0, 130.0))

    # Broad +/-X Illuminated 2K PBR Curtain-Wall Facades with Deep Exoskeleton Ribs & Sky-Balcony Notches
    for sx in (-1, 1):
        for idx, (z0, z1) in enumerate(((15.0, 49.0), (53.0, 88.0), (92.0, 127.0))):
            zm = 0.5 * (z0 + z1)
            t = (zm - 12.6) / 147.4
            hw = 13.6 - 2.6 * t
            hd = 22.4 - 2.4 * t
            b.add_curtain_wall(
                (sx * (hw + 0.14), 0.0, zm),
                hd * 1.72,
                (z1 - z0) * 0.94,
                "x",
                float(sx),
                cols=9,
                rows=max(6, int((z1 - z0) / 3.8)),
                seed=610 + sx * 23 + idx * 41,
                fin_every=3,
                fin_depth=0.92,
            )
        # Upper sloped diagonal glazed crown bay on +/-X (z = 130..146 m toward +Y)
        b.add_curtain_wall(
            (sx * 11.4, 7.5, 138.5),
            19.5, 15.0, "x", float(sx),
            cols=5, rows=4, seed=699 + sx * 7, fin_every=2, fin_depth=0.75,
        )

    # C. Richly Articulated +/-Y Narrow Spine Edges (ZERO flat untextured slabs!)
    # Multi-layered stepped wing buttresses, recessed illuminated glass spine strips, & louver bands!
    for sy in (-1, 1):
        z_top = 163.0 if sy > 0 else 138.0
        # Twin flanking tapered white composite spine cheeks framing a recessed central glazed notch!
        for sx in (-1, 1):
            b.poly_extrude_z(
                b.chamfer_rect(6.8, 4.6, 0.9, sx * 7.2, sy * 22.2),
                12.6, z_top, "city_white_cladding",
                scale_top=0.80, offset_top=(-sx * 1.4, -sy * 2.2),
            )
            # Dark structural shadow flute along each outer cheek
            b.cylinder(
                (sx * 10.6, sy * 21.8, 14.0),
                (sx * 8.6, sy * 19.8, z_top - 2.0),
                0.55, 0.42, 6, "city_dark_titanium", smooth=False,
            )
        # Central recessed vertical illuminated curtain-wall strip along +/-Y narrow nose!
        n_segs = 3 if sy < 0 else 4
        seg_h = (z_top - 16.0) / n_segs
        for k in range(n_segs):
            zs0 = 15.0 + k * seg_h
            zs1 = zs0 + seg_h - 3.6
            zm = 0.5 * (zs0 + zs1)
            t = (zm - 12.6) / max(1.0, (z_top - 12.6))
            yn = sy * (22.8 - 2.1 * t)
            b.add_curtain_wall(
                (0.0, yn, zm), 7.6, (zs1 - zs0), "y", float(sy),
                cols=3, rows=max(4, int((zs1 - zs0) / 3.8)),
                seed=750 + sy * 13 + k * 29,
                glass_mat="city_curtain_glass_dense", fin_every=1, fin_depth=0.55,
            )
            # Projecting horizontal composite wind-blade collar crossing the narrow spine
            b.box((0.0, yn + sy * 0.65, zs1 + 1.8), (19.0 - 2.5 * t, 2.2, 2.6), "city_platinum_cladding", bevel=0.22)
            b.box((0.0, yn + sy * 1.75, zs1 + 1.8), (16.5 - 2.2 * t, 0.25, 0.42), "city_glow_cyan")

        # Continuous glowing cyan edge accent spine
        b.cylinder((0.0, sy * 24.4, 15.0), (0.0, sy * 22.0, z_top - 2.0), 0.26, 0.22, 6, "city_glow_cyan")

    # Mechanical horizontal louver shadow-bands around entire tower at z=51m and z=90m
    for mz in (49.2, 88.2):
        t = (mz - 12.6) / 147.4
        hw = 13.6 - 2.6 * t
        hd = 22.4 - 2.4 * t
        b.add_louver_collar(b.chamfer_rect(hw * 2.04, hd * 2.04, 3.0), mz, mz + 3.6, glow_mat="city_glow_cyan", snow_top=True)

    # D. Sloped Crown Penthouse, Snow Cap, Tier-1 Roof Equipment & Twin Spires (z = 152..174 m)
    b.box((0.0, 11.5, 156.5), (14.6, 12.5, 6.2), "city_white_cladding", bevel=0.32)
    b.box((0.0, 11.5, 159.9), (13.8, 11.8, 0.55), "city_snow_cap", bevel=0.14)
    b.add_snow_roof("blade_crown_snow", (0.0, 11.5, 160.2), (13.8, 11.8), normal_z_min=0.65)
    b.place_atomic("roof_exhaust_turbine", (0.0, 8.5, 160.1), scale=(1.2, 1.2, 1.2), collide=False)
    b.place_atomic("roof_radar_mast", (-4.2, 14.2, 160.1), scale=(1.2, 1.2, 1.2), collide=False)
    for mx, my, mh in ((-4.2, 16.5, 174.5), (4.6, 15.0, 169.0)):
        b.cylinder((mx, my, 158.0), (mx, my, mh), 0.52, 0.13, 10, "city_brushed_alloy")
        b.cylinder((mx, my, mh - 0.6), (mx, my, mh + 0.35), 0.32, 0.18, 8, "city_glow_red")

    b.add_socket("arcade_east", (14.5, 0.0, 0.0), (0.0, 0.0, 90.0), "pedestrian_portal")
    b.add_socket("arcade_west", (-14.5, 0.0, 0.0), (0.0, 0.0, -90.0), "pedestrian_portal")
    b.add_interior_bounds("blade_ground_arcade", (-12.5, -21.0, 0.0), (12.5, 21.0, 11.0))

    return b.build()


# ---------------------------------------------------------------------------
# 4. city_needle_spire (~24 x 24 x 198 m, ~22k-36k tris)
#    Octagonal Observation Needle Spire with Exoskeleton Ribs & Sky-Pod
# ---------------------------------------------------------------------------

def build_city_needle_spire(load_textures: bool = True) -> Tuple[bpy.types.Object, bpy.types.Object, dict]:
    b = CityBuilder("city_needle_spire", load_textures=load_textures)

    # A. Walkable Octagonal Tier-1 Podium Base (z = 0..14.5 m)
    b.poly_extrude_z(b.regular_poly(8, 13.6, 13.6, rot_rad=math.pi / 8), -0.9, 0.15, "city_concrete_plaza")
    b.poly_extrude_z(b.regular_poly(8, 11.4, 11.4, rot_rad=math.pi / 8), 0.15, 13.6, "city_curtain_glass_dense")
    # Tier-1 entrance portals, window bays, civic cladding & corner buttresses wrapping all 8 octagonal facets!
    for k in range(8):
        ang = k * 45.0
        rad = math.radians(ang)
        px, py = math.cos(rad) * 11.1, math.sin(rad) * 11.1
        if k % 2 == 0:
            part = "wall_lobby_entrance" if k in (2, 6) else "wall_window_bay"
            b.place_atomic(part, (px, py, 0.15), rot_deg=(0.0, 0.0, ang - 90.0), scale=(1.4, 1.0, 1.4), collide=True)
            b.place_atomic("flair_angled_canopy", (px * 1.04, py * 1.04, 5.2), rot_deg=(0.0, 0.0, ang - 90.0), scale=(1.5, 1.1, 1.0), collide=False)
        else:
            b.place_atomic("wall_civic_cladding", (px, py, 0.15), rot_deg=(0.0, 0.0, ang - 90.0), scale=(1.35, 1.0, 1.4), collide=True)
            b.place_atomic("wall_window_bay", (px, py, 5.2), rot_deg=(0.0, 0.0, ang - 90.0), scale=(1.35, 1.0, 1.4), collide=False)
        ang_c = math.radians(ang + 22.5)
        b.place_atomic("wall_corner_buttress", (math.cos(ang_c) * 11.8, math.sin(ang_c) * 11.8, 0.15), scale=(1.1, 1.1, 2.8), collide=False)
    # Tier-1 rooftop exhaust turbines flanking the podium terrace
    b.place_atomic("roof_exhaust_turbine", (-8.5, 6.5, 15.2), scale=(1.0, 1.0, 1.0), collide=False)
    b.place_atomic("roof_exhaust_turbine", (8.5, -6.5, 15.2), scale=(1.0, 1.0, 1.0), collide=False)
    b.poly_extrude_z(b.regular_poly(8, 12.8, 12.8, rot_rad=math.pi / 8), 13.2, 15.2, "city_white_cladding")
    b.poly_extrude_z(b.regular_poly(8, 12.4, 12.4, rot_rad=math.pi / 8), 15.2, 15.65, "city_snow_cap")
    b.add_snow_roof("needle_podium_ledge", (0.0, 0.0, 15.65), (24.0, 24.0))
    b.add_col_box((0.0, 0.0, 7.5), (22.0, 22.0, 15.0))

    # B. Tapered Faceted 2K PBR Illuminated Glass Shaft with Mechanical Louver Collars (z = 15.5..154 m)
    sections = [
        (15.5, 48.0, 10.6, 9.1),
        (51.5, 84.0, 8.9, 7.3),
        (87.5, 119.0, 7.1, 5.5),
        (122.5, 150.0, 5.3, 3.8),
    ]
    for sidx, (z0, z1, r0, r1) in enumerate(sections):
        p0 = [(p[0], p[1], z0) for p in b.regular_poly(8, r0, r0, rot_rad=math.pi / 8)]
        p1 = [(p[0], p[1], z1) for p in b.regular_poly(8, r1, r1, rot_rad=math.pi / 8)]
        b.prism_loft([p0, p1], "city_curtain_glass", cap_start=True, cap_end=True, uv_offset=(sidx * 4.3, sidx * 2.1))
        # Physical horizontal floor spandrel rings around every storey!
        n_fl = max(4, int((z1 - z0) / 4.2))
        for k in range(1, n_fl):
            ft = k / n_fl
            flz = z0 + ft * (z1 - z0)
            fr = r0 + ft * (r1 - r0)
            b.poly_extrude_z(
                b.regular_poly(8, fr + 0.24, fr + 0.24, rot_rad=math.pi / 8),
                flz - 0.22, flz + 0.22, "city_dark_titanium",
            )
        # Mechanical louver setback collar between shaft sections
        if sidx < 3:
            b.add_louver_collar(
                b.regular_poly(8, r1 + 0.35, r1 + 0.35, rot_rad=math.pi / 8),
                z1, z1 + 3.5,
                glow_mat="city_glow_cyan" if sidx % 2 == 0 else "city_glow_warm",
                snow_top=True,
            )

    b.add_col_box((0.0, 0.0, 84.0), (14.0, 14.0, 136.0))

    # 8 Dramatic External Sculpted White-Composite & Titanium Exoskeleton Buttress Fins
    for i in range(8):
        ang = math.pi / 8 + i * math.pi / 4
        ca, sa = math.cos(ang), math.sin(ang)
        mat_fin = "city_white_cladding" if i % 2 == 0 else "city_platinum_cladding"
        b.cylinder((ca * 11.0, sa * 11.0, 0.0), (ca * 4.0, sa * 4.0, 152.0), 0.92, 0.34, 6, mat_fin, smooth=False)
        b.cylinder((ca * 11.45, sa * 11.45, 16.0), (ca * 4.25, sa * 4.25, 150.0), 0.24, 0.14, 6, "city_dark_titanium", smooth=False)

    # C. Cantilevered Multi-Tiered Sky-Observatory Pod (z = 148..162 m)
    # Underside radial structural struts supporting the cantilevered saucer
    for i in range(8):
        ang = i * math.pi / 4
        ca, sa = math.cos(ang), math.sin(ang)
        b.cylinder((ca * 3.8, sa * 3.8, 142.0), (ca * 7.8, sa * 7.8, 151.5), 0.38, 0.28, 6, "city_dark_titanium")
    b.poly_extrude_z(b.regular_poly(16, 4.6, 4.6), 149.0, 152.2, "city_white_cladding", scale_top=1.82)
    b.poly_extrude_z(b.regular_poly(16, 7.6, 7.6), 152.2, 156.8, "city_curtain_glass_dense")
    b.poly_extrude_z(b.regular_poly(16, 8.6, 8.6), 156.8, 159.4, "city_white_cladding", scale_top=0.82)
    b.poly_extrude_z(b.regular_poly(16, 8.65, 8.65), 156.8, 157.5, "city_glow_cyan")
    b.poly_extrude_z(b.regular_poly(16, 7.0, 7.0), 159.4, 159.95, "city_snow_cap")
    b.add_snow_roof("needle_obs_deck", (0.0, 0.0, 159.95), (14.0, 14.0))

    # Tier-1 Roof Radar Mast & Tall Multi-Stage Communications Needle Spire (z = 160..198 m)
    b.place_atomic("roof_radar_mast", (3.6, 0.0, 159.8), scale=(1.1, 1.1, 1.1), collide=False)
    b.cylinder((0.0, 0.0, 159.5), (0.0, 0.0, 178.0), 1.65, 0.62, 14, "city_white_cladding")
    b.cylinder((0.0, 0.0, 178.0), (0.0, 0.0, 198.0), 0.62, 0.12, 10, "city_brushed_alloy")
    for rz in (167.0, 175.0, 184.0):
        rr = 2.4 - (rz - 167.0) * 0.065
        b.cylinder((0.0, 0.0, rz - 0.28), (0.0, 0.0, rz + 0.28), rr, rr, 16, "city_dark_titanium")
        b.cylinder((0.0, 0.0, rz - 0.08), (0.0, 0.0, rz + 0.08), rr + 0.08, rr + 0.08, 16, "city_glow_cyan")
    b.cylinder((0.0, 0.0, 197.0), (0.0, 0.0, 198.5), 0.38, 0.20, 10, "city_glow_red")

    b.add_socket("entry_south", (0.0, -13.0, 0.0), (0.0, 0.0, 180.0), "pedestrian_portal")
    b.add_interior_bounds("needle_lobby", (-8.5, -8.5, 0.0), (8.5, 8.5, 13.0))

    return b.build()


# ---------------------------------------------------------------------------
# 5. city_plaza_dome (~80 x 80 x 31 m, ~35k-55k tris)
#    Monumental Ribbed Geodesic Civic Transit Dome & Terraced Circular Plaza
# ---------------------------------------------------------------------------

def build_city_plaza_dome(load_textures: bool = True) -> Tuple[bpy.types.Object, bpy.types.Object, dict]:
    b = CityBuilder("city_plaza_dome", load_textures=load_textures)

    # A. Terraced Circular Amphitheater Plaza Base & Snow-Dusted Retaining Skirt
    b.cylinder((0.0, 0.0, -2.0), (0.0, 0.0, -0.7), 41.5, 40.5, 36, "city_concrete_plaza", smooth=True)
    b.cylinder((0.0, 0.0, -0.7), (0.0, 0.0, 0.0), 38.0, 37.2, 36, "city_concrete_plaza", smooth=True)
    b.cylinder((0.0, 0.0, -0.02), (0.0, 0.0, 0.06), 31.8, 31.8, 36, "city_lobby_marble", smooth=True)
    b.add_col_box((0.0, 0.0, -1.0), (79.0, 79.0, 2.0))

    # Tier-1 Concourse Floor tiles lining the 4 cardinal interior avenues inside the dome
    for ax in (-22.0, -18.0, -14.0, -10.0, 10.0, 14.0, 18.0, 22.0):
        b.place_atomic("int_concourse_floor", (ax, 0.0, 0.06), collide=False)
        b.place_atomic("int_concourse_floor", (0.0, ax, 0.06), collide=False)

    # Perimeter Tier-1 Plaza Curb & Bollards + Snow-Dusted Outer Terrace Skirts
    for k in range(12):
        ang_deg = 15.0 + k * 30.0
        if ang_deg % 90.0 < 14.0 or ang_deg % 90.0 > 76.0:
            continue
        rad = math.radians(ang_deg)
        b.place_atomic(
            "found_plaza_curb_edge",
            (37.2 * math.cos(rad), 37.2 * math.sin(rad), -0.02),
            rot_deg=(0.0, 0.0, ang_deg - 90.0),
            collide=False,
        )
        # Sculpted snow drift bank resting against outer retaining ledge
        b.cylinder(
            (39.4 * math.cos(rad - 0.14), 39.4 * math.sin(rad - 0.14), -0.52),
            (39.4 * math.cos(rad + 0.14), 39.4 * math.sin(rad + 0.14), -0.52),
            1.45, 1.45, 8, "city_snow_cap", smooth=True,
        )
    b.add_snow_roof("plaza_outer_apron", (0.0, 0.0, 0.0), (80.0, 80.0))

    # B. Tier-1 Composed Perimeter Concourse Drum Bays (between the 4 cardinal archways!)
    for k in range(16):
        if k % 4 == 0:
            continue  # Open cardinal avenue archway!
        ang_deg = k * 22.5 + 11.25
        rad = math.radians(ang_deg)
        r_wall = 31.4
        part = "wall_window_bay" if k % 2 == 1 else "wall_civic_cladding"
        b.place_atomic(
            part,
            (r_wall * math.cos(rad), r_wall * math.sin(rad), 0.0),
            rot_deg=(0.0, 0.0, ang_deg - 90.0),
            scale=(1.55, 1.1, 1.25),
            collide=True,
        )

    # C. Monumental Sculpted Geodesic Steel-and-Composite Rib Vault (R = 32 m, H = 28 m)
    n_ribs = 16
    dome_r = 32.0
    dome_h = 28.0
    arch_pts = 10

    def dome_rz(t: float) -> Tuple[float, float]:
        r = dome_r * math.cos(t * math.pi * 0.415)
        z = dome_h * math.sin(t * math.pi * 0.485)
        return r, z

    for i in range(n_ribs):
        ang = 2.0 * math.pi * i / n_ribs
        ca, sa = math.cos(ang), math.sin(ang)

        # Heavy battered exterior structural buttress pier anchoring every dome rib to the plaza!
        b.box(
            (33.2 * ca, 33.2 * sa, 2.2),
            (3.6, 1.75, 4.4),
            "city_white_cladding",
            rot_deg=(0.0, 0.0, math.degrees(ang)),
            bevel=0.22,
            collide=True,
        )
        b.box(
            (34.6 * ca, 34.6 * sa, 4.5),
            (1.6, 1.4, 0.42),
            "city_snow_cap",
            rot_deg=(0.0, 0.0, math.degrees(ang)),
        )

        # Double-flange sculpted rib truss arching up to oculus ring
        for s in range(arch_pts):
            t0, t1 = s / arch_pts, (s + 1) / arch_pts
            r0, z0 = dome_rz(t0)
            r1, z1 = dome_rz(t1)
            # Outer white composite aero-rib
            b.cylinder(
                (r0 * ca, r0 * sa, z0), (r1 * ca, r1 * sa, z1),
                0.72 - t0 * 0.24, 0.72 - t1 * 0.24, 8, "city_white_cladding", smooth=False,
            )
            # Inner dark-titanium structural truss chord (gives true 3D cathedral depth!)
            b.cylinder(
                ((r0 - 0.95) * ca, (r0 - 0.95) * sa, max(0.2, z0 - 0.55)),
                ((r1 - 0.95) * ca, (r1 - 0.95) * sa, max(0.2, z1 - 0.55)),
                0.32, 0.28, 6, "city_dark_titanium", smooth=False,
            )
            # Glowing architectural rib wash on alternate arches
            if i % 2 == 0 and s >= 2:
                b.cylinder(
                    ((r0 - 0.55) * ca, (r0 - 0.55) * sa, z0 - 0.28),
                    ((r1 - 0.55) * ca, (r1 - 0.55) * sa, z1 - 0.28),
                    0.14, 0.14, 6, "city_glow_cyan",
                )

        # Geodesic ring purlins, diagonal X-braces & low-iron curved glazing panels
        ang2 = 2.0 * math.pi * (i + 1) / n_ribs
        ca2, sa2 = math.cos(ang2), math.sin(ang2)
        start_band = 2 if (i % 4 == 0 or (i + 1) % 4 == 0) else 1
        for s in range(start_band, arch_pts):
            t0, t1 = s / arch_pts, (s + 1) / arch_pts
            r0, z0 = dome_rz(t0)
            r1, z1 = dome_rz(t1)
            # Horizontal ring purlin
            b.cylinder((r1 * ca, r1 * sa, z1), (r1 * ca2, r1 * sa2, z1), 0.30, 0.30, 6, "city_dark_titanium")
            # Diagonal geodesic bracing strut (alternating herringbone chevron!)
            if (i + s) % 2 == 0:
                b.cylinder((r0 * ca, r0 * sa, z0), (r1 * ca2, r1 * sa2, z1), 0.16, 0.16, 6, "city_slate_steel")
            else:
                b.cylinder((r0 * ca2, r0 * sa2, z0), (r1 * ca, r1 * sa, z1), 0.16, 0.16, 6, "city_slate_steel")
            # Curved translucent glazing facet
            b.prism_loft(
                [
                    [(r0 * ca, r0 * sa, z0), (r0 * ca2, r0 * sa2, z0)],
                    [(r1 * ca, r1 * sa, z1), (r1 * ca2, r1 * sa2, z1)],
                ],
                "city_clear_glass",
                cap_start=False, cap_end=False, closed_ring=False,
            )

    # D. Elevated Oculus Skylight Lantern Crown & Beacon Ring (z = 26.5..31.0 m)
    b.cylinder((0.0, 0.0, 26.2), (0.0, 0.0, 28.4), 9.4, 8.6, 28, "city_white_cladding")
    b.cylinder((0.0, 0.0, 28.0), (0.0, 0.0, 30.2), 8.2, 5.4, 28, "city_clear_glass")
    b.cylinder((0.0, 0.0, 26.5), (0.0, 0.0, 27.1), 9.55, 9.55, 28, "city_glow_cyan")
    b.cylinder((0.0, 0.0, 28.2), (0.0, 0.0, 28.6), 8.6, 8.1, 28, "city_snow_cap")
    b.cylinder((0.0, 0.0, 30.0), (0.0, 0.0, 30.7), 5.6, 4.8, 24, "city_dark_titanium")
    b.add_snow_roof("dome_oculus_rim", (0.0, 0.0, 28.6), (17.2, 17.2))

    # E. 4 Monumental Cardinal Arched Portal Vestibules (+/-X, +/-Y)
    for rot_z in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(rot_z)
        ca, sa = math.cos(rad), math.sin(rad)
        cx, cy = ca * 34.2, sa * 34.2
        b.box((cx, cy, 9.8), (7.6, 15.6, 1.45), "city_white_cladding", rot_deg=(0.0, 0.0, rot_z), bevel=0.28, collide=True)
        b.box((cx, cy, 10.68), (7.0, 14.8, 0.42), "city_snow_cap", rot_deg=(0.0, 0.0, rot_z), bevel=0.12)
        b.box((cx, cy, 8.95), (6.4, 13.8, 0.24), "city_glow_cyan", rot_deg=(0.0, 0.0, rot_z))
        # Wide terraced entrance stairs extending radially outward
        b.box((ca * 38.6, sa * 38.6, -0.35), (4.2, 14.2, 0.72), "city_concrete_plaza", rot_deg=(0.0, 0.0, rot_z), bevel=0.06, collide=True)
        for side in (-1, 1):
            px = ca * 34.0 - sa * (side * 7.0)
            py = sa * 34.0 + ca * (side * 7.0)
            b.box((px, py, 4.9), (6.0, 1.8, 9.8), "city_white_cladding", rot_deg=(0.0, 0.0, rot_z), bevel=0.24, collide=True)
            b.box((px, py, 4.9), (6.2, 0.4, 8.6), "city_dark_titanium", rot_deg=(0.0, 0.0, rot_z))

    # F. Walkable Interior Promenade Rings, Central Civic Hub & Kiosk Pavilions
    for r_ring, mat_r in ((22.5, "city_glow_cyan"), (13.2, "city_glow_warm"), (6.8, "city_glow_cyan")):
        for s in range(36):
            a0 = 2.0 * math.pi * s / 36
            a1 = 2.0 * math.pi * (s + 1) / 36
            b.cylinder(
                (r_ring * math.cos(a0), r_ring * math.sin(a0), 0.10),
                (r_ring * math.cos(a1), r_ring * math.sin(a1), 0.10),
                0.20, 0.20, 6, mat_r,
            )
    # Central sculptural civic transit spire & information hub
    b.cylinder((0.0, 0.0, 0.0), (0.0, 0.0, 1.35), 5.8, 5.2, 28, "city_white_cladding", smooth=True)
    b.cylinder((0.0, 0.0, 1.35), (0.0, 0.0, 1.55), 5.3, 5.3, 28, "city_dark_titanium", smooth=True)
    b.add_col_box((0.0, 0.0, 0.75), (10.8, 10.8, 1.5))
    b.cylinder((0.0, 0.0, 1.55), (0.0, 0.0, 14.2), 1.65, 0.42, 14, "city_brushed_alloy")
    b.cylinder((0.0, 0.0, 4.2), (0.0, 0.0, 10.5), 2.15, 1.45, 14, "city_glow_cyan")
    # 8 Radial Promenade Kiosks
    for k in range(8):
        ang = math.radians(22.5 + k * 45.0)
        kx, ky = 17.8 * math.cos(ang), 17.8 * math.sin(ang)
        b.box((kx, ky, 1.6), (3.6, 2.4, 3.2), "city_white_cladding", rot_deg=(0.0, 0.0, math.degrees(ang)), bevel=0.18, collide=True)
        b.box((kx, ky, 2.65), (3.72, 1.9, 0.42), "city_glow_warm", rot_deg=(0.0, 0.0, math.degrees(ang)))

    b.add_socket("concourse_east", (39.5, 0.0, 0.0), (0.0, 0.0, 0.0), "pedestrian_avenue")
    b.add_socket("concourse_north", (0.0, 39.5, 0.0), (0.0, 0.0, 90.0), "pedestrian_avenue")
    b.add_socket("concourse_west", (-39.5, 0.0, 0.0), (0.0, 0.0, 180.0), "pedestrian_avenue")
    b.add_socket("concourse_south", (0.0, -39.5, 0.0), (0.0, 0.0, 270.0), "pedestrian_avenue")
    b.add_interior_bounds("plaza_dome_promenade", (-29.0, -29.0, 0.0), (29.0, 29.0, 25.0))

    return b.build()


# ---------------------------------------------------------------------------
# 6. city_transit_viaduct (~14 x 48 x 26 m, ~12k-20k tris)
#    Sculpted Cantilevered Y-Pylon Elevated Maglev Transit Causeway
# ---------------------------------------------------------------------------

def build_city_transit_viaduct(load_textures: bool = True) -> Tuple[bpy.types.Object, bpy.types.Object, dict]:
    b = CityBuilder("city_transit_viaduct", load_textures=load_textures)

    length = 48.0
    deck_z = 22.0

    # Sculpted chamfered cantilevered aerodynamic box-girder spine (along Y: -24..+24)
    r_girder = [
        (-3.2, -length * 0.5, deck_z - 2.8),
        (3.2, -length * 0.5, deck_z - 2.8),
        (7.1, -length * 0.5, deck_z - 0.6),
        (7.1, -length * 0.5, deck_z + 0.55),
        (-7.1, -length * 0.5, deck_z + 0.55),
        (-7.1, -length * 0.5, deck_z - 0.6),
    ]
    r_girder2 = [(p[0], length * 0.5, p[2]) for p in r_girder]
    b.prism_loft([r_girder, r_girder2], "city_white_cladding", cap_start=True, cap_end=True)
    b.add_col_box((0.0, 0.0, deck_z - 1.0), (14.2, length, 3.2))

    # Central structural median spine & snow-dusted coping
    b.box((0.0, 0.0, deck_z + 1.2), (1.45, length, 1.35), "city_dark_titanium", bevel=0.14, collide=True)
    b.box((0.0, 0.0, deck_z + 1.92), (1.15, length, 0.26), "city_snow_cap", bevel=0.06)
    b.add_snow_roof("viaduct_median", (0.0, 0.0, deck_z + 2.05), (1.2, length))

    # Twin Recessed Illuminated Maglev Guideways with Linear-Motor Coils & Glass Windscreens
    for sx in (-1, 1):
        tx = sx * 3.65
        b.box((tx, 0.0, deck_z + 0.65), (4.4, length, 0.24), "city_dark_titanium")
        # Glowing cyan magnetic levitation rails
        for rx in (-1.30, 1.30):
            b.box((tx + rx, 0.0, deck_z + 0.82), (0.26, length, 0.16), "city_glow_cyan")
        # Periodic linear-motor stator coil blocks down center of each guideway
        for cy in range(-22, 23, 4):
            b.box((tx, float(cy), deck_z + 0.78), (1.4, 1.8, 0.18), "city_slate_steel", bevel=0.04)
            b.box((tx, float(cy), deck_z + 0.88), (0.6, 0.45, 0.08), "city_glow_amber")
        # Outer beveled aerodynamic parapet fascia + low-iron glass windscreen
        b.box((sx * 6.62, 0.0, deck_z + 1.2), (0.90, length, 1.40), "city_white_cladding", bevel=0.14, collide=True)
        b.box((sx * 6.82, 0.0, deck_z + 2.55), (0.14, length * 0.98, 1.45), "city_clear_glass")
        b.box((sx * 7.16, 0.0, deck_z - 0.35), (0.20, length, 0.28), "city_glow_warm")
        # Sculpted titanium windscreen stanchions every 6 m
        for py in range(-21, 22, 6):
            b.box((sx * 6.72, float(py), deck_z + 2.55), (0.34, 0.28, 1.65), "city_dark_titanium", bevel=0.04)

    # Under-deck transverse structural diaphragm ribs, diagonal Warren truss webbing & utility conduits
    for py in range(-20, 21, 8):
        b.box((0.0, float(py), deck_z - 2.35), (12.8, 0.82, 1.25), "city_dark_titanium", bevel=0.10)
    for sx in (-1, 1):
        for py in range(-20, 20, 8):
            b.cylinder((sx * 4.8, float(py), deck_z - 2.3), (sx * 4.8, float(py + 8), deck_z - 0.8), 0.22, 0.22, 6, "city_slate_steel")
            b.cylinder((sx * 4.8, float(py + 8), deck_z - 2.3), (sx * 4.8, float(py), deck_z - 0.8), 0.22, 0.22, 6, "city_slate_steel")
    for cx in (-1.5, 1.5):
        b.cylinder((cx, -length * 0.5, deck_z - 3.15), (cx, length * 0.5, deck_z - 3.15), 0.34, 0.34, 10, "city_brushed_alloy")

    # Two Sculpted Cantilevered Y-Pylons with Battered Concrete Plinths, Tier-1 Lightboxes & Service Catwalks
    for py in (-14.0, 14.0):
        b.box((0.0, py, 0.85), (6.6, 5.4, 2.7), "city_concrete_plaza", bevel=0.28, collide=True)
        b.box((0.0, py, 2.25), (6.0, 4.9, 0.34), "city_snow_cap", bevel=0.10)
        b.poly_extrude_z(b.chamfer_rect(4.4, 3.5, 0.65, 0.0, py), 1.9, 13.0, "city_white_cladding", scale_top=0.82)
        b.add_col_box((0.0, py, 10.5), (4.6, 3.8, 21.0))
        # Dark recessed vertical tension spine on pylon stem + Tier-1 wayfinding lightboxes & catwalk landing!
        b.box((0.0, py, 7.6), (4.55, 0.9, 10.2), "city_dark_titanium", bevel=0.08)
        b.place_atomic("flair_wall_lightbox", (0.0, py + 1.6, 9.2), rot_deg=(0.0, 0.0, 0.0), scale=(1.1, 1.0, 1.1), collide=False)
        b.place_atomic("flair_wall_lightbox", (0.0, py - 1.6, 9.2), rot_deg=(0.0, 0.0, 180.0), scale=(1.1, 1.0, 1.1), collide=False)
        b.place_atomic("flair_catwalk_balcony", (0.0, py + 1.5, 15.8), rot_deg=(0.0, 0.0, 0.0), scale=(1.1, 0.85, 0.9), collide=False)
        for sx in (-1, 1):
            b.cylinder((sx * 0.85, py, 12.0), (sx * 5.25, py, deck_z - 1.2), 1.52, 1.18, 8, "city_white_cladding", smooth=False)
            b.cylinder((sx * 0.95, py, 12.0), (sx * 5.35, py, deck_z - 1.2), 0.22, 0.22, 6, "city_glow_cyan")
        b.box((0.0, py, 16.5), (5.8, 1.7, 1.5), "city_dark_titanium", bevel=0.16)
        b.box((0.0, py, 16.5), (2.4, 1.85, 0.40), "city_glow_amber")

    # Sculpted Overhead Maglev Power & Telemetry Portal Gantries
    for py in (-14.0, 14.0):
        for sx in (-1, 1):
            b.box((sx * 6.55, py, deck_z + 4.5), (0.76, 0.96, 5.4), "city_white_cladding", bevel=0.12)
        b.box((0.0, py, deck_z + 7.1), (14.0, 1.05, 0.82), "city_white_cladding", bevel=0.16)
        b.box((0.0, py, deck_z + 7.62), (13.4, 0.82, 0.22), "city_snow_cap")
        b.box((0.0, py, deck_z + 6.62), (12.4, 0.44, 0.22), "city_glow_cyan")

    b.add_socket("track_south", (0.0, -24.0, deck_z), (0.0, 0.0, 180.0), "maglev_track")
    b.add_socket("track_north", (0.0, 24.0, deck_z), (0.0, 0.0, 0.0), "maglev_track")

    return b.build()


# ---------------------------------------------------------------------------
# 7. city_spaceport_hangar (~64 x 56 x 25 m, ~28k-42k tris)
#    Walkable Terraced Civic Spaceport Hangar with Tier-1 Equipment & ATC Tower
# ---------------------------------------------------------------------------

def build_city_spaceport_hangar(load_textures: bool = True) -> Tuple[bpy.types.Object, bpy.types.Object, dict]:
    b = CityBuilder("city_spaceport_hangar", load_textures=load_textures)

    # A. Terraced Civic Spaceport Podium + Walkable Hangar Landing Deck (z = 0.0)
    b.box((0.0, 0.0, -0.95), (68.0, 60.0, 1.90), "city_concrete_plaza", bevel=0.30, collide=True)
    b.box((0.0, 1.0, -0.04), (46.0, 44.0, 0.22), "city_hangar_deck")

    # Tier-1 Heavy Landing Pad Deck Plates (`found_landing_pad_tile`) forming approach threshold & pad anchors!
    for px in (-10.0, -2.0, 6.0):
        b.place_atomic("found_landing_pad_tile", (px + 2.0, -24.0, 0.02), scale=(1.5, 1.5, 1.0), collide=False)
        b.place_atomic("found_landing_pad_tile", (px + 2.0, 2.0, 0.02), scale=(1.5, 1.5, 1.0), collide=False)

    # Hazard stripes (`trim_band=0`) & illuminated cyan/amber landing pad border
    for sx in (-1, 1):
        b.box((sx * 16.5, 1.0, 0.09), (0.85, 30.0, 0.06), "city_trim_arch", trim_band=0, trim_u=(0.0, 0.48))
        b.box((sx * 17.7, 1.0, 0.10), (0.28, 28.0, 0.08), "city_glow_amber")
    for sy in (-1, 1):
        b.box((0.0, 1.0 + sy * 15.0, 0.09), (33.8, 0.85, 0.06), "city_trim_arch", trim_band=0, trim_u=(0.0, 0.48))
    for ay in range(-28, -11, 3):
        for sx in (-1, 1):
            b.box((sx * 10.5, float(ay), 0.12), (0.55, 1.45, 0.14), "city_glow_cyan")
            b.box((sx * 15.5, float(ay), 0.12), (0.45, 1.15, 0.14), "city_glow_amber")

    # B. Sculpted Sloped Hangar Side Walls with Exoskeleton Buttress Ribs & Tier-1 Flair
    for sx in (-1, 1):
        rot_ext = -90.0 if sx > 0 else 90.0
        # Sloped/battered hangar flank shell (wider at base than roofline — NOT a boxy shoebox!)
        side_r0 = [
            (sx * 24.5, -24.0, 0.0), (sx * 33.2, -24.0, 0.0),
            (sx * 33.2, 28.0, 0.0), (sx * 24.5, 28.0, 0.0),
        ]
        side_r1 = [
            (sx * 24.5, -24.0, 21.5), (sx * 30.2, -24.0, 21.5),
            (sx * 30.2, 28.0, 21.5), (sx * 24.5, 28.0, 21.5),
        ]
        if sx < 0:
            side_r0, side_r1 = list(reversed(side_r0)), list(reversed(side_r1))
        b.prism_loft([side_r0, side_r1], "city_white_cladding", cap_start=True, cap_end=True)
        b.add_col_box((sx * 28.5, 2.0, 10.75), (8.0, 52.0, 21.5))

        # Sculpted external sloped exoskeleton buttress fins + dark recessed louver panels
        for by in (-18.0, -8.0, 2.0, 12.0, 22.0):
            b.prism_loft(
                [
                    [(sx * 32.2, by - 1.5, 0.0), (sx * 34.8, by - 1.0, 0.0), (sx * 34.8, by + 1.0, 0.0), (sx * 32.2, by + 1.5, 0.0)],
                    [(sx * 29.8, by - 1.5, 21.8), (sx * 31.6, by - 1.0, 21.8), (sx * 31.6, by + 1.0, 21.8), (sx * 29.8, by + 1.5, 21.8)],
                ] if sx > 0 else [
                    [(sx * 32.2, by + 1.5, 0.0), (sx * 34.8, by + 1.0, 0.0), (sx * 34.8, by - 1.0, 0.0), (sx * 32.2, by - 1.5, 0.0)],
                    [(sx * 29.8, by + 1.5, 21.8), (sx * 31.6, by + 1.0, 21.8), (sx * 31.6, by - 1.0, 21.8), (sx * 29.8, by - 1.5, 21.8)],
                ],
                "city_dark_titanium", cap_start=True, cap_end=True,
            )
        # Tier-1 Exhaust Louvers & Ribbed Wall Bays mounted along exterior flanks
        for by in (-13.0, -3.0, 7.0, 17.0):
            b.place_atomic("flair_exhaust_louver", (sx * 32.0, by, 7.5), rot_deg=(0.0, 0.0, rot_ext), scale=(2.0, 1.5, 2.0), collide=False)

        # Interior dark steel structural ribs, wall floodlights & walkable maintenance catwalk
        for by in (-16.0, -6.0, 4.0, 14.0):
            b.box((sx * 24.0, by, 10.5), (1.45, 1.85, 20.5), "city_dark_titanium", bevel=0.12, collide=True)
            b.box((sx * 23.15, by, 14.5), (0.24, 1.4, 4.2), "city_glow_warm")
        b.box((sx * 22.2, 2.0, 4.2), (3.4, 42.0, 0.45), "city_slate_steel", bevel=0.06, collide=True)
        b.box((sx * 20.6, 2.0, 4.9), (0.14, 42.0, 1.05), "city_dark_titanium")

    # C. Back Wall, Glazed Control-Tower Gallery Overlook & Tier-1 Lobby Airlock
    b.box((0.0, 25.6, 10.75), (56.0, 5.2, 21.5), "city_white_cladding", bevel=0.40, collide=True)
    # Control-Tower Gallery Overlook cantilevered from back wall (z = 9..16 m)
    b.box((0.0, 21.0, 9.2), (30.5, 6.2, 1.25), "city_dark_titanium", bevel=0.22, collide=True)
    b.box((0.0, 18.1, 12.4), (28.4, 0.32, 5.2), "city_clear_glass")
    b.box((0.0, 21.0, 15.4), (31.0, 6.6, 1.15), "city_white_cladding", bevel=0.22)
    b.box((0.0, 20.5, 14.3), (24.0, 2.8, 0.34), "city_glow_cyan")
    for gx in (-10.0, -5.0, 0.0, 5.0, 10.0):
        b.box((gx, 18.0, 12.4), (0.36, 0.56, 5.2), "city_dark_titanium")
    # Tier-1 Ops Console Bank inside Control Gallery + Ground Lobby Airlock Entrance!
    b.place_atomic("int_ops_console_bank", (0.0, 20.8, 9.85), rot_deg=(0.0, 0.0, 180.0), scale=(1.2, 1.2, 1.1), collide=False)
    b.place_atomic("wall_airlock_door", (0.0, 23.0, 0.0), rot_deg=(0.0, 0.0, 180.0), scale=(1.5, 1.5, 1.4), collide=True)
    b.place_atomic("wall_lobby_entrance", (0.0, 28.2, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=(1.5, 1.2, 1.4), collide=True)

    # D. Monumental Chamfered Blast-Door Portal Frame (Y = -23.5 m; huge 38 m x 15 m OPEN bay!)
    b.box((0.0, -23.6, 18.5), (62.0, 6.4, 5.8), "city_white_cladding", bevel=0.48, collide=True)
    b.box((0.0, -26.85, 16.1), (42.0, 0.55, 0.72), "city_glow_amber")
    b.box((0.0, -26.85, 19.8), (44.0, 0.45, 1.45), "city_trim_arch", trim_band=1)
    for sx in (-1, 1):
        # Angled bevelled portal haunch piers
        b.box((sx * 24.8, -23.6, 8.2), (12.4, 6.4, 16.4), "city_white_cladding", bevel=0.48, collide=True)
        b.box((sx * 24.8, -26.85, 8.2), (8.4, 0.5, 14.0), "city_platinum_cladding", bevel=0.14)
        # Partially retracted segmented armored blast-door leaves with hazard edge strips
        b.box((sx * 19.2, -23.6, 7.6), (3.8, 1.55, 15.2), "city_dark_titanium", bevel=0.16, collide=True)
        b.box((sx * 17.35, -23.6, 7.6), (0.42, 1.68, 14.4), "city_trim_arch", trim_band=0, trim_u=(0.0, 0.48))

    # E. Sculpted Roof Deck, Tier-1 Parapet Coping, Snow Cap, Overhead Gantries & ATC Tower!
    b.box((0.0, 2.0, 21.8), (61.5, 52.5, 1.9), "city_white_cladding", bevel=0.45, collide=True)
    b.box((0.0, 2.0, 22.95), (58.0, 49.0, 0.65), "city_snow_cap", bevel=0.20)
    b.add_snow_roof("hangar_roof", (0.0, 2.0, 23.3), (58.0, 49.0))
    # Tier-1 Parapet Coping lining the front roof brow
    for px in (-20.0, -12.0, -4.0, 4.0, 12.0, 20.0):
        b.place_atomic("roof_parapet_coping", (px, -23.4, 22.6), rot_deg=(0.0, 0.0, 180.0), scale=(2.0, 1.4, 1.4), collide=False)

    # Sculpted Elevated Spaceport ATC Control Tower on roof corner + Tier-1 Radar & Exhaust Turbine!
    b.box((18.5, 15.0, 25.0), (11.5, 11.5, 5.2), "city_dark_titanium", bevel=0.35)
    b.poly_extrude_z(b.chamfer_rect(10.5, 10.5, 2.2, 18.5, 15.0), 27.6, 31.2, "city_curtain_glass_dense")
    b.poly_extrude_z(b.chamfer_rect(12.2, 12.2, 2.6, 18.5, 15.0), 31.2, 32.8, "city_white_cladding", scale_top=0.88)
    b.poly_extrude_z(b.chamfer_rect(12.3, 12.3, 2.6, 18.5, 15.0), 31.2, 31.7, "city_glow_cyan")
    b.poly_extrude_z(b.chamfer_rect(10.4, 10.4, 2.2, 18.5, 15.0), 32.8, 33.25, "city_snow_cap")
    b.place_atomic("roof_radar_mast", (18.5, 15.0, 33.2), scale=(1.5, 1.5, 1.5), collide=False)
    b.place_atomic("roof_exhaust_turbine", (-18.0, 14.0, 23.1), scale=(1.6, 1.6, 1.6), collide=False)
    b.place_atomic("roof_skylight_atrium", (0.0, 2.0, 23.1), scale=(2.6, 3.2, 1.6), collide=False)

    # Interior overhead beveled gantry trusses & warm hangar bay floodlights
    for ty in (-14.0, -4.0, 6.0, 16.0):
        b.box((0.0, ty, 19.6), (48.0, 1.5, 1.9), "city_dark_titanium", bevel=0.14)
        b.box((0.0, ty, 18.48), (34.0, 0.78, 0.28), "city_glow_warm")

    b.add_socket("ship_approach_portal", (0.0, -28.0, 0.0), (0.0, 0.0, 180.0), "hangar_portal")
    b.add_socket("passenger_lobby_rear", (0.0, 28.5, 0.0), (0.0, 0.0, 0.0), "pedestrian_portal")
    b.add_interior_bounds("hangar_bay_deck", (-21.0, -22.0, 0.0), (21.0, 21.5, 18.2))

    return b.build()


# ---------------------------------------------------------------------------
# Build All 7 Individual Tier-2 Hero City Modules + ~650 m Alpine Skyline Demo
# ---------------------------------------------------------------------------

def build_city_kit(
    load_textures: bool = True,
) -> Tuple[Dict[str, Tuple[bpy.types.Object, bpy.types.Object, dict]], bpy.types.Object, dict]:
    """Builds all 7 modular Tier-2 Hero City assemblies + assembled ~650 m skyline demo."""
    reset_atomic_cache()

    builders = {
        "city_hero_spire": build_city_hero_spire,
        "city_tower_tapered": build_city_tower_tapered,
        "city_tower_blade": build_city_tower_blade,
        "city_needle_spire": build_city_needle_spire,
        "city_plaza_dome": build_city_plaza_dome,
        "city_transit_viaduct": build_city_transit_viaduct,
        "city_spaceport_hangar": build_city_spaceport_hangar,
    }
    kit: Dict[str, Tuple[bpy.types.Object, bpy.types.Object, dict]] = {}
    for name, fn in builders.items():
        kit[name] = fn(load_textures=load_textures)

    # Assemble `city_skyline_demo` (~650 m snow-draped lakeside alpine capital composition)
    demo_col = bpy.data.collections.new("city_skyline_demo")
    bpy.context.scene.collection.children.link(demo_col)

    def place(
        asset_name: str,
        loc: Tuple[float, float, float],
        rot_z: float = 0.0,
        scale: Tuple[float, float, float] = (1.0, 1.0, 1.0),
        tag: str = "",
    ) -> bpy.types.Object:
        src_obj = kit[asset_name][0]
        inst = bpy.data.objects.new(f"demo_{asset_name}_{tag}", src_obj.data)
        inst.location = Vector(loc)
        inst.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z)), "XYZ")
        inst.scale = Vector(scale)
        demo_col.objects.link(inst)
        return inst

    # Stepped Snowy Civic Foundation Terraces, Lakeside Quay Walls & Frozen Bay Surface
    tb = CityBuilder("city_skyline_terrace", load_textures=load_textures)
    # Main upper civic snow-draped plateau (north/center)
    tb.box((0.0, 62.0, -3.5), (590.0, 355.0, 7.0), "city_snow_cap", bevel=1.5)
    # Stepped concrete & snow mid-terrace aprons overlooking frozen lake
    tb.box((-95.0, -120.0, -4.6), (350.0, 134.0, 5.2), "city_concrete_plaza", bevel=0.8)
    tb.box((-95.0, -120.0, -1.8), (344.0, 128.0, 0.65), "city_snow_cap", bevel=0.25)
    tb.box((168.0, -96.0, -4.1), (248.0, 164.0, 6.2), "city_concrete_plaza", bevel=0.8)
    tb.box((168.0, -96.0, -0.8), (242.0, 158.0, 0.65), "city_snow_cap", bevel=0.25)
    # Grand paved civic promenade linking Waterfront -> Plaza Dome -> Hero Spire
    tb.box((8.0, -45.0, -0.18), (46.0, 178.0, 0.48), "city_concrete_plaza", bevel=0.14)
    tb.box((8.0, -45.0, 0.09), (18.0, 170.0, 0.12), "city_lobby_marble")
    tb.box((10.0, -82.0, -0.22), (320.0, 24.0, 0.48), "city_concrete_plaza", bevel=0.14)
    # Illuminated streetlamp bollards along grand civic promenade
    for ly in range(-122, -8, 16):
        for sx in (-1, 1):
            px = 8.0 + sx * 13.0
            tb.cylinder((px, float(ly), 0.0), (px, float(ly), 5.4), 0.24, 0.16, 8, "city_dark_titanium")
            tb.cylinder((px, float(ly), 4.8), (px, float(ly), 5.5), 0.30, 0.30, 8, "city_glow_warm")
    # Reflective frozen alpine lake surface in foreground
    tb.box((-40.0, -255.0, -7.2), (960.0, 290.0, 1.0), "city_frozen_ice")
    # Waterfront concrete & titanium seawall quay coping with cyan harbour beacons
    tb.box((-40.0, -183.5, -4.2), (590.0, 5.5, 5.6), "city_dark_titanium", bevel=0.35)
    for lx in range(-230, 270, 20):
        tb.box((float(lx), -180.6, -1.35), (4.2, 0.72, 0.42), "city_glow_cyan")
    terrace_obj, terrace_col_obj, _ = tb.build()
    bpy.context.scene.collection.objects.unlink(terrace_obj)
    demo_col.objects.link(terrace_obj)
    bpy.data.objects.remove(terrace_col_obj, do_unlink=True)

    # 1. Central Hero Skyscraper Anchor ("Sovereign Spire")
    place("city_hero_spire", (0.0, 26.0, 0.0), rot_z=-16.0, scale=(1.0, 1.0, 1.0), tag="hero")

    # 2. Monumental Geodesic Civic Transit Dome directly fronting the Hero Spire
    place("city_plaza_dome", (22.0, -68.0, 0.0), rot_z=15.0, scale=(1.05, 1.05, 1.0), tag="central_plaza")

    # 3. Walkable Planetary Spaceport Hangars flanking the waterfront bays
    place("city_spaceport_hangar", (-130.0, -108.0, -1.5), rot_z=-26.0, scale=(1.0, 1.0, 1.0), tag="spaceport_west")
    place("city_spaceport_hangar", (176.0, -118.0, -0.5), rot_z=22.0, scale=(0.94, 0.94, 0.96), tag="spaceport_east")

    # 4. Sweeping Continuous Elevated Maglev Transit Viaduct arcing along the frozen waterfront
    viaduct_pts = [
        (-216.0, -172.0, -86.0),
        (-168.5, -168.5, -85.0),
        (-121.0, -164.0, -83.0),
        (-73.5, -158.0, -81.0),
        (-26.0, -151.0, -82.0),
        (21.5, -144.5, -84.0),
        (69.0, -140.0, -86.0),
        (116.5, -137.0, -88.0),
    ]
    for idx, (vx, vy, vrot) in enumerate(viaduct_pts):
        place("city_transit_viaduct", (vx, vy, -6.2), rot_z=vrot, scale=(1.0, 1.0, 1.0), tag=f"main_{idx}")

    # 5. Ascending Alpine Aerospace Skyline Clusters (22 varied instanced skyscrapers!)
    tower_placements = [
        # West midground & flanking cluster
        ("city_tower_blade", (-88.0, 32.0, 0.0), 14.0, (0.95, 0.95, 0.90)),
        ("city_tower_tapered", (-144.0, 12.0, 0.0), -12.0, (1.04, 1.04, 1.02)),
        ("city_needle_spire", (-166.0, 66.0, 0.0), 22.0, (1.02, 1.02, 1.04)),
        ("city_tower_blade", (-214.0, -18.0, -1.5), 42.0, (0.92, 0.92, 0.78)),
        ("city_tower_tapered", (-252.0, 50.0, 0.0), -25.0, (0.88, 0.88, 0.84)),
        ("city_tower_tapered", (-68.0, 108.0, 0.0), 30.0, (1.0, 1.0, 0.95)),
        # East midground & waterfront cluster
        ("city_tower_tapered", (84.0, 42.0, 0.0), -22.0, (0.96, 0.96, 0.96)),
        ("city_tower_blade", (136.0, 18.0, 0.0), -34.0, (1.04, 1.04, 0.96)),
        ("city_needle_spire", (132.0, -56.0, -0.5), 10.0, (1.06, 1.06, 1.05)),
        ("city_tower_blade", (204.0, -48.0, -0.5), -16.0, (1.08, 1.08, 0.94)),
        ("city_tower_tapered", (96.0, -102.0, -0.5), 18.0, (0.82, 0.82, 0.78)),
        ("city_tower_tapered", (260.0, -24.0, 0.0), 8.0, (0.92, 0.92, 0.85)),
        ("city_needle_spire", (246.0, 62.0, 0.0), 35.0, (0.95, 0.95, 0.92)),
        # Rear high-density skyline backdrop
        ("city_tower_blade", (-28.0, 150.0, 0.0), 6.0, (1.05, 1.05, 0.85)),
        ("city_tower_tapered", (52.0, 144.0, 0.0), -40.0, (1.12, 1.12, 0.92)),
        ("city_needle_spire", (118.0, 140.0, 0.0), 0.0, (0.96, 0.96, 0.96)),
        ("city_tower_blade", (194.0, 130.0, 0.0), 25.0, (1.0, 1.0, 0.88)),
        ("city_tower_tapered", (286.0, 112.0, 0.0), -18.0, (1.1, 1.1, 0.86)),
        ("city_tower_blade", (-130.0, 144.0, 0.0), -20.0, (1.0, 1.0, 0.80)),
        ("city_tower_tapered", (-218.0, 126.0, 0.0), 15.0, (0.95, 0.95, 0.76)),
        # Mid-rise flank accents (keep central plaza vista completely open!)
        ("city_tower_tapered", (-96.0, -48.0, -1.0), 12.0, (0.82, 0.82, 0.58)),
        ("city_tower_tapered", (288.0, -108.0, -0.5), -32.0, (0.82, 0.82, 0.62)),
    ]
    for i, (aname, loc, rz, sc) in enumerate(tower_placements):
        place(aname, loc, rot_z=rz, scale=sc, tag=f"t{i:02d}")

    demo_root = bpy.data.objects.new("city_skyline_demo", None)
    demo_col.objects.link(demo_root)
    for obj in list(demo_col.objects):
        if obj is not demo_root:
            obj.parent = demo_root

    demo_tris = sum(
        len(o.data.loop_triangles) if len(o.data.loop_triangles) else sum(max(1, len(p.vertices) - 2) for p in o.data.polygons)
        for o in demo_col.objects
        if o.type == "MESH"
    )
    demo_meta = {
        "name": "city_skyline_demo",
        "category": "hero_city_assembled",
        "dimensions_m": [650.0, 480.0, 260.0],
        "instance_count": len([o for o in demo_col.objects if o.type == "MESH"]),
        "triangles_instanced_total": demo_tris,
    }
    return kit, demo_root, demo_meta


def write_city_manifest(
    out_dir: str,
    kit: Dict[str, Tuple[bpy.types.Object, bpy.types.Object, dict]],
    demo_meta: dict,
) -> str:
    os.makedirs(out_dir, exist_ok=True)
    manifest = {
        "kit": "hero_city_highspire",
        "version": 2,
        "units": "meters",
        "textures_dir": "SourceAssets/generated/location_textures",
        "assets": {name: meta for name, (_, _, meta) in kit.items()},
        "assembled_demo": demo_meta,
    }
    path = os.path.join(out_dir, "city_kit.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    return path

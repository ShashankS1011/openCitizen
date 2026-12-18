"""Monumental Sci-Fi Military Citadel & Cantilevered Fleet Airbase Composer (`military_v2`).

Composes 300m+ megastructures & soaring watertight navigable interiors from the EXACT SAME 30
high-poly Nanite-tier components (`military_v2_components.py`) on SpaceGame's universal
`4.0 m x 3.6 m` / `8.0 m` / `16.0 m` snap grammar using Blender mesh instancing + object-level
biome PBR overrides:

  1. `compose_bastion_prime_citadel(scene, cache, biome)` —
     - `vesper`:  Bastion Prime — Vesper Cloud-Gorge Fleet Citadel (300m+ cantilevered flight decks
                  over cloud banks & 60m viaduct piers, cavernous illuminated central hangar trench,
                  red/cyan holographic approach lanes, twin 36m flight-control monolith towers,
                  armored skybridge, orbital railguns, towering vertical skybeams!)
     - `pelagos`: Trident Spire — Pelagos Stormy Ocean Naval Citadel (same 30 parts rising on 60m
                  viaduct piers out of choppy dark specular ocean swells under electric-cyan floodlights!)
     - `cinder`:  Obsidian Crucible — Cinder Volcanic Obsidian Dreadnought Base (same 30 parts over
                  charred volcanic caldera cliffs & glowing molten magma fissures under fiery approach rails!)
  2. `compose_cantilever_scale_scene(scene, cache, biome)` —
     Dramatic profile scale shot looking out from beneath a cantilevered hangar overhang & suspended
     overhead gantry crane across a parked 42m stealth corvette + tiny 1.8m flight-deck crew & tug,
     angled under-deck blast buttresses plunging into alpine clouds, and a patrolling corvette!
  3. `compose_navigable_hangar_interior(scene, cache, biome)` —
     Sweeping eye-level inside the soaring 12.6m-tall watertight navigable Capital Hangar Bay!
  4. `compose_warroom_control_interior(scene, cache, biome)` —
     Soaring Two-Tier Citadel War Room & Flight-Control Overlook with sweeping 16m x 7.2m canted
     panoramic windows looking right out over the misty cantilevered flight decks & skybeams!
"""

from __future__ import annotations

import math
import os
import sys
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import military_v2_components as mc  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import GRID_H, GRID_M  # noqa: E402


# ---------------------------------------------------------------------------
# Shared Component Mesh Cache (Builds each of the 30 high-poly meshes ONCE!)
# ---------------------------------------------------------------------------
class McitComponentCache:
    """Builds and caches all 30 Tier-1 military_v2 meshes for instant zero-duplication instancing."""

    def __init__(self, base_biome: str = "vesper"):
        self.base_biome = base_biome
        self.meshes: dict[str, bpy.types.Mesh] = {}
        self.tris: dict[str, int] = {}
        self.meta: dict[str, dict[str, Any]] = {}

    def get_mesh(self, name: str) -> bpy.types.Mesh:
        mesh = self.meshes.get(name)
        if mesh is not None:
            return mesh
        obj, col_obj, meta = mc.build_component(name, biome=self.base_biome)
        mesh = obj.data
        mesh.use_fake_user = True
        self.meshes[name] = mesh
        self.tris[name] = int(meta["tris"])
        self.meta[name] = meta
        for o in (obj, col_obj):
            if o is not None:
                for col in list(o.users_collection):
                    col.objects.unlink(o)
                bpy.data.objects.remove(o)
        return mesh

    @staticmethod
    def _semantic_slot(mat_name: str) -> str | None:
        for slot in mc.MCIT_SLOTS:
            if mat_name.endswith(f"_{slot}") or mat_name == slot:
                return slot
        return None

    def place(
        self,
        collection: bpy.types.Collection,
        comp_name: str,
        loc: tuple[float, float, float],
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
        biome: str = "vesper",
        interior: bool | None = None,
        label: str | None = None,
    ) -> bpy.types.Object:
        mesh = self.get_mesh(comp_name)
        obj_name = label or f"{biome}_{comp_name}"
        obj = bpy.data.objects.new(obj_name, mesh)
        obj.location = Vector(loc)
        obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
        obj.scale = Vector(scale)
        collection.objects.link(obj)

        use_int = mc.MCIT_COMPONENTS[comp_name]["interior"] if interior is None else interior
        for idx, slot_obj in enumerate(obj.material_slots):
            base_mat = mesh.materials[idx] if idx < len(mesh.materials) else None
            if base_mat is None:
                continue
            sem = self._semantic_slot(base_mat.name)
            if sem is None:
                continue
            target_mat = mc.get_mcit_material(sem, biome=biome, interior=use_int)
            slot_obj.link = "OBJECT"
            slot_obj.material = target_mat
        return obj


# ---------------------------------------------------------------------------
# High-Concept VFX Geometry: Vertical Atmospheric Skybeams & Holo Approach Lanes
# ---------------------------------------------------------------------------
def _make_skybeam_material(
    mat_name: str,
    rgb: tuple[float, float, float] = (0.72, 0.94, 1.0),
    strength: float = 9.5,
    max_alpha: float = 0.52,
) -> bpy.types.Material:
    """Soft edge-fading vertical atmospheric transponder skybeam shader (Fresnel + Z fade)."""
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1.0)
    em.inputs["Strength"].default_value = strength

    # LayerWeight.Facing squared -> soft glowing cylinder core that fades smoothly at edges!
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    inv_f = nt.nodes.new("ShaderNodeMath")
    inv_f.operation = "SUBTRACT"
    inv_f.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv_f.inputs[1])

    pow_f = nt.nodes.new("ShaderNodeMath")
    pow_f.operation = "POWER"
    pow_f.inputs[1].default_value = 2.4
    nt.links.new(inv_f.outputs[0], pow_f.inputs[0])

    # Vertical Z taper using Generated.Z so the beam melts softly into upper clouds!
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    z_fade = nt.nodes.new("ShaderNodeMapRange")
    z_fade.clamp = True
    z_fade.inputs["From Min"].default_value = 0.0
    z_fade.inputs["From Max"].default_value = 1.0
    z_fade.inputs["To Min"].default_value = 1.0
    z_fade.inputs["To Max"].default_value = 0.08
    nt.links.new(sep.outputs["Z"], z_fade.inputs["Value"])

    mul1 = nt.nodes.new("ShaderNodeMath")
    mul1.operation = "MULTIPLY"
    nt.links.new(pow_f.outputs[0], mul1.inputs[0])
    nt.links.new(z_fade.outputs["Result"], mul1.inputs[1])

    mul2 = nt.nodes.new("ShaderNodeMath")
    mul2.operation = "MULTIPLY"
    mul2.use_clamp = True
    mul2.inputs[1].default_value = max_alpha
    nt.links.new(mul1.outputs[0], mul2.inputs[0])

    nt.links.new(mul2.outputs[0], mix_sh.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def add_vertical_skybeam(
    collection: bpy.types.Collection,
    name: str,
    xy: tuple[float, float],
    z_base: float,
    height: float = 195.0,
    radius_core: float = 0.58,
    radius_halo: float = 2.35,
    biome: str = "vesper",
) -> list[bpy.types.Object]:
    """Creates a dual-shell piercing vertical white-cyan/gold atmospheric beacon skybeam."""
    b = mc.MCIT_BIOMES[biome]
    core_col = b["skybeam_color"]
    halo_col = b["cyan_color"]
    objs = []
    for suffix, r0, r1, col, strength, alpha in (
        ("Core", radius_core, radius_core * 0.65, core_col, 13.0, 0.68),
        ("Halo", radius_halo, radius_halo * 1.45, halo_col, 4.6, 0.22),
    ):
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=False, cap_tris=False, segments=20,
            radius1=r0, radius2=r1, depth=height,
            matrix=Matrix.Translation((0.0, 0.0, height * 0.5)),
        )
        mesh = bpy.data.meshes.new(f"{name}_{suffix}")
        bm.to_mesh(mesh)
        bm.free()
        mesh.shade_smooth()
        mat = _make_skybeam_material(f"MAT_Skybeam_{biome}_{suffix}", col, strength=strength, max_alpha=alpha)
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(f"{name}_{suffix}", mesh)
        obj.location = Vector((xy[0], xy[1], z_base))
        try:
            obj.visible_shadow = False
        except Exception:
            pass
        collection.objects.link(obj)
        objs.append(obj)
    return objs


def add_holographic_approach_corridor(
    collection: bpy.types.Collection,
    name: str,
    p_start: tuple[float, float, float],
    p_end: tuple[float, float, float],
    half_width: float = 11.5,
    half_height: float = 6.2,
    n_gates: int = 7,
    biome: str = "vesper",
) -> bpy.types.Object:
    """Projects a monumental Star Citizen-style glowing red & cyan holographic ship-approach corridor!"""
    v0, v1 = Vector(p_start), Vector(p_end)
    axis = v1 - v0
    u = axis.normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(u.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    rx = u.cross(ref).normalized()
    ry = rx.cross(u).normalized()

    bm = bmesh.new()

    def add_tube(a: Vector, b: Vector, r: float, mat_idx: int) -> None:
        d = b - a
        ln = d.length
        if ln < 1e-4:
            return
        mid = (a + b) * 0.5
        q = Vector((0.0, 0.0, 1.0)).rotation_difference(d.normalized())
        m = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
        res = bmesh.ops.create_cone(bm, cap_ends=False, cap_tris=False, segments=8, radius1=r, radius2=r, depth=ln, matrix=m)
        vset = set(res["verts"])
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = mat_idx

    # 4 Colossal longitudinal glowing holographic approach rails (outer red boundary rails + inner cyan glideslope rails!)
    for sx in (-1.0, 1.0):
        # Upper outer glowing RED approach rail
        a_r = v0 + rx * (sx * half_width) + ry * (half_height * 0.55)
        b_r = v1 + rx * (sx * half_width * 1.28) + ry * (half_height * 0.72)
        add_tube(a_r, b_r, 0.14, 1)
        # Lower outer glowing RED deck-edge rail
        a_rl = v0 + rx * (sx * half_width) - ry * (half_height * 0.55)
        b_rl = v1 + rx * (sx * half_width * 1.28) - ry * (half_height * 0.55)
        add_tube(a_rl, b_rl, 0.13, 1)
        # Inner glowing CYAN glideslope rail
        a_c = v0 + rx * (sx * half_width * 0.72) - ry * (half_height * 0.35)
        b_c = v1 + rx * (sx * half_width * 0.92) - ry * (half_height * 0.35)
        add_tube(a_c, b_c, 0.11, 0)

    # Sequential chamfered octagonal holographic docking hoops & approach chevron arrows!
    for i in range(n_gates):
        t = (i + 0.55) / n_gates
        c = v0.lerp(v1, t)
        sw = half_width * (1.0 + 0.28 * t)
        sh = half_height * (1.0 + 0.16 * t)
        ch = 0.28
        ring = [
            (-1.0 + ch, -0.58), (+1.0 - ch, -0.58),
            (+1.0, -0.58 + ch), (+1.0, +0.58 - ch),
            (+1.0 - ch, +0.58), (-1.0 + ch, +0.58),
            (-1.0, +0.58 - ch), (-1.0, -0.58 + ch),
        ]
        pts = [c + rx * (px * sw) + ry * (py * sh) for px, py in ring]
        for k in range(len(pts)):
            kn = (k + 1) % len(pts)
            m_i = 0 if k in (0, 4) else 1
            add_tube(pts[k], pts[kn], 0.13 if i < 2 else 0.10, m_i)
        # Center bottom glowing cyan approach chevron pointing toward hangar mouth (v0)!
        tip = c - ry * (sh * 0.62) - u * 2.4
        cl = c - ry * (sh * 0.62) + u * 1.4 - rx * (sw * 0.28)
        cr = c - ry * (sh * 0.62) + u * 1.4 + rx * (sw * 0.28)
        add_tube(cl, tip, 0.14, 0)
        add_tube(cr, tip, 0.14, 0)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.shade_smooth()
    mesh.materials.append(mc.get_mcit_material("mcit_holo_cyan", biome=biome))
    mesh.materials.append(mc.get_mcit_material("mcit_holo_red", biome=biome))
    obj = bpy.data.objects.new(name, mesh)
    try:
        obj.visible_shadow = False
    except Exception:
        pass
    collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Monumental Biome Terrain, Drifting Cloud Decks, Stormy Ocean & Volcanic Caldera
# ---------------------------------------------------------------------------
def _make_cloud_layer_material(
    mat_name: str,
    cloud_rgb: tuple[float, float, float] = (0.58, 0.68, 0.80),
    shadow_rgb: tuple[float, float, float] = (0.14, 0.20, 0.30),
    density: float = 0.66,
    scale: float = 0.014,
) -> bpy.types.Material:
    """Fast procedural drifting alpine cloud-sheet shader (noise alpha + soft scattering look)."""
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.96
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.02
    if bsdf.inputs.get("Emission Strength") is not None:
        bsdf.inputs["Emission Strength"].default_value = 0.24

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = scale
    n1.inputs["Detail"].default_value = 7.0
    n1.inputs["Roughness"].default_value = 0.62
    nt.links.new(geom.outputs["Position"], n1.inputs["Vector"])

    ramp_c = nt.nodes.new("ShaderNodeValToRGB")
    ramp_c.color_ramp.elements[0].position = 0.32
    ramp_c.color_ramp.elements[0].color = (*shadow_rgb, 1.0)
    ramp_c.color_ramp.elements[1].position = 0.72
    ramp_c.color_ramp.elements[1].color = (*cloud_rgb, 1.0)
    nt.links.new(n1.outputs["Fac"], ramp_c.inputs["Fac"])
    nt.links.new(ramp_c.outputs["Color"], bsdf.inputs["Base Color"])
    if bsdf.inputs.get("Emission Color") is not None:
        nt.links.new(ramp_c.outputs["Color"], bsdf.inputs["Emission Color"])

    alpha_map = nt.nodes.new("ShaderNodeMapRange")
    alpha_map.clamp = True
    alpha_map.interpolation_type = "SMOOTHSTEP"
    alpha_map.inputs["From Min"].default_value = 0.36
    alpha_map.inputs["From Max"].default_value = 0.68
    alpha_map.inputs["To Min"].default_value = 0.0
    alpha_map.inputs["To Max"].default_value = density
    nt.links.new(n1.outputs["Fac"], alpha_map.inputs["Value"])

    nt.links.new(alpha_map.outputs["Result"], mix_sh.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_ocean_material(mat_name: str = "MAT_PelagosStormOcean") -> bpy.types.Material:
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.015, 0.045, 0.075, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.14
    bsdf.inputs["IOR"].default_value = 1.333
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.72
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.45
        bsdf.inputs["Coat Roughness"].default_value = 0.06

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n_swell = nt.nodes.new("ShaderNodeTexNoise")
    n_swell.inputs["Scale"].default_value = 0.045
    n_swell.inputs["Detail"].default_value = 8.0
    n_swell.inputs["Roughness"].default_value = 0.64
    nt.links.new(geom.outputs["Position"], n_swell.inputs["Vector"])

    n_chop = nt.nodes.new("ShaderNodeTexNoise")
    n_chop.inputs["Scale"].default_value = 0.32
    n_chop.inputs["Detail"].default_value = 6.0
    n_chop.inputs["Roughness"].default_value = 0.70
    nt.links.new(geom.outputs["Position"], n_chop.inputs["Vector"])

    mix_h = nt.nodes.new("ShaderNodeMix")
    mix_h.data_type = "FLOAT"
    mix_h.inputs[0].default_value = 0.35
    nt.links.new(n_swell.outputs["Fac"], mix_h.inputs[2])
    nt.links.new(n_chop.outputs["Fac"], mix_h.inputs[3])

    # Whitecap foam highlights on high wave crests
    foam = nt.nodes.new("ShaderNodeMapRange")
    foam.clamp = True
    foam.interpolation_type = "SMOOTHSTEP"
    foam.inputs["From Min"].default_value = 0.66
    foam.inputs["From Max"].default_value = 0.80
    nt.links.new(mix_h.outputs[0], foam.inputs["Value"])

    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    col_mix.inputs[6].default_value = (0.012, 0.038, 0.068, 1.0)
    col_mix.inputs[7].default_value = (0.52, 0.66, 0.76, 1.0)
    nt.links.new(foam.outputs["Result"], col_mix.inputs[0])
    nt.links.new(col_mix.outputs[2], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.85
    bump.inputs["Distance"].default_value = 0.95
    nt.links.new(mix_h.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_magma_floor_material(mat_name: str = "MAT_CinderMagmaChasm") -> bpy.types.Material:
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.025, 0.020, 0.022, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.88

    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # Organic multi-octave noise distortion breaks up geometric Voronoi into jagged volcanic lava fissures!
    n_warp = nt.nodes.new("ShaderNodeTexNoise")
    n_warp.inputs["Scale"].default_value = 0.028
    n_warp.inputs["Detail"].default_value = 8.0
    n_warp.inputs["Roughness"].default_value = 0.68
    nt.links.new(geom.outputs["Position"], n_warp.inputs["Vector"])

    vec_mix = nt.nodes.new("ShaderNodeMix")
    vec_mix.data_type = "VECTOR"
    vec_mix.inputs[0].default_value = 0.42
    nt.links.new(geom.outputs["Position"], vec_mix.inputs[4])
    vec_scale = nt.nodes.new("ShaderNodeVectorMath")
    vec_scale.operation = "SCALE"
    vec_scale.inputs["Scale"].default_value = 65.0
    nt.links.new(n_warp.outputs["Color"], vec_scale.inputs[0])
    nt.links.new(vec_scale.outputs["Vector"], vec_mix.inputs[5])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 0.022
    nt.links.new(vec_mix.outputs[1], vor.inputs["Vector"])

    # Macro river mask so only meandering fissures & pools glow hot, surrounded by vast dark obsidian crust!
    n_river = nt.nodes.new("ShaderNodeTexNoise")
    n_river.inputs["Scale"].default_value = 0.011
    n_river.inputs["Detail"].default_value = 6.0
    n_river.inputs["Roughness"].default_value = 0.62
    nt.links.new(geom.outputs["Position"], n_river.inputs["Vector"])

    river_mask = nt.nodes.new("ShaderNodeMapRange")
    river_mask.clamp = True
    river_mask.interpolation_type = "SMOOTHSTEP"
    river_mask.inputs["From Min"].default_value = 0.36
    river_mask.inputs["From Max"].default_value = 0.72
    nt.links.new(n_river.outputs["Fac"], river_mask.inputs["Value"])

    crack = nt.nodes.new("ShaderNodeMapRange")
    crack.clamp = True
    crack.interpolation_type = "SMOOTHSTEP"
    crack.inputs["From Min"].default_value = 0.0
    crack.inputs["From Max"].default_value = 0.085
    crack.inputs["To Min"].default_value = 1.0
    crack.inputs["To Max"].default_value = 0.0
    nt.links.new(vor.outputs["Distance"], crack.inputs["Value"])

    # Combine winding fissures + selective broader glowing lava channels
    fissure_hot = nt.nodes.new("ShaderNodeMath")
    fissure_hot.operation = "MULTIPLY"
    nt.links.new(crack.outputs["Result"], fissure_hot.inputs[0])
    nt.links.new(river_mask.outputs["Result"], fissure_hot.inputs[1])

    em_col = nt.nodes.new("ShaderNodeMix")
    em_col.data_type = "RGBA"
    em_col.inputs[6].default_value = (0.88, 0.12, 0.01, 1.0)
    em_col.inputs[7].default_value = (1.00, 0.58, 0.08, 1.0)
    nt.links.new(crack.outputs["Result"], em_col.inputs[0])

    if bsdf.inputs.get("Emission Color") is not None:
        nt.links.new(em_col.outputs[2], bsdf.inputs["Emission Color"])
    if bsdf.inputs.get("Emission Strength") is not None:
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = 14.0
        nt.links.new(fissure_hot.outputs[0], mul.inputs[0])
        nt.links.new(mul.outputs[0], bsdf.inputs["Emission Strength"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_gorge_cliff_mass(
    collection: bpy.types.Collection,
    name: str,
    biome: str = "vesper",
    x_span: float = 680.0,
    y_span: float = 620.0,
    z_floor: float = -62.0,
    nx: int = 92,
    ny: int = 84,
) -> bpy.types.Object:
    """Builds dramatic jagged alpine/volcanic mountain ridges framing a wide open stormy sky horizon!"""
    bm = bmesh.new()
    xs = np.linspace(-x_span * 0.5, x_span * 0.5, nx)
    ys = np.linspace(-y_span * 0.40, y_span * 0.60, ny)

    grid_verts = []
    for j, y in enumerate(ys):
        row = []
        for i, x in enumerate(xs):
            # Sculpt realistic flanking mountain ridges with an OPEN dramatic alpine valley pass
            # so 45% of the upper frame reveals stormy twilight sky & towering skybeams!
            gorge_side = max(0.0, (abs(x) - 122.0) / 115.0)
            rear_range = max(0.0, (y - 98.0) / 145.0)
            # Central mountain saddle dips cleanly behind the Citadel Command Spire so the sky silhouette pops!
            pass_dip = 1.0 - 0.55 * math.exp(-((x - 10.0) / 95.0) ** 2)

            # Multi-scale angular ridge crags
            r1 = abs(math.sin(x * 0.022 + y * 0.015) * math.cos(x * 0.013 - y * 0.024))
            r2 = abs(math.sin(x * 0.058 - y * 0.048) * 0.55 + math.cos(x * 0.044 + y * 0.066) * 0.45)
            ridge = ((1.0 - r1) ** 1.4) * 52.0 + r2 * 18.0

            h_side = (min(gorge_side, 1.35) ** 1.25) * (66.0 + ridge)
            h_rear = (min(rear_range, 1.30) ** 1.20) * (58.0 + ridge) * pass_dip
            z = z_floor + max(h_side, h_rear)

            # Sculpt sturdy fortress cliff shelf anchoring the rear garrison monoliths (Y = 48..100, Z ~ -2.0)
            if y > 36.0 and y < 125.0 and abs(x) < 92.0:
                shelf_y = min(1.0, (y - 36.0) / 26.0) * max(0.0, 1.0 - max(0.0, y - 92.0) / 38.0)
                shelf_x = max(0.0, 1.0 - (abs(x) / 94.0) ** 2)
                z = max(z, z_floor + shelf_y * shelf_x * (abs(z_floor) - 1.6))

            # Carve open misty chasm directly beneath the cantilevered flight decks (Y < 32, |X| < 115)
            if y < 32.0 and abs(x) < 116.0:
                z = min(z, z_floor + 3.5 * r2)
            # Keep central hangar canyon completely unobstructed
            if abs(x) < 22.0 and y < 78.0:
                z = min(z, -2.5)

            row.append(bm.verts.new(Vector((float(x), float(y), float(z)))))
        grid_verts.append(row)

    for j in range(ny - 1):
        for i in range(nx - 1):
            try:
                bm.faces.new([grid_verts[j][i], grid_verts[j][i + 1], grid_verts[j + 1][i + 1], grid_verts[j + 1][i]])
            except ValueError:
                pass
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.shade_smooth()

    if biome == "cinder":
        mat = pbr.get_layered_material(
            "MAT_CinderCalderaRock", "cliff_rock",
            tint=(0.14, 0.12, 0.13), climate="volcanic", climate_amount=0.58,
            wealth=0.25, wear=0.75, uv_scale=0.14, triplanar=True, bump_strength=1.35,
        )
    elif biome == "pelagos":
        mat = pbr.get_layered_material(
            "MAT_PelagosSeaRock", "cliff_rock",
            tint=(0.20, 0.25, 0.30), climate="temperate", climate_amount=0.35,
            wealth=0.30, wear=0.70, uv_scale=0.14, triplanar=True, rough_bias=-0.18, bump_strength=1.25,
        )
    else:
        mat = pbr.get_layered_material(
            "MAT_VesperAlpineCliff", "cliff_rock",
            tint=(0.22, 0.27, 0.34), climate="arctic", climate_amount=0.38,
            wealth=0.45, wear=0.55, uv_scale=0.18, triplanar=True, bump_strength=1.35,
        )
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    return obj


def _add_cloud_sheets(collection: bpy.types.Collection, biome: str = "vesper", z_levels: tuple[float, ...] = (-18.0, -32.0, -46.0)) -> list[bpy.types.Object]:
    objs = []
    for idx, zl in enumerate(z_levels):
        bm = bmesh.new()
        nx, ny = 28, 24
        xs = np.linspace(-340.0, 340.0, nx)
        ys = np.linspace(-300.0, 260.0, ny)
        grid = []
        for j, y in enumerate(ys):
            row = []
            for i, x in enumerate(xs):
                dz = 3.8 * math.sin(x * 0.018 + idx * 1.4) * math.cos(y * 0.022 - idx * 0.9)
                row.append(bm.verts.new(Vector((float(x), float(y), zl + dz))))
            grid.append(row)
        for j in range(ny - 1):
            for i in range(nx - 1):
                bm.faces.new([grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]])
        mesh = bpy.data.meshes.new(f"CloudDeck_{biome}_{idx}")
        bm.to_mesh(mesh)
        bm.free()
        mesh.shade_smooth()
        if biome == "cinder":
            mat = _make_cloud_layer_material(
                f"MAT_Cloud_{biome}_{idx}",
                cloud_rgb=(0.46, 0.24, 0.14), shadow_rgb=(0.08, 0.05, 0.05),
                density=0.48 - idx * 0.06, scale=0.012 + idx * 0.004,
            )
        elif biome == "pelagos":
            mat = _make_cloud_layer_material(
                f"MAT_Cloud_{biome}_{idx}",
                cloud_rgb=(0.36, 0.48, 0.60), shadow_rgb=(0.08, 0.14, 0.22),
                density=0.38 - idx * 0.05, scale=0.016 + idx * 0.004,
            )
        else:
            mat = _make_cloud_layer_material(
                f"MAT_Cloud_{biome}_{idx}",
                cloud_rgb=(0.62, 0.72, 0.84), shadow_rgb=(0.14, 0.20, 0.30),
                density=0.58 - idx * 0.08, scale=0.013 + idx * 0.004,
            )
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(f"CloudDeck_{biome}_{idx}", mesh)
        try:
            obj.visible_shadow = False
        except Exception:
            pass
        collection.objects.link(obj)
        objs.append(obj)
    return objs


def _add_biome_abyss_floor(collection: bpy.types.Collection, biome: str) -> None:
    if biome == "pelagos":
        bm = bmesh.new()
        nx, ny = 60, 60
        xs = np.linspace(-550.0, 550.0, nx)
        ys = np.linspace(-520.0, 520.0, ny)
        grid = []
        for y in ys:
            row = []
            for x in xs:
                wave = 1.65 * math.sin(x * 0.042 + y * 0.028) + 0.85 * math.cos(x * 0.095 - y * 0.072)
                row.append(bm.verts.new(Vector((float(x), float(y), -38.0 + wave))))
            grid.append(row)
        for j in range(ny - 1):
            for i in range(nx - 1):
                bm.faces.new([grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]])
        mesh = bpy.data.meshes.new("PelagosStormOcean")
        bm.to_mesh(mesh)
        bm.free()
        mesh.shade_smooth()
        mesh.materials.append(_make_ocean_material())
        obj = bpy.data.objects.new("PelagosStormOcean", mesh)
        collection.objects.link(obj)
        # Subtle low storm sea-spray mist just above waves
        _add_cloud_sheets(collection, biome="pelagos", z_levels=(-30.0,))
    elif biome == "cinder":
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=24, y_segments=24, size=480.0, matrix=Matrix.Translation((0.0, 0.0, -54.0)))
        mesh = bpy.data.meshes.new("CinderMagmaFloor")
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(_make_magma_floor_material())
        obj = bpy.data.objects.new("CinderMagmaFloor", mesh)
        collection.objects.link(obj)
        _build_gorge_cliff_mass(collection, "CinderCalderaCliffs", biome="cinder", z_floor=-58.0)
        _add_cloud_sheets(collection, biome="cinder", z_levels=(-26.0, -40.0))
    else:
        _build_gorge_cliff_mass(collection, "VesperAlpineGorge", biome="vesper", z_floor=-62.0)
        _add_cloud_sheets(collection, biome="vesper", z_levels=(-18.0, -32.0, -46.0))


# ===========================================================================
# SCENE 1: BASTION PRIME — 300M+ FLEET CITADEL (Vesper / Pelagos / Cinder)
# ===========================================================================
def compose_bastion_prime_citadel(
    scene: bpy.types.Scene,
    cache: McitComponentCache,
    biome: str = "vesper",
    include_environment: bool = True,
) -> tuple[bpy.types.Collection, dict[str, Any]]:
    col = bpy.data.collections.new(f"BastionPrime_{biome}")
    scene.collection.children.link(col)
    placed = 0
    total_tris = 0

    def put(cname: str, loc, rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0)):
        nonlocal placed, total_tris
        cache.place(col, cname, loc, rot_deg=rot, scale=scale, biome=biome)
        placed += 1
        total_tris += cache.tris[cname]

    # --- 1. Central Cavernous Illuminated Capital-Ship Hangar Trench (X = 0, Y = +16..+58, Z = 0) ---
    for hy in (16.0, 26.4, 36.8, 47.2):
        put("mcit_hangar_trench_arch_24m", (0.0, hy, 0.0))
    # Suspended overhead gantry crane trusses inside the illuminated hangar mouth!
    put("mcit_overhead_gantry_boom", (0.0, 13.5, 11.4))
    put("mcit_overhead_gantry_boom", (0.0, 28.0, 11.4))
    # Rear armored bunker wall sealing the hangar trench back (glowing cyan recessed bay)
    put("mcit_garrison_block_16m", (-8.0, 62.0, 0.0))
    put("mcit_garrison_block_16m", (+8.0, 62.0, 0.0))

    # --- 2. Colossal Cantilevered Flight-Deck Arms Jutting Over the Cloud Gorge / Ocean ---
    # Central Forward Approach Deck Spine (Y = -48..+48, X = -16, 0, +16)
    for dy in (-48.0, -32.0, -16.0, 0.0, 16.0, 32.0, 48.0):
        put("mcit_cantilever_flight_deck_16m", (0.0, dy, 0.0))
    for dy in (-32.0, -16.0, 0.0, 16.0):
        put("mcit_cantilever_flight_deck_16m", (-16.0, dy, 0.0))
        put("mcit_cantilever_flight_deck_16m", (+16.0, dy, 0.0))
    # Hero Forward Capital Landing Pad (PAD 01)
    put("mcit_capital_pad_24m", (0.0, -40.0, 0.06))

    # Port (-X) & Starboard (+X) Colossal Cantilevered Wing Decks (X = +-32..+-88, Y = -36..+28)
    for sx in (-1.0, 1.0):
        for gx in (32.0, 48.0, 64.0, 80.0):
            for gy in (-24.0, -8.0, 8.0, 24.0):
                put("mcit_cantilever_flight_deck_16m", (sx * gx, gy, 0.0), rot=(0.0, 0.0, 90.0 if sx > 0 else -90.0))
        # Outer cantilevered wingtip spur piers (X = +-96)
        put("mcit_cantilever_flight_deck_16m", (sx * 96.0, -8.0, 0.0), rot=(0.0, 0.0, 90.0 if sx > 0 else -90.0))
        put("mcit_cantilever_flight_deck_16m", (sx * 96.0, +8.0, 0.0), rot=(0.0, 0.0, 90.0 if sx > 0 else -90.0))

        # Twin 24m Capital Fleet Landing Pads per Wing!
        put("mcit_capital_pad_24m", (sx * 56.0, -22.0, 0.06))
        put("mcit_capital_pad_24m", (sx * 56.0, +10.0, 0.06))
        # Heavy jet-blast deflectors framing the capital pads
        put("mcit_blast_deflector_16m", (sx * 56.0, +24.5, 0.0), rot=(0.0, 0.0, 0.0))
        put("mcit_blast_deflector_16m", (sx * 76.0, -22.0, 0.0), rot=(0.0, 0.0, -90.0 * sx))
        # Apron floodlight masts illuminating the dark wet decks
        for fx, fy, fyaw in ((24.0, -34.0, -25.0), (42.0, -34.0, 15.0), (74.0, -8.0, 75.0), (38.0, 22.0, 155.0)):
            put("mcit_deck_flood_pylon", (sx * fx, fy, 0.0), rot=(0.0, 0.0, sx * fyaw))
        # Dramatic cantilevered Approach Holo-Pylon arms jutting off the southern deck cliffs!
        put("mcit_approach_holo_pylon", (sx * 14.5, -52.0, 0.0))
        put("mcit_approach_holo_pylon", (sx * 44.0, -34.0, 0.0))
        put("mcit_approach_holo_pylon", (sx * 68.0, -34.0, 0.0))

    # --- 3. Colossal 60m Viaduct Piers Descending into Clouds / Ocean / Magma ---
    pier_coords = [
        (0.0, -48.0), (0.0, -16.0),
        (-32.0, -24.0), (+32.0, -24.0),
        (-56.0, -24.0), (+56.0, -24.0),
        (-84.0, -16.0), (+84.0, -16.0),
        (-56.0, +16.0), (+56.0, +16.0),
        (-84.0, +16.0), (+84.0, +16.0),
        (-28.0, +16.0), (+28.0, +16.0),
    ]
    for px, py in pier_coords:
        put("mcit_viaduct_pier_60m", (px, py, -2.0))

    # --- 4. Brutalist Citadel Fortress Superstructure, Twin Flight-Control Monoliths & Skybridge ---
    # Flanking lower terraced Garrison Monoliths (Z = 0 .. 14.4)
    for sx in (-1.0, 1.0):
        for gx, gy in ((26.0, 36.0), (42.0, 36.0), (58.0, 42.0), (74.0, 42.0), (26.0, 52.0), (42.0, 52.0)):
            put("mcit_garrison_block_16m", (sx * gx, gy, 0.0))
        # Second-tier citadel bastion blocks (Z = 14.4 .. 28.8)
        put("mcit_garrison_block_16m", (sx * 40.0, 56.0, 14.4))
        put("mcit_garrison_block_16m", (sx * 24.0, 68.0, 14.4))
        # Iconic TWIN 36m Sloped Stealth Flight-Control Monolith Towers flanking the hangar trench!
        put("mcit_control_monolith_tower", (sx * 28.0, 36.0, 14.4), rot=(0.0, 0.0, -10.0 * sx))
        # Heavy Fleet-Fuel & Deuterium Reactor Silo Clusters on engineering terraces
        put("mcit_fuel_reactor_silo_12m", (sx * 58.0, 44.0, 14.4))
        put("mcit_fuel_reactor_silo_12m", (sx * 88.0, 22.0, 0.0))
        # Colossal Orbital-Defense Railgun Batteries on elevated bastion flanks!
        put("mcit_orbital_railgun_battery", (sx * 74.0, 42.0, 14.4), rot=(0.0, 0.0, -18.0 * sx))
        put("mcit_orbital_railgun_battery", (sx * 40.0, 56.0, 28.8), rot=(0.0, 0.0, -8.0 * sx))

    # Enclosed Faceted Armored Transit Skybridge spanning HIGH between the Twin Control Towers!
    for sbx in (-16.0, 0.0, +16.0):
        put("mcit_armored_skybridge_16m", (sbx, 36.0, 27.5))

    # Rear Upper Citadel Command Keep & Towering Central Spire (Z = 0 .. +72m!)
    put("mcit_garrison_block_16m", (0.0, 74.0, 0.0))
    put("mcit_garrison_block_16m", (0.0, 74.0, 14.4))
    put("mcit_garrison_block_16m", (-16.0, 74.0, 14.4))
    put("mcit_garrison_block_16m", (+16.0, 74.0, 14.4))
    put("mcit_control_monolith_tower", (0.0, 74.0, 28.8), scale=(1.18, 1.18, 1.25))

    # --- 5. Four Towering Atmospheric Skybeam Beacon Towers + 185m Vertical Skybeams! ---
    skybeam_sites = [
        (-96.0, -8.0, 0.0),
        (+96.0, -8.0, 0.0),
        (-54.0, 62.0, 14.4),
        (+54.0, 62.0, 14.4),
    ]
    for idx, (bx, by, bz) in enumerate(skybeam_sites):
        put("mcit_skybeam_beacon_tower", (bx, by, bz))
        add_vertical_skybeam(col, f"Skybeam_{biome}_{idx}", (bx, by), bz + 26.5, height=185.0, biome=biome)

    # --- 6. Docked & Approaching 42m Stealth Corvettes + 1.8m Deck Crew & Tugs ---
    # Corvette #1 emerging from illuminated Central Hangar Trench!
    put("mcit_corvette_docked_prop", (0.0, 12.0, 0.0), rot=(0.0, 0.0, 0.0))
    # Corvette #2 parked on Port Cantilever Capital Pad 01
    put("mcit_corvette_docked_prop", (-56.0, -20.0, 0.06), rot=(0.0, 0.0, 22.0))
    # Corvette #3 parked on Starboard Cantilever Capital Pad 02
    put("mcit_corvette_docked_prop", (+56.0, +10.0, 0.06), rot=(0.0, 0.0, -18.0))
    # Corvette #4 banking gracefully INBOUND along the central red & cyan holographic approach lane!
    put("mcit_corvette_docked_prop", (-4.0, -84.0, 22.0), rot=(-7.0, 14.0, 176.0))
    # Flight-deck tow tugs, ordnance carts & 1.8m armored deck-crew silhouettes
    put("mcit_deck_tractor_and_crew", (-42.0, -28.0, 0.06), rot=(0.0, 0.0, 35.0))
    put("mcit_deck_tractor_and_crew", (+12.0, -34.0, 0.06), rot=(0.0, 0.0, -25.0))
    put("mcit_deck_tractor_and_crew", (+42.0, +2.0, 0.06), rot=(0.0, 0.0, 110.0))

    # --- 7. Monumental Glowing Red & Cyan Holographic Ship-Approach Corridors ---
    add_holographic_approach_corridor(
        col, f"HoloApproach_Main_{biome}",
        p_start=(0.0, 10.0, 9.5), p_end=(0.0, -142.0, 18.5),
        half_width=13.5, half_height=7.2, n_gates=8, biome=biome,
    )
    add_holographic_approach_corridor(
        col, f"HoloApproach_Port_{biome}",
        p_start=(-56.0, -30.0, 6.5), p_end=(-72.0, -118.0, 15.0),
        half_width=9.2, half_height=4.8, n_gates=5, biome=biome,
    )
    add_holographic_approach_corridor(
        col, f"HoloApproach_Stbd_{biome}",
        p_start=(+56.0, -30.0, 6.5), p_end=(+72.0, -118.0, 15.0),
        half_width=9.2, half_height=4.8, n_gates=5, biome=biome,
    )

    if include_environment:
        _add_biome_abyss_floor(col, biome)

    return col, {"scene": f"bastion_prime_{biome}", "instances": placed, "instanced_tris": total_tris}


# ===========================================================================
# SCENE 2: DRAMATIC CANTILEVERED FLIGHT-DECK PROFILE SCALE SHOT (Render 3)
# ===========================================================================
def compose_cantilever_scale_scene(
    scene: bpy.types.Scene,
    cache: McitComponentCache,
    biome: str = "vesper",
) -> tuple[bpy.types.Collection, dict[str, Any]]:
    """Composes an awe-inspiring profile scale shot beneath a cantilevered hangar ceiling & overhead gantry crane!"""
    col = bpy.data.collections.new(f"CantileverScale_{biome}")
    scene.collection.children.link(col)
    placed = 0
    total_tris = 0

    def put(cname: str, loc, rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0)):
        nonlocal placed, total_tris
        cache.place(col, cname, loc, rot_deg=rot, scale=scale, biome=biome)
        placed += 1
        total_tris += cache.tris[cname]

    # --- 1. Main Open Cantilevered Flight Deck Promontory (X = -24..+56, Y = -24..+24, Z = 0) ---
    for gx in (-16.0, 0.0, 16.0, 32.0, 48.0):
        for gy in (-16.0, 0.0, 16.0):
            put("mcit_cantilever_flight_deck_16m", (gx, gy, 0.0), rot=(0.0, 0.0, -90.0))
    # Hero 24m Sci-Fi Capital Landing Pad where the 42m Corvette sits
    put("mcit_capital_pad_24m", (22.0, 6.0, 0.05))
    # Colossal 60m viaduct piers plunging down into mist beneath the cantilevered promontory
    for px, py in ((-8.0, -12.0), (16.0, -14.0), (42.0, -14.0), (16.0, 18.0), (42.0, 18.0)):
        put("mcit_viaduct_pier_60m", (px, py, -2.0))

    # --- 2. Overhanging Upper Cantilevered Hangar Roof & Suspended Overhead Gantry Cranes! ---
    # Left citadel fortress wall anchoring the overhang (X = -26, Y = -24..+24)
    for gy in (-16.0, 0.0, 16.0):
        put("mcit_garrison_block_16m", (-28.0, gy, 0.0))
        put("mcit_garrison_block_16m", (-28.0, gy, 14.4))
    put("mcit_hangar_trench_arch_24m", (-18.0, 4.0, 0.0), rot=(0.0, 0.0, 90.0))
    # Massive sleek cantilevered upper hangar soffit framing the top edge WITHOUT blocking the lattice gantry cranes!
    bm_roof = bmesh.new()
    bmesh.ops.create_cube(bm_roof, size=1.0, matrix=Matrix.Translation((-4.0, 0.0, 17.8)) @ Matrix.Diagonal((36.0, 48.0, 1.8, 1.0)))
    m_roof = bpy.data.meshes.new("ScaleCantileverSoffit")
    bm_roof.to_mesh(m_roof)
    bm_roof.free()
    m_roof.materials.append(mc.get_mcit_material("mcit_armor_dark", biome=biome))
    col.objects.link(bpy.data.objects.new("ScaleCantileverSoffit", m_roof))
    # Twin colossal suspended lattice-truss overhead gantry crane booms hanging cleanly across the upper frame!
    put("mcit_overhead_gantry_boom", (4.5, -2.0, 16.8), rot=(0.0, 0.0, 90.0))
    put("mcit_overhead_gantry_boom", (13.5, 10.0, 16.8), rot=(0.0, 0.0, 90.0))

    # --- 2b. Adjacent Cantilevered High Wing across the gorge edge showing dramatic angled under-deck buttresses! ---
    for gx in (56.0, 72.0):
        put("mcit_cantilever_flight_deck_16m", (gx, 52.0, 10.5), rot=(0.0, 0.0, 0.0))
    put("mcit_viaduct_pier_60m", (64.0, 56.0, 8.5))
    put("mcit_viaduct_pier_60m", (92.0, 74.0, -4.0))
    put("mcit_cantilever_flight_deck_16m", (92.0, 74.0, -2.0), rot=(0.0, 0.0, -35.0))

    # --- 3. Hero Parked 42m Stealth Corvette + Tiny 1.8m Deck Crew & Tug Scale Contrast! ---
    # Corvette parked in dramatic 3/4 profile across the cantilevered pad!
    put("mcit_corvette_docked_prop", (24.0, 8.0, 0.06), rot=(0.0, 0.0, -68.0))
    # Immediate foreground/midground tiny 1.8m crew, tug & ordnance cart on wet deck!
    put("mcit_deck_tractor_and_crew", (2.5, -2.5, 0.05), rot=(0.0, 0.0, -32.0))
    put("mcit_deck_tractor_and_crew", (11.5, -8.5, 0.05), rot=(0.0, 0.0, 48.0))
    # Heavy jet-blast deflector & apron floodlight pylons framing the deck
    put("mcit_blast_deflector_16m", (34.0, 21.5, 0.0), rot=(0.0, 0.0, 10.0))
    put("mcit_deck_flood_pylon", (6.0, 19.5, 0.0), rot=(0.0, 0.0, 165.0))
    put("mcit_deck_flood_pylon", (44.0, 18.0, 0.0), rot=(0.0, 0.0, -145.0))
    put("mcit_deck_flood_pylon", (46.0, -15.0, 0.0), rot=(0.0, 0.0, -35.0))
    # Cantilevered approach holo-pylons & glowing red/cyan approach rails jutting into the alpine gorge!
    put("mcit_approach_holo_pylon", (55.0, -10.0, 0.0), rot=(0.0, 0.0, 90.0))
    put("mcit_approach_holo_pylon", (55.0, +14.0, 0.0), rot=(0.0, 0.0, 90.0))
    add_holographic_approach_corridor(
        col, "HoloScale_Approach",
        p_start=(54.0, 4.0, 6.5), p_end=(165.0, 22.0, 16.0),
        half_width=11.0, half_height=5.5, n_gates=6, biome=biome,
    )

    # --- 4. Distant Across-the-Gorge Second Citadel Wing, Patrolling Corvette & Towering Skybeams! ---
    # Patrolling stealth corvette soaring through the misty chasm in the mid-distance!
    put("mcit_corvette_docked_prop", (94.0, 38.0, 21.0), rot=(-5.0, -18.0, 128.0))
    # Distant opposing cliffside citadel spire & orbital railgun battery across the cloud gorge
    for gx, gy in ((118.0, 98.0), (134.0, 98.0), (126.0, 114.0)):
        put("mcit_garrison_block_16m", (gx, gy, -4.0))
    put("mcit_control_monolith_tower", (126.0, 106.0, 10.4), rot=(0.0, 0.0, 42.0))
    put("mcit_orbital_railgun_battery", (144.0, 94.0, 10.4), rot=(0.0, 0.0, 60.0))
    put("mcit_skybeam_beacon_tower", (102.0, 88.0, -4.0))
    add_vertical_skybeam(col, "ScaleSkybeam_Far1", (102.0, 88.0), 22.5, height=180.0, biome=biome)
    put("mcit_skybeam_beacon_tower", (156.0, 122.0, 10.4))
    add_vertical_skybeam(col, "ScaleSkybeam_Far2", (156.0, 122.0), 36.9, height=180.0, biome=biome)

    # Dramatic alpine gorge cliffs & layered drifting cloud sheets beneath the cantilevered flight deck!
    _build_gorge_cliff_mass(col, "ScaleAlpineCliffs", biome=biome, x_span=560.0, y_span=520.0, z_floor=-58.0)
    # Shift cliff mass slightly so cliffs frame the far background (+X, +Y) cleanly
    cliff_obj = bpy.data.objects.get("ScaleAlpineCliffs")
    if cliff_obj is not None:
        cliff_obj.location = Vector((85.0, 95.0, -6.0))
    _add_cloud_sheets(col, biome=biome, z_levels=(-16.0, -30.0, -44.0))

    return col, {"scene": "cantilever_scale_shot", "instances": placed, "instanced_tris": total_tris}


# ===========================================================================
# SCENE 3: SOARING 12.6M-TALL NAVIGABLE CAPITAL HANGAR INTERIOR (Render 4)
# ===========================================================================
def compose_navigable_hangar_interior(
    scene: bpy.types.Scene,
    cache: McitComponentCache,
    biome: str = "vesper",
) -> tuple[bpy.types.Collection, dict[str, Any]]:
    """Composes a sweeping 16m x 44m x 12.6m watertight navigable Capital Hangar Bay interior."""
    col = bpy.data.collections.new(f"NavigableHangar_{biome}")
    scene.collection.children.link(col)
    placed = 0
    total_tris = 0

    def put(cname: str, loc, rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), interior=None):
        nonlocal placed, total_tris
        cache.place(col, cname, loc, rot_deg=rot, scale=scale, biome=biome, interior=interior)
        placed += 1
        total_tris += cache.tris[cname]

    # --- 1. Watertight Satin-Reflective Armored Hangar Deck Floor (X = -8..+8, Y = -8..+36) ---
    for gx in (-6.0, -2.0, 2.0, 6.0):
        for gy in range(-6, 38, 4):
            put("mcit_int_deck_floor_4m", (gx, float(gy), 0.0))

    # --- 2. Soaring 12.6m Angled Vaulted Interior Hangar Truss Ribs (11 bays, Y = -6..+34) ---
    for gy in range(-6, 38, 4):
        put("mcit_int_hangar_rib_16m", (0.0, float(gy), 0.0))
    # Suspended overhead gantry crane trusses inside the vaulted bay!
    put("mcit_overhead_gantry_boom", (0.0, 12.0, 10.6), scale=(0.52, 1.0, 0.78), interior=True)
    put("mcit_overhead_gantry_boom", (0.0, 26.0, 10.6), scale=(0.52, 1.0, 0.78), interior=True)

    # --- 3. Left & Right Two-Storey Armored Hangar Bay Walls (X = +-8.0, facing INWARD!) ---
    for gy in (-4.0, 4.0, 12.0, 20.0, 28.0):
        # Left wall (X = -8.0, rotated +90 deg so -Y interior face points +X inward!)
        put("mcit_int_hangar_wall_8m", (-8.0, gy, 0.0), rot=(0.0, 0.0, +90.0))
        # Right wall (X = +8.0, rotated -90 deg so -Y interior face points -X inward!)
        put("mcit_int_hangar_wall_8m", (+8.0, gy, 0.0), rot=(0.0, 0.0, -90.0))

    # Elevated cantilevered observation catwalk galleries & heavy steel stairways along Right Wall!
    put("mcit_int_catwalk_gallery_8m", (+6.4, 8.0, 0.0), rot=(0.0, 0.0, 90.0))
    put("mcit_int_catwalk_gallery_8m", (+6.4, 24.0, 0.0), rot=(0.0, 0.0, 90.0))
    # Left-side Armory Vaults (rotated +90 deg so illuminated weapon/exo-suit racks face +X inward!)
    put("mcit_int_armory_vault_4m", (-7.4, 6.0, 0.0), rot=(0.0, 0.0, +90.0))
    put("mcit_int_armory_vault_4m", (-7.4, 14.0, 0.0), rot=(0.0, 0.0, +90.0))
    for py in (2.0, 10.0, 18.0, 26.0):
        put("mcit_int_seam_rib_pillar", (-7.35, py, 0.0))
        put("mcit_int_seam_rib_pillar", (+7.35, py, 0.0))

    # --- 4. Rear Watertight Bulkhead Wall behind camera (Y = -8.0) ---
    put("mcit_int_hangar_wall_8m", (-4.0, -8.0, 0.0), rot=(0.0, 0.0, 180.0))
    put("mcit_int_hangar_wall_8m", (+4.0, -8.0, 0.0), rot=(0.0, 0.0, 180.0))

    # --- 5. Far Monumental Parted Hangar Blast Gate & Atmospheric Shield Mouth (Y = +35..+44) ---
    put("mcit_int_blast_gate_8m", (0.0, 35.0, 0.0), scale=(1.55, 1.0, 1.55))
    put("mcit_hangar_trench_arch_24m", (0.0, 42.0, 0.0))

    # --- 6. Hero Interior Ships, Deck Tug & 1.8m Armored Crew Scale Figures! ---
    # Sleek stealth corvette parked dramatically inside the vaulted hangar bay!
    put("mcit_corvette_docked_prop", (-1.4, 24.5, 0.02), rot=(0.0, 0.0, 168.0), scale=(0.48, 0.48, 0.48), interior=True)
    # Armored flight-deck tow tug, ordnance cart & 1.8m crew figures in foreground/midground!
    put("mcit_deck_tractor_and_crew", (+2.2, 8.2, 0.02), rot=(0.0, 0.0, -28.0), interior=True)
    put("mcit_int_tactical_station", (+5.2, 16.5, 3.62), rot=(0.0, 0.0, 90.0))

    # --- 7. Dramatic Exterior Flight Apron, Holo Approach Corridor, Skybeam & Misty Peaks Outside Mouth! ---
    for dy in (52.0, 68.0, 84.0):
        put("mcit_cantilever_flight_deck_16m", (0.0, dy, 0.0), interior=False)
    add_holographic_approach_corridor(
        col, "HangarExit_HoloLane",
        p_start=(0.0, 44.0, 6.2), p_end=(0.0, 140.0, 12.0),
        half_width=9.5, half_height=5.2, n_gates=6, biome=biome,
    )
    put("mcit_skybeam_beacon_tower", (-22.0, 92.0, 0.0), interior=False)
    add_vertical_skybeam(col, "HangarExit_Skybeam", (-22.0, 92.0), 26.5, height=160.0, biome=biome)
    _build_gorge_cliff_mass(col, "HangarExitCliffs", biome=biome, x_span=420.0, y_span=340.0, z_floor=-48.0)
    cliff = bpy.data.objects.get("HangarExitCliffs")
    if cliff is not None:
        cliff.location = Vector((0.0, 130.0, -14.0))

    return col, {"scene": "navigable_hangar_interior", "instances": placed, "instanced_tris": total_tris}


# ===========================================================================
# SCENE 4: SOARING TWO-TIER CITADEL WAR ROOM & FLIGHT-CONTROL OVERLOOK (Render 5)
# ===========================================================================
def compose_warroom_control_interior(
    scene: bpy.types.Scene,
    cache: McitComponentCache,
    biome: str = "vesper",
) -> tuple[bpy.types.Collection, dict[str, Any]]:
    """Composes the soaring Two-Tier Citadel War Room & Flight-Control Overlook (16m x 16m x 7.2m)."""
    col = bpy.data.collections.new(f"WarRoomControl_{biome}")
    scene.collection.children.link(col)
    placed = 0
    total_tris = 0

    def put(cname: str, loc, rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), interior=None):
        nonlocal placed, total_tris
        cache.place(col, cname, loc, rot_deg=rot, scale=scale, biome=biome, interior=interior)
        placed += 1
        total_tris += cache.tris[cname]

    # --- 1. Watertight Floor (Z = 0) & Recessed Light-Cove Ceiling (Z = 7.2) ---
    for gx in (-6.0, -2.0, 2.0, 6.0):
        for gy in (-6.0, -2.0, 2.0, 6.0):
            put("mcit_int_deck_floor_4m", (gx, gy, 0.0))
            put("mcit_int_cove_ceiling_4m", (gx, gy, 7.2))
    # Extra roof seal over canted panoramic overhang (Y = +8.8)
    for gx in (-6.0, -2.0, 2.0, 6.0):
        put("mcit_int_cove_ceiling_4m", (gx, 9.2, 7.2))

    # --- 2. Sweeping Double-Height Canted Panoramic Flight-Control Viewport Wall (Y = +8.0, 16m x 7.2m!) ---
    put("mcit_int_warroom_viewport_8m", (-4.0, 8.0, 0.0))
    put("mcit_int_warroom_viewport_8m", (+4.0, 8.0, 0.0))

    # --- 3. Two-Tier Watertight Side & Rear Walls (X = +-8.0, Y = -8.0, Z = 0..7.2) + Seam Rib Pillars ---
    # Left wall (X = -8.0, rotated +90 deg so interior faces +X inward!)
    put("mcit_int_corridor_wall_4m", (-8.0, -6.0, 0.0), rot=(0.0, 0.0, +90.0))
    put("mcit_int_armory_vault_4m",  (-8.0, -2.0, 0.0), rot=(0.0, 0.0, +90.0))
    put("mcit_int_airlock_door_4m",  (-8.0, +2.0, 0.0), rot=(0.0, 0.0, +90.0))
    put("mcit_int_corridor_wall_4m", (-8.0, +6.0, 0.0), rot=(0.0, 0.0, +90.0))
    # Left upper tier (Z = 3.6)
    for gy in (-6.0, -2.0, 2.0, 6.0):
        put("mcit_int_corridor_wall_4m", (-8.0, gy, 3.6), rot=(0.0, 0.0, +90.0))
    # Right wall (X = +8.0, rotated -90 deg so interior faces -X inward!)
    for gy in (-6.0, -2.0, 2.0, 6.0):
        put("mcit_int_corridor_wall_4m", (+8.0, gy, 0.0), rot=(0.0, 0.0, -90.0))
        put("mcit_int_corridor_wall_4m", (+8.0, gy, 3.6), rot=(0.0, 0.0, -90.0))
    put("mcit_int_catwalk_gallery_8m", (+6.4, 2.0, 0.0), rot=(0.0, 0.0, 90.0))

    # Rear wall behind camera (Y = -8.0, fully watertight Z = 0..7.2)
    for gx in (-6.0, -2.0, 2.0, 6.0):
        if gx == -2.0:
            put("mcit_int_airlock_door_4m", (gx, -8.0, 0.0), rot=(0.0, 0.0, 180.0))
        else:
            put("mcit_int_corridor_wall_4m", (gx, -8.0, 0.0), rot=(0.0, 0.0, 180.0))
        put("mcit_int_corridor_wall_4m", (gx, -8.0, 3.6), rot=(0.0, 0.0, 180.0))

    # Epic-guide Seam-Covering Structural Rib Pillars at every 4.0m joint (two storeys tall!)
    for zt in (0.0, 3.6):
        for gy in (-4.0, 0.0, 4.0):
            put("mcit_int_seam_rib_pillar", (-7.65, gy, zt))
            put("mcit_int_seam_rib_pillar", (+7.65, gy, zt))
        for gx in (-7.65, 0.0, +7.65):
            put("mcit_int_seam_rib_pillar", (gx, +7.65, zt))

    # --- 4. Hero Sunken Octagonal 3D Holographic Fleet Theatre Pit & Crisp Tactical C2 Consoles! ---
    put("mcit_int_fleet_holo_pit", (0.0, 1.8, 0.0))
    # Semi-circle of angled multi-screen Tactical C2 Stations (ALL mapped with crisp PIL radar/fleet UI!)
    put("mcit_int_tactical_station", (-4.4, 4.4, 0.0), rot=(0.0, 0.0, -32.0))
    put("mcit_int_tactical_station", (+4.4, 4.4, 0.0), rot=(0.0, 0.0, +32.0))
    put("mcit_int_tactical_station", (-5.0, 0.2, 0.0), rot=(0.0, 0.0, -68.0))
    put("mcit_int_tactical_station", (+4.8, -0.4, 0.0), rot=(0.0, 0.0, +68.0))
    # Upper mezzanine command tactical station
    put("mcit_int_tactical_station", (+6.2, 4.2, 3.62), rot=(0.0, 0.0, +90.0))
    # Tiered dark-composite squad briefing risers at rear-left/center
    put("mcit_int_briefing_riser_4m", (-3.2, -5.2, 0.0), rot=(0.0, 0.0, 180.0))
    put("mcit_int_briefing_riser_4m", (+1.6, -5.2, 0.0), rot=(0.0, 0.0, 180.0))

    # --- 5. Live Full-Scale Cantilevered Flight Deck, Corvette, Holo Corridor & Skybeams Outside Viewport! ---
    z_ext = -10.5
    for gx in (-24.0, -8.0, 8.0, 24.0):
        for gy in (24.0, 40.0, 56.0):
            put("mcit_cantilever_flight_deck_16m", (gx, gy, z_ext), interior=False)
    put("mcit_capital_pad_24m", (2.0, 42.0, z_ext + 0.06), interior=False)
    put("mcit_corvette_docked_prop", (4.0, 42.0, z_ext + 0.08), rot=(0.0, 0.0, -56.0), interior=False)
    put("mcit_blast_deflector_16m", (-14.0, 54.0, z_ext), rot=(0.0, 0.0, 18.0), interior=False)
    put("mcit_deck_flood_pylon", (-18.0, 32.0, z_ext), rot=(0.0, 0.0, -45.0), interior=False)
    put("mcit_deck_flood_pylon", (+22.0, 34.0, z_ext), rot=(0.0, 0.0, 55.0), interior=False)
    # Distant opposing control tower, orbital railgun, skybeams & glowing red/cyan approach lanes!
    put("mcit_control_monolith_tower", (-46.0, 86.0, z_ext - 4.0), rot=(0.0, 0.0, -28.0), interior=False)
    put("mcit_orbital_railgun_battery", (+44.0, 74.0, z_ext), rot=(0.0, 0.0, 145.0), interior=False)
    put("mcit_skybeam_beacon_tower", (-34.0, 66.0, z_ext), interior=False)
    add_vertical_skybeam(col, "WarRoomExt_SkybeamL", (-34.0, 66.0), z_ext + 26.5, height=175.0, biome=biome)
    put("mcit_skybeam_beacon_tower", (+48.0, 96.0, z_ext), interior=False)
    add_vertical_skybeam(col, "WarRoomExt_SkybeamR", (+48.0, 96.0), z_ext + 26.5, height=175.0, biome=biome)
    add_holographic_approach_corridor(
        col, "WarRoomExt_HoloLane",
        p_start=(4.0, 58.0, z_ext + 10.0), p_end=(16.0, 168.0, z_ext + 20.0),
        half_width=13.0, half_height=6.5, n_gates=7, biome=biome,
    )
    # Second corvette patrolling past the misty alpine window!
    put("mcit_corvette_docked_prop", (-20.0, 108.0, 8.0), rot=(-4.0, 16.0, 112.0), interior=False)
    _build_gorge_cliff_mass(col, "WarRoomExtCliffs", biome=biome, x_span=520.0, y_span=420.0, z_floor=-60.0)
    cliff = bpy.data.objects.get("WarRoomExtCliffs")
    if cliff is not None:
        cliff.location = Vector((0.0, 145.0, -14.0))
    _add_cloud_sheets(col, biome=biome, z_levels=(-20.0, -34.0))

    return col, {"scene": "warroom_control_interior", "instances": placed, "instanced_tris": total_tris}

"""Multi-Archetype Modular Orbital Station, Drydock & Navigable Spaceport Composer (`orbital_v2`).

Composes 3 radically distinct monumental deep-space orbital stations from the EXACT SAME 30
high-poly Nanite-tier components (`orbital_v2_components.py`) on SpaceGame's universal
`4.0 m x 3.6 m` grid using Blender mesh instancing + object-level archetype PBR overrides:

  1. `highport_concord` — Highport Concord (Monumental Twin-Ring Civic & Drydock Station, Wealth 0.90)
     - TWIN Counter-Tier 46m Rotating Pressurized Habitat Rings (24 seamless 30-deg sectors!)
     - 3 Stacked Central Octagonal Core Hubs + Triple Phased-Array Deep-Space Comms Crown
     - Colossal 6-Arch Illuminated Ship-Repair Drydock Cage w/ Articulated Welding Arms
     - Glowing Holographic Starport Docking Approach Corridors (cyan/red guide beams & floating hoops!)
     - Twin Vacuum Sci-Fi Docking Pads (`PAD 01`, ZERO 'H'!) & Pressurized Ship Hangar Mouths
     - FULL CONNECTED NAVIGABLE INTERIOR DECK (`Z = 0.0..7.2`, >= 0.40m watertight shells!):
         * Double-Height Panoramic Observation Concourse (12m x 8m x 7.2m) overlooking the
           colossal sunlit curved blue planet horizon, glowing atmosphere, stars & drydock!
         * Pressurized Docking Airlock & Epic-Guide Orbital Corridor
         * Two-Deck Engineering & Fusion Reactor Core Hall (glowing plasma core + catwalk stairs)

  2. `frontier_refinery` — Frontier Scrap & Refinery Orbital Depot (Wealth 0.25, Rusted Ochre)
  3. `research_relay` — Deep-Space Research & Relay Outpost (Wealth 0.70, Sleek Scientific Spire)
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
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import orbital_v2_components as oc  # noqa: E402
from loc_kit.geom import GRID_H, GRID_M  # noqa: E402


# ---------------------------------------------------------------------------
# Component Mesh Cache (Builds each of the 30 high-poly meshes ONCE!)
# ---------------------------------------------------------------------------
class OrbitalComponentCache:
    """Builds and caches all 30 Tier-1 orbital meshes for fast zero-duplication instancing."""

    def __init__(self, base_archetype: str = "concord"):
        self.base_archetype = base_archetype
        self.meshes: dict[str, bpy.types.Mesh] = {}
        self.tris: dict[str, int] = {}
        self.meta: dict[str, dict[str, Any]] = {}

    def get_mesh(self, name: str) -> bpy.types.Mesh:
        mesh = self.meshes.get(name)
        if mesh is not None:
            return mesh
        obj, col_obj, meta = oc.build_component(name, archetype=self.base_archetype)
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
        for slot in oc.ORB_SLOTS:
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
        archetype: str = "concord",
        interior: bool | None = None,
        label: str | None = None,
    ) -> bpy.types.Object:
        mesh = self.get_mesh(comp_name)
        obj_name = label or f"{archetype}_{comp_name}"
        obj = bpy.data.objects.new(obj_name, mesh)
        obj.location = Vector(loc)
        obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
        obj.scale = Vector(scale)
        collection.objects.link(obj)

        use_int = oc.ORB_COMPONENTS[comp_name]["interior"] if interior is None else interior
        for idx, slot_obj in enumerate(obj.material_slots):
            base_mat = mesh.materials[idx] if idx < len(mesh.materials) else None
            if base_mat is None:
                continue
            sem = self._semantic_slot(base_mat.name)
            if sem is None:
                continue
            target_mat = oc.get_orb_material(sem, archetype=archetype, interior=use_int)
            slot_obj.link = "OBJECT"
            slot_obj.material = target_mat
        return obj


# ---------------------------------------------------------------------------
# Glowing Holographic Starport Docking Approach Corridor (Cyan/Red Guide Lanes!)
# ---------------------------------------------------------------------------
def _make_holo_beam_material(mat_name: str, rgb: tuple[float, float, float], strength: float = 5.5, opacity: float = 0.72) -> bpy.types.Material:
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.inputs["Fac"].default_value = opacity
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_holographic_approach_lane(
    collection: bpy.types.Collection,
    name: str,
    p_start: tuple[float, float, float],
    p_end: tuple[float, float, float],
    half_width: float = 5.8,
    half_height: float = 4.2,
    n_hoops: int = 5,
    primary_rgb: tuple[float, float, float] = (0.14, 0.88, 1.0),
    secondary_rgb: tuple[float, float, float] = (1.0, 0.16, 0.10),
) -> bpy.types.Object:
    """Projects a high-concept Star Citizen-style glowing holographic docking approach corridor in space!"""
    v0, v1 = Vector(p_start), Vector(p_end)
    axis = v1 - v0
    L = axis.length
    u = axis.normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(u.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    rx = u.cross(ref).normalized()
    ry = rx.cross(u).normalized()

    bm = bmesh.new()

    def add_seg(a: Vector, b: Vector, r: float, mat_idx: int) -> None:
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

    # 4 Longitudinal glowing holographic approach guide rails (2 cyan inner top/bottom, 2 red outer port/starboard!)
    for sx in (-1.0, 1.0):
        a_lo = v0 + rx * (sx * half_width) - ry * (half_height * 0.65)
        b_lo = v1 + rx * (sx * half_width * 1.18) - ry * (half_height * 0.65)
        add_seg(a_lo, b_lo, 0.065, 0)  # Cyan inner guide rail
        a_hi = v0 + rx * (sx * half_width) + ry * (half_height * 0.65)
        b_hi = v1 + rx * (sx * half_width * 1.18) + ry * (half_height * 0.65)
        add_seg(a_hi, b_hi, 0.055, 1)  # Red boundary approach rail

    # Sequential floating chamfered octagonal holographic docking hoops along the approach vector!
    for i in range(n_hoops):
        t = (i + 0.5) / n_hoops
        c = v0.lerp(v1, t)
        s_w = half_width * (1.0 + 0.18 * t)
        s_h = half_height * (1.0 + 0.12 * t)
        # Octagonal gate vertices in (rx, ry) plane
        ch = 0.32
        ring_2d = [
            (-1.0 + ch, -1.0), (+1.0 - ch, -1.0),
            (+1.0, -1.0 + ch), (+1.0, +1.0 - ch),
            (+1.0 - ch, +1.0), (-1.0 + ch, +1.0),
            (-1.0, +1.0 - ch), (-1.0, -1.0 + ch),
        ]
        pts = [c + rx * (px * s_w) + ry * (py * s_h) for px, py in ring_2d]
        for k in range(len(pts)):
            kn = (k + 1) % len(pts)
            # Alternate cyan top/bottom with crisp red side approach brackets!
            m_i = 0 if k in (0, 4, 1, 5) else 1
            add_seg(pts[k], pts[kn], 0.075 if i == 0 else 0.058, m_i)
        # Center bottom directional approach chevron arrow pointing toward v0 (dock mouth!)
        ch_tip = c - ry * (s_h * 0.85) - u * 1.1
        ch_l = c - ry * (s_h * 0.85) + u * 0.7 - rx * (s_w * 0.28)
        ch_r = c - ry * (s_h * 0.85) + u * 0.7 + rx * (s_w * 0.28)
        add_seg(ch_l, ch_tip, 0.070, 0)
        add_seg(ch_r, ch_tip, 0.070, 0)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(_make_holo_beam_material(f"MAT_HoloPri_{name}", primary_rgb, strength=6.2, opacity=0.78))
    mesh.materials.append(_make_holo_beam_material(f"MAT_HoloSec_{name}", secondary_rgb, strength=7.2, opacity=0.82))
    mesh.shade_smooth()
    obj = bpy.data.objects.new(name, mesh)
    try:
        obj.visible_shadow = False
    except Exception:
        pass
    collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# True Planetary-Scale Shader-Lit Planet + Electric Rayleigh Atmosphere Limb
# (100% immune to station shadows, true orbital scale continents & clouds!)
# ---------------------------------------------------------------------------
def _make_planet_surface_material(
    mat_name: str,
    style: str = "concord",
    sun_dir: tuple[float, float, float] = (-0.52, 0.62, 0.58),
) -> bpy.types.Material:
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1320, 0)
    em = nt.nodes.new("ShaderNodeEmission")
    em.location = (1080, 0)
    em.inputs["Strength"].default_value = 1.45
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    # Use Geometry.Normal (unit sphere [-1, +1]) -> 100% true planetary scale regardless of R=1400m!
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1160, 0)

    # Analytical orbital sunlight Lambertian shading (ZERO station shadows on the distant planet!)
    svec = Vector(sun_dir).normalized()
    dot_sun = nt.nodes.new("ShaderNodeVectorMath")
    dot_sun.operation = "DOT_PRODUCT"
    dot_sun.location = (-820, -480)
    dot_sun.inputs[1].default_value = (svec.x, svec.y, svec.z)
    nt.links.new(geom.outputs["Normal"], dot_sun.inputs[0])

    # Smooth curved day/night terminator factor (0.0 night -> 1.0 sunlit day)
    term_map = nt.nodes.new("ShaderNodeMapRange")
    term_map.location = (-560, -480)
    term_map.clamp = True
    term_map.interpolation_type = "SMOOTHSTEP"
    term_map.inputs["From Min"].default_value = -0.14
    term_map.inputs["From Max"].default_value = 0.42
    nt.links.new(dot_sun.outputs["Value"], term_map.inputs["Value"])

    # Warm golden-orange twilight scattering right along the planetary sunset terminator!
    twilight_ramp = nt.nodes.new("ShaderNodeValToRGB")
    twilight_ramp.location = (-560, -720)
    tr = twilight_ramp.color_ramp
    tr.elements[0].position = 0.0
    tr.elements[0].color = (0.01, 0.02, 0.04, 1.0)
    e_tw = tr.elements.new(0.22)
    e_tw.color = (0.95, 0.44, 0.16, 1.0) if style != "research" else (0.28, 0.72, 0.95, 1.0)
    tr.elements[1].position = 0.56
    tr.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(term_map.outputs["Result"], twilight_ramp.inputs["Fac"])

    # Macro continents / planetary biomes on unit-sphere normal coordinates!
    n_land = nt.nodes.new("ShaderNodeTexNoise")
    n_land.location = (-820, 260)
    n_land.inputs["Scale"].default_value = 3.4 if style != "frontier" else 5.0
    n_land.inputs["Detail"].default_value = 9.0
    n_land.inputs["Roughness"].default_value = 0.60
    n_land.inputs["Distortion"].default_value = 0.35
    nt.links.new(geom.outputs["Normal"], n_land.inputs["Vector"])

    # Swirling global cyclone cloud belts (stretched along latitude for realistic jet-stream bands!)
    mp_cl = nt.nodes.new("ShaderNodeMapping")
    mp_cl.location = (-920, -100)
    mp_cl.inputs["Scale"].default_value = (1.8, 1.8, 4.2)
    nt.links.new(geom.outputs["Normal"], mp_cl.inputs["Vector"])

    n_cloud = nt.nodes.new("ShaderNodeTexNoise")
    n_cloud.location = (-680, -100)
    n_cloud.inputs["Scale"].default_value = 3.6
    n_cloud.inputs["Detail"].default_value = 10.0
    n_cloud.inputs["Roughness"].default_value = 0.64
    n_cloud.inputs["Distortion"].default_value = 1.65
    nt.links.new(mp_cl.outputs["Vector"], n_cloud.inputs["Vector"])

    ramp_surf = nt.nodes.new("ShaderNodeValToRGB")
    ramp_surf.location = (-460, 260)
    cr = ramp_surf.color_ramp
    if style == "concord":
        # Rich deep sapphire ocean -> coastal turquoise -> emerald/ochre continents + alpine snow!
        cr.elements[0].position = 0.44
        cr.elements[0].color = (0.012, 0.062, 0.24, 1.0)
        e1 = cr.elements.new(0.51)
        e1.color = (0.025, 0.16, 0.38, 1.0)
        e2 = cr.elements.new(0.55)
        e2.color = (0.09, 0.24, 0.12, 1.0)
        e3 = cr.elements.new(0.66)
        e3.color = (0.44, 0.35, 0.22, 1.0)
        cr.elements[1].position = 0.78
        cr.elements[1].color = (0.76, 0.76, 0.78, 1.0)
    elif style == "frontier":
        # Mars/Arrakis/gas-giant dusty copper canyons, dark basalt basins & amber ochre deserts!
        cr.elements[0].position = 0.30
        cr.elements[0].color = (0.14, 0.045, 0.018, 1.0)
        e1 = cr.elements.new(0.48)
        e1.color = (0.46, 0.18, 0.06, 1.0)
        e2 = cr.elements.new(0.64)
        e2.color = (0.74, 0.38, 0.14, 1.0)
        cr.elements[1].position = 0.80
        cr.elements[1].color = (0.88, 0.62, 0.32, 1.0)
    else:
        # Deep-space glacial ocean & fractured ice-shelf world!
        cr.elements[0].position = 0.36
        cr.elements[0].color = (0.018, 0.068, 0.18, 1.0)
        e1 = cr.elements.new(0.52)
        e1.color = (0.08, 0.28, 0.46, 1.0)
        e2 = cr.elements.new(0.66)
        e2.color = (0.42, 0.68, 0.82, 1.0)
        cr.elements[1].position = 0.78
        cr.elements[1].color = (0.86, 0.93, 0.98, 1.0)
    nt.links.new(n_land.outputs["Fac"], ramp_surf.inputs["Fac"])

    # Cloud opacity mask
    ramp_cl = nt.nodes.new("ShaderNodeValToRGB")
    ramp_cl.location = (-460, -100)
    ramp_cl.color_ramp.elements[0].position = 0.48 if style == "concord" else 0.56
    ramp_cl.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_cl.color_ramp.elements[1].position = 0.74
    ramp_cl.color_ramp.elements[1].color = (0.94 if style == "concord" else 0.58, 0.94, 0.94, 1.0)
    nt.links.new(n_cloud.outputs["Fac"], ramp_cl.inputs["Fac"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.location = (-120, 160)
    nt.links.new(ramp_cl.outputs["Color"], mix_col.inputs[0])
    nt.links.new(ramp_surf.outputs["Color"], mix_col.inputs[6])
    mix_col.inputs[7].default_value = (0.95, 0.97, 1.0, 1.0) if style != "frontier" else (0.88, 0.64, 0.40, 1.0)

    # Apply analytical day/night terminator lighting + twilight warmth!
    lit_col = nt.nodes.new("ShaderNodeMix")
    lit_col.data_type = "RGBA"
    lit_col.blend_type = "MULTIPLY"
    lit_col.inputs[0].default_value = 1.0
    lit_col.location = (180, 120)
    nt.links.new(mix_col.outputs[2], lit_col.inputs[6])
    nt.links.new(twilight_ramp.outputs["Color"], lit_col.inputs[7])

    # Crisp electric-blue Rayleigh atmospheric limb scatter right along the curved horizon!
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (160, -240)
    lw.inputs["Blend"].default_value = 0.24
    rim_ramp = nt.nodes.new("ShaderNodeValToRGB")
    rim_ramp.location = (360, -240)
    rim_ramp.color_ramp.elements[0].position = 0.36
    rim_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    rim_ramp.color_ramp.elements[1].position = 0.96
    rim_ramp.color_ramp.elements[1].color = (0.92, 0.92, 0.92, 1.0)
    nt.links.new(lw.outputs["Facing"], rim_ramp.inputs["Fac"])

    # Modulate atmospheric rim by sunlight so night limb stays dark & sunlit limb blazes electric azure!
    rim_lit = nt.nodes.new("ShaderNodeMath")
    rim_lit.operation = "MULTIPLY"
    rim_lit.location = (600, -240)
    nt.links.new(rim_ramp.outputs["Color"], rim_lit.inputs[0])
    nt.links.new(term_map.outputs["Result"], rim_lit.inputs[1])

    mix_atmo = nt.nodes.new("ShaderNodeMix")
    mix_atmo.data_type = "RGBA"
    mix_atmo.blend_type = "ADD"
    mix_atmo.location = (820, 60)
    nt.links.new(rim_lit.outputs["Value"], mix_atmo.inputs[0])
    nt.links.new(lit_col.outputs[2], mix_atmo.inputs[6])
    if style == "concord":
        mix_atmo.inputs[7].default_value = (0.24, 0.66, 1.35, 1.0)
    elif style == "frontier":
        mix_atmo.inputs[7].default_value = (1.25, 0.52, 0.16, 1.0)
    else:
        mix_atmo.inputs[7].default_value = (0.22, 0.94, 1.30, 1.0)

    nt.links.new(mix_atmo.outputs[2], em.inputs["Color"])
    return mat


def _make_atmosphere_halo_material(
    mat_name: str,
    style: str = "concord",
    sun_dir: tuple[float, float, float] = (-0.52, 0.62, 0.58),
) -> bpy.types.Material:
    """Thin luminous outer Rayleigh atmospheric scatter glow wrapping the planet limb!"""
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (920, 0)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (680, 0)
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (380, 120)
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    em = nt.nodes.new("ShaderNodeEmission")
    em.location = (380, -120)
    if style == "concord":
        em.inputs["Color"].default_value = (0.24, 0.68, 1.0, 1.0)
        em.inputs["Strength"].default_value = 3.6
    elif style == "frontier":
        em.inputs["Color"].default_value = (1.0, 0.48, 0.16, 1.0)
        em.inputs["Strength"].default_value = 3.0
    else:
        em.inputs["Color"].default_value = (0.20, 0.90, 1.0, 1.0)
        em.inputs["Strength"].default_value = 3.4

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-560, -240)
    svec = Vector(sun_dir).normalized()
    dot_s = nt.nodes.new("ShaderNodeVectorMath")
    dot_s.operation = "DOT_PRODUCT"
    dot_s.location = (-320, -240)
    dot_s.inputs[1].default_value = (svec.x, svec.y, svec.z)
    nt.links.new(geom.outputs["Normal"], dot_s.inputs[0])

    sun_mask = nt.nodes.new("ShaderNodeMapRange")
    sun_mask.location = (-80, -240)
    sun_mask.clamp = True
    sun_mask.interpolation_type = "SMOOTHSTEP"
    sun_mask.inputs["From Min"].default_value = -0.15
    sun_mask.inputs["From Max"].default_value = 0.35
    nt.links.new(dot_s.outputs["Value"], sun_mask.inputs["Value"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-560, 80)
    lw.inputs["Blend"].default_value = 0.18
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-280, 80)
    ramp.color_ramp.elements[0].position = 0.50
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e_pk = ramp.color_ramp.elements.new(0.86)
    e_pk.color = (0.72, 0.72, 0.72, 1.0)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])

    mul_fac = nt.nodes.new("ShaderNodeMath")
    mul_fac.operation = "MULTIPLY"
    mul_fac.location = (180, 20)
    nt.links.new(ramp.outputs["Color"], mul_fac.inputs[0])
    nt.links.new(sun_mask.outputs["Result"], mul_fac.inputs[1])

    nt.links.new(mul_fac.outputs["Value"], mix_sh.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_planet_backdrop(
    collection: bpy.types.Collection,
    style: str = "concord",
    center: tuple[float, float, float] = (440.0, -1420.0, -1330.0),
    radius: float = 1400.0,
    sun_dir: tuple[float, float, float] = (-0.52, 0.62, 0.58),
) -> list[bpy.types.Object]:
    """Creates a colossal planetary-scale shader-lit planet sphere + luminous Rayleigh halo in deep space."""
    objs: list[bpy.types.Object] = []

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=128, v_segments=64, radius=radius)
    mesh = bpy.data.meshes.new(f"Planet_{style}")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(_make_planet_surface_material(f"MAT_PlanetSurf_{style}", style=style, sun_dir=sun_dir))
    mesh.shade_smooth()
    p_obj = bpy.data.objects.new(f"Planet_{style}", mesh)
    p_obj.location = Vector(center)
    p_obj.rotation_euler = Euler((math.radians(18.0), math.radians(-16.0), math.radians(32.0)), "XYZ")
    try:
        p_obj.visible_shadow = False
    except Exception:
        pass
    collection.objects.link(p_obj)
    objs.append(p_obj)

    # Outer luminous Rayleigh atmospheric halo shell (radius + 26m for crisp thin orbital haze limb!)
    bm_a = bmesh.new()
    bmesh.ops.create_uvsphere(bm_a, u_segments=128, v_segments=64, radius=radius + 26.0)
    mesh_a = bpy.data.meshes.new(f"PlanetAtmo_{style}")
    bm_a.to_mesh(mesh_a)
    bm_a.free()
    mesh_a.materials.append(_make_atmosphere_halo_material(f"MAT_PlanetAtmo_{style}", style=style, sun_dir=sun_dir))
    mesh_a.shade_smooth()
    a_obj = bpy.data.objects.new(f"PlanetAtmo_{style}", mesh_a)
    a_obj.location = Vector(center)
    try:
        a_obj.visible_shadow = False
    except Exception:
        pass
    collection.objects.link(a_obj)
    objs.append(a_obj)

    return objs


# ---------------------------------------------------------------------------
# Station 1: Highport Concord (Monumental Twin-Ring Civic & Drydock Station)
# ---------------------------------------------------------------------------
def _compose_highport_concord(
    col: bpy.types.Collection,
    cache: OrbitalComponentCache,
    archetype: str = "concord",
) -> list[dict[str, Any]]:
    placed: list[dict[str, Any]] = []

    def P(comp: str, loc, rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), interior: bool | None = None, tag: str = "") -> None:
        cache.place(col, comp, loc, rot_deg=rot, scale=scale, archetype=archetype, interior=interior, label=tag or None)
        placed.append({"comp": comp, "tris": cache.tris[comp]})

    # =========================================================================
    # A. MONUMENTAL TWIN 46m ROTATING HABITAT RINGS + CENTRAL CORE TOWER + TRIPLE SPIRE
    # =========================================================================
    # 3 Stacked Central Octagonal Core Hubs soaring from Z = +10.2 to Z = +24.8!
    P("orb_hub_octagonal_8m", (0.0, 0.0, 10.2), tag="CentralHub_Base")
    P("orb_hub_octagonal_8m", (0.0, 0.0, 17.4), rot=(0, 0, 22.5), tag="CentralHub_Mid")
    P("orb_hub_octagonal_8m", (0.0, 0.0, 24.6), rot=(0, 0, 0.0), tag="CentralHub_Crown")
    # Towering Triple Phased-Array Comms & Deep-Space Telemetry Crown (Z = 28.2..43m!)
    P("orb_comms_sensor_spire", (0.0, 0.0, 28.2), rot=(0, 0, -25.0), scale=(1.15, 1.15, 1.15), tag="CrownCommsSpire_Main")
    P("orb_comms_sensor_spire", (+4.8, +2.0, 24.6), rot=(0, 8.0, 35.0), scale=(0.68, 0.68, 0.68), tag="CrownCommsSpire_E")
    P("orb_comms_sensor_spire", (-4.8, -2.0, 24.6), rot=(0, -8.0, -145.0), scale=(0.68, 0.68, 0.68), tag="CrownCommsSpire_W")
    # Ventral Core Propellant Cluster & Vertical Counterweight Truss Mast (Z = -16..0m!)
    P("orb_truss_spine_8m", (0.0, +4.0, -5.0), rot=(0, 90.0, 0.0), tag="VentralKeelMast")
    P("orb_propellant_tank_cluster", (0.0, +4.0, -12.5), rot=(0, 0, 45.0), tag="CorePropellantCluster")

    # TWIN STACKED 46m ROTATING HABITAT RINGS (Lower Ring Z = +15.8, Upper Ring Z = +24.6!)
    # Offset by 15 degrees for breathtaking high-concept Port Olisar / Elysium sci-fi silhouette!
    r_ring = 23.0
    for ring_idx, (z_ring, phase_deg) in enumerate(((15.8, 0.0), (24.6, 15.0))):
        for k in range(12):
            ang_deg = k * 30.0 + phase_deg
            ang = math.radians(ang_deg)
            rx = r_ring * math.sin(ang)
            ry = r_ring * math.cos(ang)
            P("orb_hab_ring_sector_12m", (rx, ry, z_ring), rot=(0.0, 0.0, -ang_deg), tag=f"HabRing{ring_idx}_{k:02d}")
        # 4 Radial Pressurized Truss Spokes per Ring!
        for sp_deg in (0.0, 90.0, 180.0, 270.0):
            a = math.radians(sp_deg + phase_deg)
            for dist in (8.2, 16.0):
                P("orb_truss_spine_8m", (math.cos(a) * dist, math.sin(a) * dist, z_ring), rot=(0.0, 0.0, sp_deg + phase_deg), tag=f"Spoke{ring_idx}_{int(sp_deg)}_{int(dist)}")

    # =========================================================================
    # B. COLOSSAL 6-ARCH ILLUMINATED EAST DRYDOCK GANTRY & SERVICE PAD (PAD 01)
    # =========================================================================
    # Heavy East Structural Backbone Spine (X = +8..+54)
    P("orb_truss_spine_8m", (+8.2, 0.0, 10.2), rot=(0, 0, 0), tag="EastUpperSpine1")
    P("orb_truss_spine_8m", (+16.0, 0.0, 10.2), rot=(0, 0, 0), tag="EastUpperSpine2")
    # Armored Ship Hangar Mouth opening straight into the illuminated Drydock Cage!
    P("orb_hangar_bay_portal_12m", (+17.5, 0.0, -1.6), rot=(0, 0, 90.0), tag="EastHangarPortal")
    # 6 Massive Open-Frame Drydock Gantry Arches with Articulated Welding Arms (X = +22..+50)!
    for idx, dx in enumerate((22.0, 27.6, 33.2, 38.8, 44.4, 50.0)):
        P("orb_drydock_cage_rib_12m", (dx, 0.0, -2.0), rot=(0, 0, 0.0 if idx % 2 == 0 else 180.0), tag=f"DrydockArch_{idx}")
    # Longitudinal truss keel rails locking all 6 drydock gantries together
    for sy in (-7.2, +7.2):
        for lx in (25.5, 33.5, 41.5, 48.0):
            P("orb_truss_spine_8m", (lx, sy, -2.6), rot=(0, 0, 0), scale=(1.0, 0.55, 0.55), tag=f"DrydockKeel_{int(sy)}_{int(lx)}")
    # Orbital Tug Clamps, Drones & Flanking Propellant Farm along Drydock!
    P("orb_tug_tractor_clamp", (25.0, +4.4, -0.8), rot=(0, 0, 0), tag="DrydockClamp_A")
    P("orb_tug_tractor_clamp", (31.0, -4.4, -0.8), rot=(0, 0, 180.0), tag="DrydockClamp_B")
    P("orb_tug_tractor_clamp", (42.0, +4.4, -0.8), rot=(0, 0, 0), tag="DrydockClamp_C")
    P("orb_repair_drone_cradle", (23.2, -5.6, 2.85), rot=(0, 0, 20.0), interior=False, tag="DrydockDrone_1")
    P("orb_propellant_tank_cluster", (31.0, +10.2, -1.8), rot=(0, 0, 0), tag="DrydockFuelCluster_A")
    P("orb_propellant_tank_cluster", (40.0, +10.2, -1.8), rot=(0, 0, 90.0), tag="DrydockFuelCluster_B")

    # Drydock Service Vacuum Landing Pad (`orb_docking_pad_12m`, PAD 01, ZERO 'H'!) right beside Drydock Cage!
    P("orb_docking_pad_12m", (30.5, -16.5, -2.0), rot=(0, 0, 0.0), tag="DrydockServicePad")
    P("orb_truss_spine_8m", (30.5, -9.2, -2.6), rot=(0, 0, 90.0), scale=(0.88, 0.62, 0.56), tag="DrydockPadBridge")
    P("orb_cargo_pod_container", (25.2, -13.6, -2.0), rot=(0, 0, 18.0), tag="PadCargoPod_1")
    P("orb_cargo_pod_container", (25.6, -16.4, -2.0), rot=(0, 0, -10.0), tag="PadCargoPod_2")

    # GLOWING HOLOGRAPHIC DOCKING APPROACH CORRIDORS (Red/Cyan Star Citizen-Style Spaceport Guide Lanes!)
    # 1. Colossal Approach Corridor extending +42m out of East Drydock Cage!
    build_holographic_approach_lane(
        col, "HoloLane_EastDrydock",
        p_start=(52.0, 0.0, 3.2), p_end=(92.0, 0.0, 3.2),
        half_width=6.6, half_height=4.8, n_hoops=6,
    )
    # 2. Descending Approach Corridor guiding starships right onto Drydock Service Pad (PAD 01)!
    build_holographic_approach_lane(
        col, "HoloLane_ServicePad",
        p_start=(30.5, -23.0, 2.2), p_end=(30.5, -48.0, 13.5),
        half_width=5.4, half_height=3.6, n_hoops=4,
    )
    # 3. Foreground Hero Civic Pad Approach Corridor sweeping in from North-West!
    build_holographic_approach_lane(
        col, "HoloLane_CivicPadNW",
        p_start=(-26.5, +26.5, 6.2), p_end=(-48.0, +48.0, 14.0),
        half_width=5.6, half_height=3.8, n_hoops=4,
    )

    # =========================================================================
    # C. NORTH-WEST HERO CIVIC DOCKING PAD (PAD 01) & SWEEPING RADIATOR ARRAYS
    # =========================================================================
    P("orb_truss_spine_8m", (-8.5, +8.5, 4.2), rot=(0, 0, -45.0), tag="NWPadSpine1")
    P("orb_truss_spine_8m", (-15.0, +15.0, 4.2), rot=(0, 0, -45.0), tag="NWPadSpine2")
    P("orb_docking_pad_12m", (-21.0, +21.0, 3.8), rot=(0, 0, -135.0), tag="HeroCivicPad_NW")
    P("orb_hangar_bay_portal_12m", (-10.5, +10.5, 3.8), rot=(0, 0, -135.0), tag="HeroCivicHangar_NW")
    P("orb_tug_tractor_clamp", (-15.2, +25.4, 3.8), rot=(0, 0, -45.0), tag="NWPadClamp")
    P("orb_cargo_pod_container", (-24.8, +15.8, 3.8), rot=(0, 0, 42.0), tag="NWPadCargo")

    # Sweeping Articulated Glowing-Edge Thermal Radiator Wing Arrays!
    P("orb_radiator_wing_12m", (-26.5, -4.2, 10.2), rot=(20.0, 0.0, 180.0), tag="RadiatorWest_A")
    P("orb_radiator_wing_12m", (-26.5, +4.2, 10.2), rot=(-20.0, 0.0, 180.0), tag="RadiatorWest_B")
    P("orb_radiator_wing_12m", (+52.0, +4.8, 5.2), rot=(22.0, 0.0, 10.0), tag="RadiatorEast_A")
    P("orb_radiator_wing_12m", (+52.0, -4.8, 5.2), rot=(-22.0, 0.0, -10.0), tag="RadiatorEast_B")
    P("orb_radiator_wing_12m", (0.0, +27.0, 10.2), rot=(16.0, 0.0, 90.0), tag="RadiatorNorth")
    P("orb_truss_spine_8m", (-16.0, 0.0, 10.2), rot=(0, 0, 0), tag="WestRadiatorBoom")
    P("orb_truss_spine_8m", (-22.5, 0.0, 10.2), rot=(0, 0, 0), tag="WestRadiatorBoom2")
    P("orb_propellant_tank_cluster", (-14.5, -2.0, 4.4), rot=(0, 0, 15.0), tag="WestFuelCluster")

    # =========================================================================
    # D. EXTERIOR ARMOR CLADDING WRAPPING THE NAVIGABLE INTERIOR DECK
    #    (Ensures ZERO plain exterior box walls show in exterior shots, while keeping
    #     South Panoramic Viewports at Y = -10.0 100% unobstructed!)
    # =========================================================================
    P("orb_hub_octagonal_8m", (-13.5, -1.5, 3.6), rot=(0, 0, 22.5), scale=(0.86, 0.86, 0.92), tag="DeckWrapHub_NW")
    P("orb_propellant_tank_cluster", (+19.5, -6.5, 0.5), rot=(0, 0, 0.0), scale=(0.95, 0.95, 1.15), tag="DeckWrapFuel_E")
    P("orb_truss_spine_8m", (+12.0, -10.8, 7.6), rot=(0, 0, 0.0), scale=(1.5, 0.45, 0.45), tag="DeckRoofTruss_S")
    P("orb_truss_spine_8m", (-4.0, -10.8, 7.6), rot=(0, 0, 0.0), scale=(1.5, 0.45, 0.45), tag="DeckRoofTruss_SW")

    # =========================================================================
    # E. CONNECTED NAVIGABLE INTERIOR DECK (Z = 0.0..7.2, >= 0.40m WATERTIGHT!)
    #    Room A: Panoramic Observation Concourse (X in [-10, +2], Y in [-10, -2])
    #    Room B: Docking Airlock & Epic-Guide Corridor (X in [+2, +6], Y in [-6, -2])
    #    Room C: Two-Deck Engineering & Fusion Reactor Hall (X in [+6, +18], Y in [-10, -2])
    # =========================================================================
    # --- ROOM A: PANORAMIC OBSERVATION CONCOURSE (12m W x 8m D x 7.2m H) ---
    for gx in (-8.0, -4.0, 0.0):
        for gy in (-8.0, -4.0):
            P("orb_int_deck_grate_4m", (gx, gy, 0.0), interior=True, tag=f"ConcFloor_{int(gx)}_{int(gy)}")
            P("orb_int_cove_ceiling_4m", (gx, gy, 3.6), interior=True, tag=f"ConcCeil_{int(gx)}_{int(gy)}")
    for ax in (-10.0, -6.0, -2.0, +2.0):
        P("orb_int_concourse_arch_8m", (ax, -6.0, 0.0), rot=(0, 0, 90.0), interior=True, tag=f"ConcArch_{int(ax)}")

    # Towering 12m x 7.2m South Panoramic Space Viewport Wall (Y = -10.0, facing -Y!)
    for gx in (-8.0, -4.0, 0.0):
        P("orb_int_viewport_wall_4m", (gx, -10.0, 0.0), rot=(0, 0, 0.0), interior=True, tag=f"ConcViewS_Lo_{int(gx)}")
        P("orb_int_viewport_wall_4m", (gx, -10.0, 3.6), rot=(0, 0, 0.0), interior=True, tag=f"ConcViewS_Hi_{int(gx)}")
    # West Wall (X = -10.0, interior faces +X -> rot_z = -90 deg!)
    P("orb_int_viewport_wall_4m", (-10.0, -8.0, 0.0), rot=(0, 0, -90.0), interior=True, tag="ConcViewW_Lo")
    P("orb_int_viewport_wall_4m", (-10.0, -8.0, 3.6), rot=(0, 0, -90.0), interior=True, tag="ConcViewW_Hi")
    P("orb_int_corridor_wall_4m", (-10.0, -4.0, 0.0), rot=(0, 0, -90.0), interior=True, tag="ConcWallW_Lo")
    P("orb_int_corridor_wall_4m", (-10.0, -4.0, 3.6), rot=(0, 0, -90.0), interior=True, tag="ConcWallW_Hi")
    # North Wall (Y = -2.0, interior faces -Y -> rot_z = 180 deg!)
    for gx in (-8.0, -4.0, 0.0):
        P("orb_int_corridor_wall_4m", (gx, -2.0, 0.0), rot=(0, 0, 180.0), interior=True, tag=f"ConcWallN_Lo_{int(gx)}")
        P("orb_int_corridor_wall_4m", (gx, -2.0, 3.6), rot=(0, 0, 180.0), interior=True, tag=f"ConcWallN_Hi_{int(gx)}")
    # East Partition Wall (X = +2.0, interior faces -X -> rot_z = +90 deg!)
    P("orb_int_airlock_portal_4m", (+2.0, -4.0, 0.0), rot=(0, 0, 90.0), interior=True, tag="ConcToCorridorAirlock")
    P("orb_int_corridor_wall_4m", (+2.0, -8.0, 0.0), rot=(0, 0, 90.0), interior=True, tag="ConcWallE_Lo")
    P("orb_int_viewport_wall_4m", (+2.0, -4.0, 3.6), rot=(0, 0, 90.0), interior=True, tag="ConcWallE_ObsHi")
    P("orb_int_corridor_wall_4m", (+2.0, -8.0, 3.6), rot=(0, 0, 90.0), interior=True, tag="ConcWallE_Hi")

    # Hero Concourse Interior Furnishings (ZERO diamond plate on seats; crisp patterned UI screens!)
    P("orb_int_holo_starchart_table", (-2.6, -6.4, 0.0), rot=(0, 0, 15.0), interior=True, tag="ConcourseHoloTable")
    # Curved panoramic matte-fabric passenger lounge pods angled toward holo-table & planet viewport!
    P("orb_int_lounge_seating_4m", (-6.2, -7.8, 0.0), rot=(0, 0, -34.0), interior=True, tag="ConcourseLounge_W")
    P("orb_int_lounge_seating_4m", (+0.3, -8.0, 0.0), rot=(0, 0, +42.0), interior=True, tag="ConcourseLounge_E")
    # Curved Orbital Flight-Ops Traffic Control Workstation rotated so its 3 crisp UI screens face camera!
    P("orb_int_flight_ops_console", (-2.6, -3.25, 0.0), rot=(0, 0, -35.0), interior=True, tag="ConcourseFlightOps")
    # Sleek Passenger Waypoint / Customs Kiosks with crisp departure boards!
    P("orb_terminal_kiosk_stand", (-6.4, -3.10, 0.0), rot=(0, 0, -24.0), interior=True, tag="ConcourseKiosk_W")
    P("orb_terminal_kiosk_stand", (+0.65, -3.00, 0.0), rot=(0, 0, -48.0), interior=True, tag="ConcourseKiosk_E")
    P("orb_zero_g_handrail_kit", (-9.70, -4.0, 0.0), rot=(0, 0, 90.0), interior=True, tag="ConcourseHandrail_W")

    # --- ROOM B: DOCKING AIRLOCK & EPIC-GUIDE ORBITAL CORRIDOR (X in [+2, +6], Y in [-6, -2]) ---
    P("orb_int_deck_grate_4m", (4.0, -4.0, 0.0), interior=True, tag="CorrFloor")
    P("orb_int_cove_ceiling_4m", (4.0, -4.0, 0.0), interior=True, tag="CorrCeil")
    P("orb_int_corridor_wall_4m", (4.0, -2.0, 0.0), rot=(0, 0, 180.0), interior=True, tag="CorrWallN")
    P("orb_int_corridor_wall_4m", (4.0, -6.0, 0.0), rot=(0, 0, 0.0), interior=True, tag="CorrWallS")
    P("orb_int_seam_rib_frame", (2.30, -4.0, 0.0), rot=(0, 0, 90.0), interior=True, tag="CorrRibW")
    P("orb_int_seam_rib_frame", (4.00, -4.0, 0.0), rot=(0, 0, 90.0), interior=True, tag="CorrRibMid")
    P("orb_int_seam_rib_frame", (5.70, -4.0, 0.0), rot=(0, 0, 90.0), interior=True, tag="CorrRibE")
    P("orb_zero_g_handrail_kit", (4.0, -5.70, 0.0), rot=(0, 0, 180.0), interior=True, tag="CorrHandrail")

    # --- ROOM C: TWO-DECK ENGINEERING & FUSION REACTOR HALL (X in [+6, +18], Y in [-10, -2], Z in [0..7.2]) ---
    for gx in (8.0, 12.0, 16.0):
        for gy in (-8.0, -4.0):
            P("orb_int_deck_grate_4m", (gx, gy, 0.0), interior=True, tag=f"EngFloor_{int(gx)}_{int(gy)}")
            P("orb_int_cove_ceiling_4m", (gx, gy, 3.6), interior=True, tag=f"EngCeil_{int(gx)}_{int(gy)}")
    for ax in (6.0, 10.0, 14.0, 18.0):
        P("orb_int_concourse_arch_8m", (ax, -6.0, 0.0), rot=(0, 0, 90.0), interior=True, tag=f"EngArch_{int(ax)}")

    for gx in (8.0, 12.0, 16.0):
        P("orb_int_corridor_wall_4m", (gx, -2.0, 0.0), rot=(0, 0, 180.0), interior=True, tag=f"EngWallN_Lo_{int(gx)}")
        P("orb_int_corridor_wall_4m", (gx, -2.0, 3.6), rot=(0, 0, 180.0), interior=True, tag=f"EngWallN_Hi_{int(gx)}")
        P("orb_int_corridor_wall_4m", (gx, -10.0, 0.0), rot=(0, 0, 0.0), interior=True, tag=f"EngWallS_Lo_{int(gx)}")
        if gx == 16.0:
            P("orb_int_viewport_wall_4m", (gx, -10.0, 3.6), rot=(0, 0, 0.0), interior=True, tag="EngViewS_Hi_16")
        else:
            P("orb_int_corridor_wall_4m", (gx, -10.0, 3.6), rot=(0, 0, 0.0), interior=True, tag=f"EngWallS_Hi_{int(gx)}")
    for gy in (-8.0, -4.0):
        P("orb_int_corridor_wall_4m", (18.0, gy, 0.0), rot=(0, 0, 90.0), interior=True, tag=f"EngWallE_Lo_{int(gy)}")
        P("orb_int_corridor_wall_4m", (18.0, gy, 3.6), rot=(0, 0, 90.0), interior=True, tag=f"EngWallE_Hi_{int(gy)}")
    P("orb_int_airlock_portal_4m", (6.0, -4.0, 0.0), rot=(0, 0, 90.0), interior=True, tag="EngEntryAirlock")
    P("orb_int_corridor_wall_4m", (6.0, -8.0, 0.0), rot=(0, 0, -90.0), interior=True, tag="EngWallW_Lo")
    P("orb_int_corridor_wall_4m", (6.0, -4.0, 3.6), rot=(0, 0, -90.0), interior=True, tag="EngWallW_HiN")
    P("orb_int_corridor_wall_4m", (6.0, -8.0, 3.6), rot=(0, 0, -90.0), interior=True, tag="EngWallW_HiS")

    # HERO TWO-STOREY MAGNETIC-CONFINEMENT FUSION REACTOR CORE!
    P("orb_int_fusion_reactor_core", (13.6, -5.8, 0.0), rot=(0, 0, 18.0), interior=True, tag="HeroFusionReactorCore")

    # TWO-DECK PERFORATED GRATING STAIRCASE & UPPER CANTILEVERED GALLERY CATWALK (Z = 3.6m)!
    P("orb_int_catwalk_stair_4m", (11.6, -8.85, 0.0), rot=(0, 0, 0.0), interior=True, tag="EngCatwalkStair")
    P("orb_int_deck_grate_4m", (16.0, -8.0, 3.60), scale=(0.98, 0.98, 0.42), interior=True, tag="EngUpperCatwalk_SE")
    P("orb_int_deck_grate_4m", (16.0, -4.0, 3.60), scale=(0.98, 0.98, 0.42), interior=True, tag="EngUpperCatwalk_NE")
    P("orb_int_deck_grate_4m", (12.0, -3.2, 3.60), scale=(1.00, 0.56, 0.42), interior=True, tag="EngUpperCatwalk_N1")
    P("orb_int_deck_grate_4m", (8.0, -3.2, 3.60), scale=(0.98, 0.56, 0.42), interior=True, tag="EngUpperCatwalk_N2")
    P("orb_zero_g_handrail_kit", (12.0, -4.18, 3.60), rot=(0, 0, 0.0), scale=(1.0, 0.5, 0.6), interior=True, tag="EngUpperRailN")
    P("orb_int_flight_ops_console", (16.5, -5.2, 3.62), rot=(0, 0, 90.0), scale=(0.86, 0.86, 0.86), interior=True, tag="EngUpperReactorConsole")

    # Rich Engineering Storytelling Props (full unobstructed view of 3-bay EVA Suit Locker + Reactor + Stairs!)
    P("orb_eva_suit_locker_4m", (10.2, -2.55, 0.0), rot=(0, 0, 0.0), interior=True, tag="EngEVASuitLocker")
    P("orb_coolant_manifold_wall", (17.55, -4.4, 0.0), rot=(0, 0, 90.0), interior=True, tag="EngCoolantManifold_N")
    P("orb_coolant_manifold_wall", (17.55, -7.8, 0.0), rot=(0, 0, 90.0), interior=True, tag="EngCoolantManifold_S")
    P("orb_repair_drone_cradle", (8.3, -4.2, 0.0), rot=(0, 0, -52.0), interior=True, tag="EngRepairDrone")
    P("orb_med_cryo_pod", (15.8, -3.2, 0.0), rot=(0, 0, 0.0), interior=True, tag="EngMedCryoPod")
    P("orb_service_crate_pallet", (9.6, -7.6, 0.0), rot=(0, 0, 22.0), interior=True, tag="EngServicePallet")
    P("orb_cargo_pod_container", (16.4, -7.2, 0.0), rot=(0, 0, 90.0), interior=True, tag="EngCargoPod")

    return placed


# ---------------------------------------------------------------------------
# Station 2: Frontier Scrap & Refinery Orbital Depot (Wealth 0.25, Rusted Ochre)
# ---------------------------------------------------------------------------
def _compose_frontier_refinery(
    col: bpy.types.Collection,
    cache: OrbitalComponentCache,
    archetype: str = "frontier",
) -> list[dict[str, Any]]:
    """Asymmetric grimy outer-rim refinery & salvage depot built from the EXACT SAME 30 modules!"""
    placed: list[dict[str, Any]] = []

    def P(comp: str, loc, rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), interior: bool | None = None, tag: str = "") -> None:
        cache.place(col, comp, loc, rot_deg=rot, scale=scale, archetype=archetype, interior=interior, label=tag or None)
        placed.append({"comp": comp, "tris": cache.tris[comp]})

    P("orb_hub_octagonal_8m", (-4.0, 0.0, 2.0), rot=(0, 0, 15.0), tag="FrontCoreHub")
    P("orb_hub_octagonal_8m", (-4.0, 0.0, 9.2), rot=(0, 0, -15.0), tag="FrontUpperHub")
    P("orb_comms_sensor_spire", (-4.0, 0.0, 12.8), rot=(0, 0, 40.0), tag="FrontRadarMast")
    for tx in (-12.0, -20.0, +4.0, +12.0, +20.0):
        P("orb_truss_spine_8m", (tx, 0.0, 2.0), rot=(0, 0, 0.0), tag=f"FrontSpine_{int(tx)}")

    for tx, ty, tz in (
        (-13.5, +4.5, -1.5), (-13.5, -4.5, -1.5), (-19.0, +4.5, -1.5),
        (+4.5, +5.2, -1.5), (+11.0, +5.2, -1.5), (-4.0, +7.2, +5.5),
        (-12.0, 0.0, -4.5), (+4.0, 0.0, -4.5),
    ):
        P("orb_propellant_tank_cluster", (tx, ty, tz), rot=(0, 0, (tx * 7) % 90), tag=f"FrontTank_{int(tx)}_{int(ty)}")

    for idx, dx in enumerate((13.0, 18.5, 24.0, 29.5)):
        P("orb_drydock_cage_rib_12m", (dx, 0.0, -2.5), rot=(0, 0, 0.0 if idx % 2 == 0 else 180.0), tag=f"FrontDrydock_{idx}")
    P("orb_hangar_bay_portal_12m", (+8.2, 0.0, -2.0), rot=(0, 0, 90.0), tag="FrontSalvageHangar")
    P("orb_tug_tractor_clamp", (+16.0, -5.2, -1.2), rot=(0, 0, 180.0), tag="FrontClamp1")
    P("orb_tug_tractor_clamp", (+24.0, +5.2, -1.2), rot=(0, 0, 0.0), tag="FrontClamp2")

    # Partial Crescent Habitation/Utility Ring Arc bolted asymmetrically to West Hub!
    r_arc = 23.0
    for k in (-2, -1, 0, 1):
        ang_deg = k * 30.0 - 90.0
        a = math.radians(ang_deg)
        P("orb_hab_ring_sector_12m", (-4.0 + r_arc * math.sin(a), r_arc * math.cos(a), 9.2), rot=(0, 0, -ang_deg), tag=f"FrontCrescent_{k + 2}")
    P("orb_truss_spine_8m", (-15.5, 0.0, 9.2), rot=(0, 0, 0.0), tag="FrontCrescentStrut")

    P("orb_docking_pad_12m", (-13.0, -13.5, 0.5), rot=(0, 0, 22.0), tag="FrontFreightPad")
    P("orb_truss_spine_8m", (-9.0, -7.0, 0.0), rot=(0, 0, 65.0), scale=(0.8, 0.6, 0.6), tag="FrontPadBridge")
    P("orb_cargo_pod_container", (-16.8, -10.5, 0.6), rot=(0, 0, 22.0), tag="FrontCargo1")
    P("orb_cargo_pod_container", (-15.2, -17.5, 0.6), rot=(0, 0, -12.0), tag="FrontCargo2")

    P("orb_radiator_wing_12m", (-24.5, +4.0, 2.0), rot=(32.0, 0.0, 172.0), tag="FrontRadW1")
    P("orb_radiator_wing_12m", (-24.5, -4.0, 2.0), rot=(-28.0, 0.0, 188.0), tag="FrontRadW2")
    P("orb_radiator_wing_12m", (+32.0, +2.5, 5.2), rot=(20.0, 0.0, 12.0), tag="FrontRadE")

    # Industrial Amber/Red Holographic Salvage Approach Lane!
    build_holographic_approach_lane(
        col, "HoloLane_FrontierSalvage",
        p_start=(32.0, 0.0, 2.6), p_end=(62.0, 0.0, 2.6),
        half_width=6.2, half_height=4.4, n_hoops=5,
        primary_rgb=(1.0, 0.56, 0.12), secondary_rgb=(1.0, 0.14, 0.06),
    )

    return placed


# ---------------------------------------------------------------------------
# Station 3: Deep-Space Research & Relay Outpost (Wealth 0.70, Scientific Spire)
# ---------------------------------------------------------------------------
def _compose_research_relay(
    col: bpy.types.Collection,
    cache: OrbitalComponentCache,
    archetype: str = "research",
) -> list[dict[str, Any]]:
    """Sleek vertical scientific comms/solar-radiator spire built from the EXACT SAME 30 modules!"""
    placed: list[dict[str, Any]] = []

    def P(comp: str, loc, rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), interior: bool | None = None, tag: str = "") -> None:
        cache.place(col, comp, loc, rot_deg=rot, scale=scale, archetype=archetype, interior=interior, label=tag or None)
        placed.append({"comp": comp, "tris": cache.tris[comp]})

    P("orb_hub_octagonal_8m", (0.0, 0.0, 0.0), rot=(0, 0, 0.0), tag="ResHub_Lower")
    P("orb_truss_spine_8m", (0.0, 0.0, 7.6), rot=(0, 90.0, 0.0), tag="ResVertSpine_Mid")
    P("orb_hub_octagonal_8m", (0.0, 0.0, 14.8), rot=(0, 0, 22.5), tag="ResHub_Upper")
    P("orb_comms_sensor_spire", (0.0, 0.0, 18.4), rot=(0, 0, 15.0), tag="ResMainSpire")
    P("orb_comms_sensor_spire", (+5.2, 0.0, 14.0), rot=(0, 12.0, -30.0), scale=(0.72, 0.72, 0.72), tag="ResSubSpire_E")
    P("orb_comms_sensor_spire", (-5.2, 0.0, 14.0), rot=(0, -12.0, 150.0), scale=(0.72, 0.72, 0.72), tag="ResSubSpire_W")
    P("orb_truss_spine_8m", (0.0, 0.0, -7.6), rot=(0, 90.0, 0.0), tag="ResVertSpine_Bot")
    P("orb_propellant_tank_cluster", (0.0, 0.0, -14.2), rot=(0, 0, 45.0), tag="ResVentralFuel")

    for w_deg in (45.0, 135.0, 225.0, 315.0):
        a = math.radians(w_deg)
        P("orb_radiator_wing_12m", (math.cos(a) * 4.4, math.sin(a) * 4.4, 14.8), rot=(22.0, 0.0, w_deg), tag=f"ResWingHi_{int(w_deg)}")
        P("orb_radiator_wing_12m", (math.cos(a) * 4.4, math.sin(a) * 4.4, 7.6), rot=(-22.0, 0.0, w_deg), scale=(0.88, 0.88, 0.88), tag=f"ResWingLo_{int(w_deg)}")

    for c_deg in (0.0, 90.0, 180.0, 270.0):
        a = math.radians(c_deg)
        P("orb_int_viewport_wall_4m", (math.cos(a) * 5.2, math.sin(a) * 5.2, -1.6), rot=(0, 0, c_deg - 90.0), interior=False, tag=f"ResObsView_{int(c_deg)}")
        P("orb_int_cove_ceiling_4m", (math.cos(a) * 5.2, math.sin(a) * 5.2, -1.6), rot=(0, 0, c_deg), scale=(0.95, 0.55, 0.8), interior=False, tag=f"ResObsRoof_{int(c_deg)}")
    P("orb_int_fusion_reactor_core", (0.0, 0.0, 4.0), rot=(0, 0, 0.0), interior=False, tag="ResExposedCore")

    P("orb_truss_spine_8m", (0.0, -7.8, -0.8), rot=(0, 0, 90.0), scale=(0.9, 0.72, 0.72), tag="ResPadBoom")
    P("orb_docking_pad_12m", (0.0, -16.8, -0.8), rot=(0, 0, 0.0), tag="ResShuttlePad")
    P("orb_hangar_bay_portal_12m", (+8.2, 0.0, -2.0), rot=(0, 0, 90.0), scale=(0.76, 0.76, 0.76), tag="ResProbeHangar")
    P("orb_tug_tractor_clamp", (0.0, -10.8, 0.6), rot=(0, 0, 0.0), tag="ResDockClamp")
    P("orb_repair_drone_cradle", (-4.8, -14.2, -0.8), rot=(0, 0, 35.0), interior=False, tag="ResProbeDrone")

    # Crisp Teal/Cyan Scientific Shuttle Approach Lane!
    build_holographic_approach_lane(
        col, "HoloLane_ResearchShuttle",
        p_start=(0.0, -23.5, 1.5), p_end=(0.0, -48.0, 12.0),
        half_width=4.8, half_height=3.4, n_hoops=4,
        primary_rgb=(0.12, 0.96, 0.88), secondary_rgb=(1.0, 0.48, 0.12),
    )

    return placed


# ---------------------------------------------------------------------------
# Public Entrypoint
# ---------------------------------------------------------------------------
STATIONS: dict[str, tuple[str, Any]] = {
    "highport_concord":  ("concord",  _compose_highport_concord),
    "frontier_refinery": ("frontier", _compose_frontier_refinery),
    "research_relay":    ("research", _compose_research_relay),
}


def compose_orbital_station(
    scene: bpy.types.Scene,
    cache: OrbitalComponentCache,
    station_id: str,
    include_planet: bool = True,
    planet_center: tuple[float, float, float] | None = None,
    planet_radius: float = 1400.0,
) -> tuple[bpy.types.Collection, dict[str, Any]]:
    """Composes a complete orbital station into `scene` and returns (collection, stats)."""
    archetype, builder_fn = STATIONS[station_id]
    col = bpy.data.collections.new(f"Orbital_{station_id}")
    scene.collection.children.link(col)

    placed = builder_fn(col, cache, archetype=archetype)

    if include_planet:
        if planet_center is None:
            if station_id == "highport_concord":
                p_center = (440.0, -1420.0, -1330.0)
                s_dir = (-0.42, 0.65, 0.63)
            elif station_id == "frontier_refinery":
                p_center = (480.0, +1380.0, -1320.0)
                s_dir = (-0.52, -0.58, 0.62)
            else:
                p_center = (460.0, +1400.0, -1340.0)
                s_dir = (-0.48, -0.60, 0.64)
        else:
            p_center = planet_center
            s_dir = (-0.45, 0.62, 0.64)
        build_planet_backdrop(col, style=archetype, center=p_center, radius=planet_radius, sun_dir=s_dir)

    total_instances = len(placed)
    total_tris = sum(p["tris"] for p in placed)
    unique_used = sorted({p["comp"] for p in placed})
    stats = {
        "station_id": station_id,
        "archetype": archetype,
        "display_name": oc.ORB_ARCHETYPES[archetype]["display_name"],
        "instances": total_instances,
        "unique_components": len(unique_used),
        "total_scene_tris": total_tris,
    }
    print(
        f"[orbital_v2_composer] Composed {station_id} ({archetype}): "
        f"{total_instances} instances, {len(unique_used)}/30 unique parts, {total_tris:,} scene tris",
        flush=True,
    )
    return col, stats

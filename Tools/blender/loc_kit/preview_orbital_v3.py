"""Orbital Station, Spaceport Hub & Capital Drydock v3 Composer & GPU Renderer (`preview_orbital_v3.py`).

Composes our flagship Unified Sculptural Aerospace Carapace orbital architecture
(`orbital_v3_kit.py` + `micro_kit.py` + `micro_kit_variants.py` + `micro_kit_frontier.py`
+ real sculpted Wyvern V4.5 starships from `SourceAssets/generated/ship_v4/ship.glb`)
and renders 5 breathtaking 1600x900 96-sample Cycles OptiX GPU shots into
`SourceAssets/generated/loc_kit/orbital_v3/`:

  1. `orb3_1_orbital_hub_planet_hero.jpg`       — Colossal 600m Core-World Orbital Hub & Drydock above curved planet
  2. `orb3_2_capital_drydock_wyvern_scale.jpg`  — Dramatic closeup inside open 110m Capital Drydock w/ Wyvern V4.5
  3. `orb3_3_orbital_galleria_interior.jpg`     — Navigable Orbital Spaceport Galleria w/ `core_luxury` + bonsai dome vista
  4. `orb3_4_drydock_control_gallery.jpg`       — Navigable Drydock Control Gallery w/ `industrial_heavy` + floodlit Wyvern
  5. `orb3_5_frontier_orbital_relay_small.jpg`  — Small-Scale ~95m Frontier Orbital Relay against sunset planet terminator

Usage (ALWAYS run on live NVIDIA L4 GPU via Tools/cloud_gpu.py — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_orbital_v3.py \
      --sync-out SourceAssets/generated/loc_kit/orbital_v3
"""

from __future__ import annotations

import argparse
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
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import micro_kit_variants as mkv  # noqa: E402
from loc_kit import orbital_v3_kit as o3  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402

OUT_DIR = o3.ORB3_OUT_DIR


# ==============================================================================================
# 1. Dual-Configuration Real Sculpted Wyvern V4.5 Loader (Docked Gear vs. Zero-G Flight!)
#    ZERO blocky placeholder ships — loads ONLY SourceAssets/generated/ship_v4/ship.glb!
# ==============================================================================================
class WyvernOrbitalCache:
    """Caches both deployed-gear (docked pad) and retracted-gear (zero-G flight/drydock) Wyvern V4.5."""

    def __init__(self) -> None:
        self._docked_parts: list[tuple[bpy.types.Mesh, Matrix]] | None = None
        self._flight_parts: list[tuple[bpy.types.Mesh, Matrix]] | None = None
        self.docked_tris: int = 0
        self.flight_tris: int = 0

    def _get_wyvern_mat(self, slot_name: str) -> bpy.types.Material:
        key = f"ORB3_Wyvern_{slot_name}"
        existing = bpy.data.materials.get(key)
        if existing is not None:
            return existing
        s = slot_name.lower().split(".")[0]
        if s == "hull_primary":
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.76, 0.80, 0.86), climate="none", climate_amount=0.0,
                wealth=0.94, wear=0.14, uv_scale=0.65, triplanar=True, rough_bias=-0.12, metallic_override=0.45, bump_strength=0.22,
            )
        if s in ("hull_secondary", "interior_panel"):
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.28, 0.34, 0.42), climate="none", climate_amount=0.0,
                wealth=0.92, wear=0.18, uv_scale=0.70, triplanar=True, rough_bias=-0.06, metallic_override=0.72, bump_strength=0.28,
            )
        if s == "hull_accent":
            return pbr.get_layered_material(
                key, "painted_steel", tint=(0.94, 0.34, 0.08), climate="none", climate_amount=0.0,
                wealth=0.94, wear=0.16, uv_scale=0.80, triplanar=True, rough_bias=-0.06, metallic_override=0.24, bump_strength=0.24,
            )
        if s in ("armor_dark", "hull_trim", "hull_trim_sheet", "decal_dark", "interior_dark", "machinery"):
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.14, 0.17, 0.22), climate="none", climate_amount=0.0,
                wealth=0.90, wear=0.20, uv_scale=0.85, triplanar=True, rough_bias=0.0, metallic_override=0.86, bump_strength=0.30,
            )
        if s == "metal_bare":
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.72, 0.76, 0.82), climate="none", climate_amount=0.0,
                wealth=0.96, wear=0.08, uv_scale=1.10, triplanar=True, rough_bias=-0.22, metallic_override=0.95, bump_strength=0.18,
            )
        if s in ("metal_dark", "floor_grate"):
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.16, 0.19, 0.24), climate="none", climate_amount=0.0,
                wealth=0.90, wear=0.22, uv_scale=1.0, triplanar=True, rough_bias=-0.06, metallic_override=0.88, bump_strength=0.30,
            )
        if s == "glass":
            return o3._make_exterior_visor_glass(key, tint=(0.04, 0.09, 0.16), emit_rgb=(0.18, 0.44, 0.62), emit_str=0.42)
        if s in ("seat_fabric", "rubber"):
            return pbr.get_layered_material(
                key, "canvas_tarp", tint=(0.09, 0.10, 0.12), climate="none", climate_amount=0.0,
                wealth=0.92, wear=0.14, uv_scale=2.2, triplanar=True, rough_bias=0.24, metallic_override=0.0, bump_strength=0.26,
            )
        if s == "hazard":
            return pbr.get_layered_material(
                key, "painted_steel", tint=(0.96, 0.60, 0.08), climate="none", climate_amount=0.0,
                wealth=0.94, wear=0.16, uv_scale=1.0, triplanar=True, rough_bias=0.02, metallic_override=0.16, bump_strength=0.26,
            )
        if s == "engine_glow":
            return pbr.get_emissive_material(key, (0.14, 0.90, 1.00), strength=18.0)
        if s == "light_white":
            return pbr.get_emissive_material(key, (0.96, 0.98, 1.00), strength=14.0)
        if s == "light_red":
            return pbr.get_emissive_material(key, (1.00, 0.12, 0.06), strength=14.0)
        if s == "light_green":
            return pbr.get_emissive_material(key, (0.14, 0.98, 0.36), strength=14.0)
        return pbr.get_layered_material(
            key, "brushed_titanium", tint=(0.42, 0.46, 0.52), climate="none", climate_amount=0.0,
            wealth=0.92, wear=0.16, uv_scale=0.80, triplanar=True, metallic_override=0.72, bump_strength=0.26,
        )

    def _load(self, deployed_gear: bool) -> list[tuple[bpy.types.Mesh, Matrix]]:
        if deployed_gear and self._docked_parts is not None:
            return self._docked_parts
        if (not deployed_gear) and self._flight_parts is not None:
            return self._flight_parts

        ship_dir = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v4")
        primary = os.path.join(ship_dir, "ship.glb")
        if not os.path.isfile(primary):
            print("[preview_orbital_v3] WARNING: ship_v4/ship.glb not found!", flush=True)
            return []

        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=primary)
        imported = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()
        mesh_objs = [o for o in imported if o.type == "MESH" and o.data is not None and len(o.data.vertices) > 0]

        if deployed_gear:
            for gname in (
                "part_gear_main_l.glb",
                "part_gear_main_r.glb",
                "part_gear_nose.glb",
                "part_gear_nose_foot.glb",
                "part_gear_nose_brace.glb",
            ):
                gp = os.path.join(ship_dir, gname)
                if os.path.isfile(gp):
                    b_g = set(bpy.data.objects)
                    bpy.ops.import_scene.gltf(filepath=gp)
                    g_objs = [o for o in bpy.data.objects if o not in b_g]
                    bpy.context.view_layer.update()
                    imported.extend(g_objs)
                    mesh_objs.extend([o for o in g_objs if o.type == "MESH" and o.data is not None and len(o.data.vertices) > 0])

        lo_x = lo_y = lo_z = 1e9
        hi_x = hi_y = hi_z = -1e9
        total_tris = 0
        parts: list[tuple[bpy.types.Mesh, Matrix]] = []
        for o in mesh_objs:
            mw = o.matrix_world.copy()
            m = o.data
            for i, mat in enumerate(m.materials):
                if mat is not None:
                    m.materials[i] = self._get_wyvern_mat(mat.name)
            m.calc_loop_triangles()
            total_tris += len(m.loop_triangles)
            for v in m.vertices:
                wp = mw @ v.co
                lo_x, hi_x = min(lo_x, wp.x), max(hi_x, wp.x)
                lo_y, hi_y = min(lo_y, wp.y), max(hi_y, wp.y)
                lo_z, hi_z = min(lo_z, wp.z), max(hi_z, wp.z)
            m.use_fake_user = True
            for mat in m.materials:
                if mat is not None:
                    mat.use_fake_user = True
            parts.append((m, mw))

        cx = (lo_x + hi_x) * 0.5
        cy = (lo_y + hi_y) * 0.5
        cz = lo_z if deployed_gear else (lo_z + hi_z) * 0.5
        shift = Matrix.Translation(Vector((-cx, -cy, -cz)))
        out_parts = [(m, shift @ mw) for (m, mw) in parts]
        for o in imported:
            if o.name in bpy.data.objects:
                bpy.data.objects.remove(o, do_unlink=True)

        if deployed_gear:
            self._docked_parts = out_parts
            self.docked_tris = total_tris
        else:
            self._flight_parts = out_parts
            self.flight_tris = total_tris
        mode = "DOCKED+GEAR" if deployed_gear else "FLIGHT_ZEROG"
        print(
            f"[preview_orbital_v3] Loaded Wyvern V4.5 ({mode}): {len(out_parts)} parts, "
            f"{total_tris:,d} tris, {hi_x - lo_x:.2f}x{hi_y - lo_y:.2f}x{hi_z - lo_z:.2f}m",
            flush=True,
        )
        return out_parts

    def place(
        self,
        collection: bpy.types.Collection,
        loc: tuple[float, float, float],
        *,
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float = 1.0,
        deployed_gear: bool = True,
        tag: str = "WyvernV45",
    ) -> int:
        parts = self._load(deployed_gear=deployed_gear)
        if not parts:
            return 0
        rx, ry, rz = (math.radians(a) for a in rot_deg)
        root_m = (
            Matrix.Translation(Vector(loc))
            @ Euler((rx, ry, rz), "XYZ").to_matrix().to_4x4()
            @ Matrix.Scale(scale, 4)
        )
        for idx, (mesh, local_m) in enumerate(parts):
            obj = bpy.data.objects.new(f"{tag}_{idx:02d}", mesh)
            obj.matrix_world = root_m @ local_m
            collection.objects.link(obj)
        return self.docked_tris if deployed_gear else self.flight_tris


# ==============================================================================================
# 2. Deep-Space Starfield World + Colossal Curved Planet, Cloud Layer & Rayleigh Atmosphere Limb
# ==============================================================================================
def set_deep_space_world(
    scene: bpy.types.Scene,
    earthshine_rgb: tuple[float, float, float] = (0.09, 0.20, 0.38),
    earthshine_strength: float = 0.42,
) -> None:
    """Crisp pinpoint multi-scale starfield on Camera rays + cool planet-albedo earthshine on Indirect rays!"""
    world = bpy.data.worlds.new("Orb3SpaceWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (980, 0)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (740, 0)
    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (440, 260)

    # Indirect planetary earthshine fill so shadowed white composite & brushed titanium read richly!
    bg_fill = nt.nodes.new("ShaderNodeBackground")
    bg_fill.location = (440, -140)
    bg_fill.inputs["Color"].default_value = (*earthshine_rgb, 1.0)
    bg_fill.inputs["Strength"].default_value = earthshine_strength

    # Camera ray crisp deep-space starfield + faint galactic dust haze
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-920, 120)

    v_fine = nt.nodes.new("ShaderNodeTexVoronoi")
    v_fine.location = (-620, 280)
    v_fine.inputs["Scale"].default_value = 260.0
    nt.links.new(tc.outputs["Generated"], v_fine.inputs["Vector"])

    r_fine = nt.nodes.new("ShaderNodeValToRGB")
    r_fine.location = (-360, 280)
    r_fine.color_ramp.elements[0].position = 0.0
    r_fine.color_ramp.elements[0].color = (0.95, 0.96, 1.00, 1.0)
    r_fine.color_ramp.elements[1].position = 0.052
    r_fine.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(v_fine.outputs["Distance"], r_fine.inputs["Fac"])

    v_hero = nt.nodes.new("ShaderNodeTexVoronoi")
    v_hero.location = (-620, 20)
    v_hero.inputs["Scale"].default_value = 92.0
    nt.links.new(tc.outputs["Generated"], v_hero.inputs["Vector"])

    r_hero = nt.nodes.new("ShaderNodeValToRGB")
    r_hero.location = (-360, 20)
    r_hero.color_ramp.elements[0].position = 0.0
    r_hero.color_ramp.elements[0].color = (0.76, 0.88, 1.00, 1.0)
    r_hero.color_ramp.elements[1].position = 0.036
    r_hero.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(v_hero.outputs["Distance"], r_hero.inputs["Fac"])

    n_neb = nt.nodes.new("ShaderNodeTexNoise")
    n_neb.location = (-620, -240)
    n_neb.inputs["Scale"].default_value = 2.8
    n_neb.inputs["Detail"].default_value = 6.0
    n_neb.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Generated"], n_neb.inputs["Vector"])

    r_neb = nt.nodes.new("ShaderNodeValToRGB")
    r_neb.location = (-360, -240)
    r_neb.color_ramp.elements[0].position = 0.36
    r_neb.color_ramp.elements[0].color = (0.001, 0.002, 0.005, 1.0)
    r_neb.color_ramp.elements[1].position = 0.78
    r_neb.color_ramp.elements[1].color = (0.007, 0.012, 0.024, 1.0)
    nt.links.new(n_neb.outputs["Fac"], r_neb.inputs["Fac"])

    s_add1 = pbr._mix_rgba(nt, "ADD", 1.0, r_fine.outputs["Color"], r_hero.outputs["Color"], loc=(-60, 160), clamp_result=False)
    s_add2 = pbr._mix_rgba(nt, "ADD", 1.0, s_add1, r_neb.outputs["Color"], loc=(180, 120), clamp_result=False)

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.location = (440, 120)
    bg_cam.inputs["Strength"].default_value = 2.25
    nt.links.new(s_add2, bg_cam.inputs["Color"])

    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_fill.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])


def _make_planet_surface_mat(
    name: str,
    *,
    style: str = "terran_azure",
    sun_dir: tuple[float, float, float] = (-0.56, -0.45, 0.69),
) -> bpy.types.Material:
    """Analytical shader-lit curved planetary surface (100% immune to artificial station shadows!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1380, 0)
    em = nt.nodes.new("ShaderNodeEmission")
    em.location = (1140, 0)
    em.inputs["Strength"].default_value = 1.65 if style == "terran_azure" else 1.85
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1220, 0)

    # Analytical dot(N, sun_dir) for true planetary day/night terminator!
    svec = Vector(sun_dir).normalized()
    dot_s = nt.nodes.new("ShaderNodeVectorMath")
    dot_s.operation = "DOT_PRODUCT"
    dot_s.location = (-860, -480)
    dot_s.inputs[1].default_value = (svec.x, svec.y, svec.z)
    nt.links.new(geom.outputs["Normal"], dot_s.inputs[0])

    term = nt.nodes.new("ShaderNodeMapRange")
    term.location = (-600, -480)
    term.clamp = True
    term.interpolation_type = "SMOOTHSTEP"
    term.inputs["From Min"].default_value = -0.10 if style == "terran_azure" else -0.06
    term.inputs["From Max"].default_value = 0.44 if style == "terran_azure" else 0.36
    nt.links.new(dot_s.outputs["Value"], term.inputs["Value"])

    # Warm golden-crimson sunset terminator tint!
    tw_ramp = nt.nodes.new("ShaderNodeValToRGB")
    tw_ramp.location = (-600, -720)
    tr = tw_ramp.color_ramp
    tr.elements[0].position = 0.0
    tr.elements[0].color = (0.008, 0.015, 0.032, 1.0)
    e1 = tr.elements.new(0.18 if style == "terran_azure" else 0.26)
    e1.color = (0.88, 0.40, 0.16, 1.0) if style == "terran_azure" else (1.35, 0.36, 0.08, 1.0)
    if style == "sunset_terminator":
        e2 = tr.elements.new(0.46)
        e2.color = (1.15, 0.72, 0.38, 1.0)
    tr.elements[-1].position = 0.62 if style == "terran_azure" else 0.78
    tr.elements[-1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(term.outputs["Result"], tw_ramp.inputs["Fac"])

    # Rich multi-octave continents + deep sapphire ocean
    n_land = nt.nodes.new("ShaderNodeTexNoise")
    n_land.location = (-860, 280)
    n_land.inputs["Scale"].default_value = 3.8 if style == "terran_azure" else 4.6
    n_land.inputs["Detail"].default_value = 11.0
    n_land.inputs["Roughness"].default_value = 0.62
    n_land.inputs["Distortion"].default_value = 0.42
    nt.links.new(geom.outputs["Normal"], n_land.inputs["Vector"])

    ramp_surf = nt.nodes.new("ShaderNodeValToRGB")
    ramp_surf.location = (-500, 280)
    cr = ramp_surf.color_ramp
    if style == "terran_azure":
        cr.elements[0].position = 0.45
        cr.elements[0].color = (0.008, 0.055, 0.24, 1.0)
        c1 = cr.elements.new(0.51)
        c1.color = (0.018, 0.16, 0.40, 1.0)
        c2 = cr.elements.new(0.55)
        c2.color = (0.08, 0.23, 0.11, 1.0)
        c3 = cr.elements.new(0.65)
        c3.color = (0.42, 0.34, 0.22, 1.0)
        cr.elements[-1].position = 0.78
        cr.elements[-1].color = (0.78, 0.80, 0.84, 1.0)
    else:
        # Dramatic frontier arid-ochre canyon superworld with dark obsidian seas!
        cr.elements[0].position = 0.38
        cr.elements[0].color = (0.020, 0.055, 0.14, 1.0)
        c1 = cr.elements.new(0.49)
        c1.color = (0.28, 0.12, 0.05, 1.0)
        c2 = cr.elements.new(0.62)
        c2.color = (0.64, 0.34, 0.15, 1.0)
        cr.elements[-1].position = 0.78
        cr.elements[-1].color = (0.86, 0.62, 0.36, 1.0)
    nt.links.new(n_land.outputs["Fac"], ramp_surf.inputs["Fac"])

    # Swirling atmospheric jet-stream cloud belts baked subtly onto surface + separate outer cloud shell
    mp_cl = nt.nodes.new("ShaderNodeMapping")
    mp_cl.location = (-940, -100)
    mp_cl.inputs["Scale"].default_value = (1.9, 1.9, 4.4)
    nt.links.new(geom.outputs["Normal"], mp_cl.inputs["Vector"])

    n_cl = nt.nodes.new("ShaderNodeTexNoise")
    n_cl.location = (-700, -100)
    n_cl.inputs["Scale"].default_value = 3.8
    n_cl.inputs["Detail"].default_value = 11.0
    n_cl.inputs["Roughness"].default_value = 0.64
    n_cl.inputs["Distortion"].default_value = 1.85
    nt.links.new(mp_cl.outputs["Vector"], n_cl.inputs["Vector"])

    r_cl = nt.nodes.new("ShaderNodeValToRGB")
    r_cl.location = (-460, -100)
    r_cl.color_ramp.elements[0].position = 0.47 if style == "terran_azure" else 0.52
    r_cl.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    r_cl.color_ramp.elements[1].position = 0.74
    r_cl.color_ramp.elements[1].color = (0.94 if style == "terran_azure" else 0.72, 0.94, 0.94, 1.0)
    nt.links.new(n_cl.outputs["Fac"], r_cl.inputs["Fac"])

    cloud_rgb = (0.96, 0.98, 1.0, 1.0) if style == "terran_azure" else (0.95, 0.76, 0.56, 1.0)
    surf_and_cl = pbr._mix_rgba(nt, "MIX", r_cl.outputs["Color"], ramp_surf.outputs["Color"], cloud_rgb, loc=(-120, 160))

    # Apply analytical day/night terminator lighting + twilight scatter!
    lit = pbr._mix_rgba(nt, "MULTIPLY", 1.0, surf_and_cl, tw_ramp.outputs["Color"], loc=(180, 120), clamp_result=False)

    # Subtle glowing golden metropolitan city-light clusters on the night hemisphere!
    n_city = nt.nodes.new("ShaderNodeTexVoronoi")
    n_city.location = (-460, -960)
    n_city.inputs["Scale"].default_value = 54.0
    nt.links.new(geom.outputs["Normal"], n_city.inputs["Vector"])
    r_city = nt.nodes.new("ShaderNodeValToRGB")
    r_city.location = (-220, -960)
    r_city.color_ramp.elements[0].position = 0.0
    r_city.color_ramp.elements[0].color = (1.0, 0.72, 0.28, 1.0)
    r_city.color_ramp.elements[1].position = 0.085
    r_city.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(n_city.outputs["Distance"], r_city.inputs["Fac"])
    night_mask = pbr._map_range(nt, term.outputs["Result"], 0.0, 0.16, 0.55 if style == "terran_azure" else 0.18, 0.0, loc=(40, -820))
    lit_city = pbr._mix_rgba(nt, "ADD", night_mask, lit, r_city.outputs["Color"], loc=(420, 120), clamp_result=False)

    # Luminous Rayleigh atmospheric Fresnel rim scatter along the sunlit curved horizon!
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (220, -240)
    lw.inputs["Blend"].default_value = 0.24
    rim_r = nt.nodes.new("ShaderNodeValToRGB")
    rim_r.location = (440, -240)
    rim_r.color_ramp.elements[0].position = 0.34
    rim_r.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    rim_r.color_ramp.elements[1].position = 0.96
    rim_r.color_ramp.elements[1].color = (0.95, 0.95, 0.95, 1.0)
    nt.links.new(lw.outputs["Facing"], rim_r.inputs["Fac"])

    rim_lit = pbr._math(nt, "MULTIPLY", rim_r.outputs["Color"], term.outputs["Result"], loc=(680, -240))
    atmo_col = (0.24, 0.70, 1.45, 1.0) if style == "terran_azure" else (1.45, 0.54, 0.18, 1.0)
    final_col = pbr._mix_rgba(nt, "ADD", rim_lit, lit_city, atmo_col, loc=(880, 60), clamp_result=False)

    nt.links.new(final_col, em.inputs["Color"])
    return mat


def _make_atmosphere_halo_mat(
    name: str,
    *,
    style: str = "terran_azure",
    sun_dir: tuple[float, float, float] = (-0.56, -0.45, 0.69),
) -> bpy.types.Material:
    """Thin luminous outer Rayleigh atmospheric scatter shell hugging the curved planet limb."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (940, 0)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (700, 0)
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (380, 120)
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    em = nt.nodes.new("ShaderNodeEmission")
    em.location = (380, -120)
    if style == "terran_azure":
        em.inputs["Color"].default_value = (0.24, 0.72, 1.00, 1.0)
        em.inputs["Strength"].default_value = 4.2
    else:
        em.inputs["Color"].default_value = (1.00, 0.46, 0.14, 1.0)
        em.inputs["Strength"].default_value = 4.4

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-580, -240)
    svec = Vector(sun_dir).normalized()
    dot_s = nt.nodes.new("ShaderNodeVectorMath")
    dot_s.operation = "DOT_PRODUCT"
    dot_s.location = (-340, -240)
    dot_s.inputs[1].default_value = (svec.x, svec.y, svec.z)
    nt.links.new(geom.outputs["Normal"], dot_s.inputs[0])

    sun_mask = nt.nodes.new("ShaderNodeMapRange")
    sun_mask.location = (-100, -240)
    sun_mask.clamp = True
    sun_mask.interpolation_type = "SMOOTHSTEP"
    sun_mask.inputs["From Min"].default_value = -0.16
    sun_mask.inputs["From Max"].default_value = 0.34
    nt.links.new(dot_s.outputs["Value"], sun_mask.inputs["Value"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-580, 80)
    lw.inputs["Blend"].default_value = 0.24
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-300, 80)
    ramp.color_ramp.elements[0].position = 0.36
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ep = ramp.color_ramp.elements.new(0.78)
    ep.color = (0.82, 0.82, 0.82, 1.0)
    ramp.color_ramp.elements[-1].position = 1.0
    ramp.color_ramp.elements[-1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])

    fac = pbr._math(nt, "MULTIPLY", ramp.outputs["Color"], sun_mask.outputs["Result"], loc=(180, 20))
    nt.links.new(fac, mix_sh.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def add_curved_planet(
    collection: bpy.types.Collection,
    *,
    center: tuple[float, float, float],
    radius: float = 2800.0,
    style: str = "terran_azure",
    sun_dir: tuple[float, float, float] = (-0.56, -0.45, 0.69),
    tag: str = "Planet",
) -> list[bpy.types.Object]:
    """Creates a colossal smooth curved planet sphere + seamless thin luminous Rayleigh atmospheric halo."""
    objs: list[bpy.types.Object] = []
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=128, v_segments=64, radius=radius)
    m_p = bpy.data.meshes.new(f"{tag}_Surface")
    bm.to_mesh(m_p)
    bm.free()
    m_p.polygons.foreach_set("use_smooth", [True] * len(m_p.polygons))
    m_p.materials.append(_make_planet_surface_mat(f"MAT_{tag}_Surf_{style}", style=style, sun_dir=sun_dir))
    op = bpy.data.objects.new(f"{tag}_Surface", m_p)
    op.location = Vector(center)
    op.visible_shadow = False
    collection.objects.link(op)
    objs.append(op)

    # Seamless outer luminous Rayleigh atmospheric scatter shell (1.015x radius -> zero gap!)
    bm2 = bmesh.new()
    bmesh.ops.create_uvsphere(bm2, u_segments=112, v_segments=56, radius=radius * 1.015)
    m_a = bpy.data.meshes.new(f"{tag}_Atmo")
    bm2.to_mesh(m_a)
    bm2.free()
    m_a.polygons.foreach_set("use_smooth", [True] * len(m_a.polygons))
    m_a.materials.append(_make_atmosphere_halo_mat(f"MAT_{tag}_Atmo_{style}", style=style, sun_dir=sun_dir))
    oa = bpy.data.objects.new(f"{tag}_Atmo", m_a)
    oa.location = Vector(center)
    oa.visible_shadow = False
    collection.objects.link(oa)
    objs.append(oa)
    return objs


def _make_holo_laser_mat(name: str, rgb: tuple[float, float, float], strength: float = 12.0, opacity: float = 0.85) -> bpy.types.Material:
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
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1.0)
    em.inputs["Strength"].default_value = strength
    mix1 = nt.nodes.new("ShaderNodeMixShader")
    mix1.inputs["Fac"].default_value = opacity
    nt.links.new(transp.outputs["BSDF"], mix1.inputs[1])
    nt.links.new(em.outputs["Emission"], mix1.inputs[2])
    mix2 = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix2.inputs["Fac"])
    nt.links.new(mix1.outputs["Shader"], mix2.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix2.inputs[2])
    nt.links.new(mix2.outputs["Shader"], out.inputs["Surface"])
    return mat


def add_docking_laser_corridor(
    collection: bpy.types.Collection,
    name: str,
    p_start: tuple[float, float, float],
    p_end: tuple[float, float, float],
    half_w: float = 11.0,
    half_h: float = 7.0,
    n_hoops: int = 5,
    cyan_rgb: tuple[float, float, float] = (0.12, 0.92, 1.00),
    red_rgb: tuple[float, float, float] = (1.00, 0.14, 0.08),
) -> bpy.types.Object:
    """Razor-thin glowing red/cyan aerospace approach laser rails & octagonal guidance gates."""
    v0, v1 = Vector(p_start), Vector(p_end)
    axis = v1 - v0
    u = axis.normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(u.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    rx = u.cross(ref).normalized()
    ry = rx.cross(u).normalized()

    bm = bmesh.new()

    def _seg(a: Vector, b_pt: Vector, rad: float, mi: int) -> None:
        d = b_pt - a
        ln = d.length
        if ln < 1e-4:
            return
        mid = (a + b_pt) * 0.5
        q = Vector((0.0, 0.0, 1.0)).rotation_difference(d.normalized())
        m = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
        res = bmesh.ops.create_cone(bm, cap_ends=False, cap_tris=False, segments=8, radius1=rad, radius2=rad, depth=ln, matrix=m)
        vset = set(res["verts"])
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = mi

    for sx in (-1.0, 1.0):
        _seg(v0 + rx * (sx * half_w) - ry * (half_h * 0.6), v1 + rx * (sx * half_w * 1.15) - ry * (half_h * 0.6), 0.10, 0)
        _seg(v0 + rx * (sx * half_w) + ry * (half_h * 0.6), v1 + rx * (sx * half_w * 1.15) + ry * (half_h * 0.6), 0.085, 1)

    ch = 0.30
    oct_2d = [(-1 + ch, -1), (1 - ch, -1), (1, -1 + ch), (1, 1 - ch), (1 - ch, 1), (-1 + ch, 1), (-1, 1 - ch), (-1, -1 + ch)]
    for i in range(n_hoops):
        t = (i + 0.45) / n_hoops
        c = v0.lerp(v1, t)
        sw = half_w * (1.0 + 0.15 * t)
        sh = half_h * (1.0 + 0.10 * t)
        pts = [c + rx * (px * sw) + ry * (py * sh) for px, py in oct_2d]
        for k in range(8):
            _seg(pts[k], pts[(k + 1) % 8], 0.10 if i == 0 else 0.075, 0 if k in (0, 4, 1, 5) else 1)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(_make_holo_laser_mat(f"MAT_LaserC_{name}", (0.04, 0.86, 1.00), strength=5.4, opacity=0.84))
    mesh.materials.append(_make_holo_laser_mat(f"MAT_LaserR_{name}", (1.00, 0.06, 0.03), strength=5.8, opacity=0.86))
    mesh.shade_smooth()
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow = False
    collection.objects.link(obj)
    return obj


# ==============================================================================================
# 3. Render, Camera, Scene & Lighting Helpers (OPTIX RT + OPENIMAGEDENOISE GPU + hide_glossy!)
# ==============================================================================================
def clear_scene_keep_caches(scene: bpy.types.Scene) -> None:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(scene.collection.children):
        scene.collection.children.unlink(col)
    for col in list(bpy.data.collections):
        if col.users == 0:
            bpy.data.collections.remove(col)
    for cam in list(bpy.data.cameras):
        if cam.users == 0:
            bpy.data.cameras.remove(cam)
    for lgt in list(bpy.data.lights):
        if lgt.users == 0:
            bpy.data.lights.remove(lgt)


def configure_render(
    scene: bpy.types.Scene,
    width: int = 1600,
    height: int = 900,
    samples: int = 96,
    exposure: float = 0.05,
) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.014
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.volume_bounces = 0
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 26.0) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("Orb3Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.12
    cam_data.clip_end = 15000.0
    cam_obj = bpy.data.objects.new("Orb3Cam", cam_data)
    cam_obj.location = Vector(eye)
    cam_obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


def add_light(
    collection: bpy.types.Collection,
    name: str,
    ltype: str,
    loc,
    energy: float,
    color=(1.0, 1.0, 1.0),
    rot_deg=(0.0, 0.0, 0.0),
    size: float = 1.0,
    size_y: float | None = None,
    angle_deg: float = 0.60,
    spot_deg: float = 78.0,
    spot_blend: float = 0.45,
    hide_glossy: bool = False,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, type=ltype)
    ldata.energy = energy
    ldata.color = color
    if ltype == "AREA":
        if size_y is not None:
            ldata.shape = "RECTANGLE"
            ldata.size = size
            ldata.size_y = size_y
        else:
            ldata.size = size
    elif ltype == "POINT":
        ldata.shadow_soft_size = size
    elif ltype == "SPOT":
        ldata.shadow_soft_size = size
        ldata.spot_size = math.radians(spot_deg)
        ldata.spot_blend = spot_blend
    elif ltype == "SUN":
        ldata.angle = math.radians(angle_deg)
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = Vector(loc)
    lobj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    if hide_glossy:
        lobj.visible_camera = False
        lobj.visible_glossy = False
        lobj.visible_transmission = False
    collection.objects.link(lobj)
    return lobj


def aim_light(obj: bpy.types.Object, target) -> None:
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def build_selective_micro_caches() -> tuple[dict[str, bpy.types.Mesh], dict[str, bpy.types.Material]]:
    """Builds ONLY the needed `micro_kit`, `micro_kit_variants`, and `micro_kit_frontier` meshes once!"""
    t0 = time.time()
    aero_mats = mk.build_theme_materials(
        "megacity_vesper", climate="none", climate_amount=0.0, wealth=0.92, wear=0.14,
    )
    aero_mats["mk_armor_hull"] = pbr.get_layered_material(
        "ORB3_MK_pearl", "interior_plaster", tint=(0.90, 0.92, 0.96),
        climate="none", climate_amount=0.0, wealth=0.92, wear=0.14, uv_scale=0.55,
        triplanar=True, rough_bias=-0.18, metallic_override=0.12, bump_strength=0.22,
    )

    base_ids = [
        "mk_warren_truss_4m",
        "mk_gusset_node_cluster",
        "mk_pipe_bundle_4m",
        "mk_gantry_trolley_hoist",
        "mk_floodlight_bank",
        "mk_laser_beacon_arm",
        "mk_holo_sign_housing",
        "mk_deck_strobe_bollard",
        "mk_taxiway_guide_strip",
        "mk_catwalk_grate_4m",
        "mk_safety_rail_4m",
        "mk_stair_flight_4m",
        "mk_int_ergo_chair",
        "mk_int_grate_trench_4m",
        "mk_int_pipe_chase_bay",
        "mk_int_wall_cabinet",
        "mk_int_seam_rib_pillar",
        "mk_int_holo_pedestal",
        "mk_cryo_sphere_cluster",
        "mk_radiator_fin_bank",
        "mk_comms_dish_assembly",
        "mk_phased_radar_panel",
        "mk_sensor_mast_tall",
    ]
    cache = mk.build_micro_kit_cache(aero_mats, part_ids=base_ids, export_dir=None, verbose=False)

    # Selective `micro_kit_variants` (`core_luxury` for Galleria + `industrial_heavy` for Drydock!)
    wanted_variants = [
        # core_luxury (Orbital Galleria!)
        "mk_int_tactical_console__core_luxury",
        "mk_int_bulkhead_frame__core_luxury",
        "mk_maint_balcony_4m__core_luxury",
        "mk_floodlight_bank__core_luxury",
        "mk_warren_truss_4m__core_luxury",
        "mk_comms_dish_assembly__core_luxury",
        # industrial_heavy (Capital Drydock & Control Gallery!)
        "mk_int_tactical_console__industrial_heavy",
        "mk_armor_panel_4m__industrial_heavy",
        "mk_maint_balcony_4m__industrial_heavy",
        "mk_int_bulkhead_frame__industrial_heavy",
        "mk_warren_truss_4m__industrial_heavy",
        "mk_floodlight_bank__industrial_heavy",
    ]
    v_mats = {
        "core_luxury": mkv.build_variant_materials("core_luxury"),
        "industrial_heavy": mkv.build_variant_materials("industrial_heavy"),
    }
    for vid in wanted_variants:
        spec = mkv.VARIANT_BY_ID[vid]
        vb = mkv.VariantBuilder(vid)
        spec["builder"](vb)
        cache[vid] = vb.finish(v_mats[spec["culture"]])

    # Selective `micro_kit_frontier` (Courtyard bonsai planter, civic benches, transit totems, cargo!)
    f_mats = mkf.build_theme_materials("megacity_vesper")
    f_ids = [
        "mkf_sculpted_planter_tree",
        "mkf_civic_planter_bench_4m",
        "mkf_transit_totem_holo",
        "mkf_glass_balustrade_4m",
        "mkf_strapped_cargo_cluster",
    ]
    f_cache = mkf.build_micro_kit_frontier_cache(f_mats, part_ids=f_ids, export_dir=None, verbose=False)
    cache.update(f_cache)

    print(
        f"[preview_orbital_v3] Selective micro caches ready: {len(cache)} parts "
        f"(23 micro_kit + 12 micro_kit_variants + 5 micro_kit_frontier) in {time.time() - t0:.1f}s",
        flush=True,
    )
    return cache, aero_mats


# ==============================================================================================
# 4. SHOT 1: Colossal 600m Core-World Orbital Hub & Capital Drydock Above Curved Planet
# ==============================================================================================
def render_shot_1_orbital_hub_hero(
    scene: bpy.types.Scene,
    orb_cache: dict[str, bpy.types.Mesh],
    mk_cache: dict[str, bpy.types.Mesh],
    aero_mats: dict[str, bpy.types.Material],
    wyverns: WyvernOrbitalCache,
    samples: int,
) -> float:
    t0 = time.time()
    clear_scene_keep_caches(scene)
    configure_render(scene, 1600, 900, samples=samples, exposure=0.06)
    set_deep_space_world(scene, earthshine_rgb=(0.10, 0.24, 0.48), earthshine_strength=0.45)

    col = bpy.data.collections.new("Shot1_OrbitalHubHero")
    scene.collection.children.link(col)
    asm = mk.MicroAssembler(mk_cache, collection=col, mat_overrides=aero_mats)
    ind_asm = mk.MicroAssembler(mk_cache, collection=col)

    # 1. Core-World 600m Orbital Station Megastructure Assembly
    # Axial Command Monolith (Z = -60..+60m) + Dorsal Comms Needle (Z = +60..+150m) + Ventral Fusion Reactor (Z = -124..-60m)
    o3.stamp_orb3(orb_cache, "orb3_axial_command_core_120m", loc=(0.0, 0.0, 0.0), collection=col)
    o3.stamp_orb3(orb_cache, "orb3_comms_sensor_needle_90m", loc=(0.0, 0.0, +59.5), collection=col)
    o3.stamp_orb3(orb_cache, "orb3_fusion_reactor_bulb_64m", loc=(0.0, 0.0, -59.5), collection=col)

    # Full 440m-Diameter White-Composite Centrifuge Habitat Ring (4 seamless 90-deg arcs!)
    for deg in (0.0, 90.0, 180.0, 270.0):
        o3.stamp_orb3(orb_cache, "orb3_habitat_ring_arc_90deg", loc=(0.0, 0.0, 0.0), rot_deg=(0.0, 0.0, deg), collection=col)

    # 4 Structural 140m Radial Spokes connecting Axial Collar (R=52m) -> Ring Knuckles (R=192m) flush!
    for loc_sp, rdeg in (
        ((+52.0, 0.0, 0.0),   0.0),
        ((0.0, +52.0, 0.0),  90.0),
        ((-52.0, 0.0, 0.0), 180.0),
        ((0.0, -52.0, 0.0), 270.0),
    ):
        o3.stamp_orb3(orb_cache, "orb3_radial_spoke_truss_140m", loc=loc_sp, rot_deg=(0.0, 0.0, rdeg), collection=col)

    # Colossal 110m Open-Frame Capital Drydock Cradle mounted cleanly under South Spoke (Y = -80, Z = -38m)!
    o3.stamp_orb3(orb_cache, "orb3_capital_drydock_cradle_110m", loc=(0.0, -80.0, -38.0), collection=col)
    # Bespoke hand-crafted vertical structural neck trusses tying drydock dorsal spine cleanly into South Spoke!
    for ty in (-64.0, -84.0, -104.0):
        ind_asm.stamp("mk_warren_truss_4m__industrial_heavy", loc=(0.0, ty, -14.0), rot_deg=(0.0, 90.0, 0.0), scale=(3.6, 2.4, 2.4))
        asm.stamp("mk_gusset_node_cluster", loc=(0.0, ty, -21.0), scale=3.2)

    # Twin Monumental 140m Solar-Thermal Radiator Wings (upper + lower pairs, canted toward orbital sun!)
    o3.stamp_orb3(orb_cache, "orb3_solar_thermal_wing_140m", loc=(+23.0, 0.0, +31.0), rot_deg=(24.0, 0.0, 0.0), collection=col)
    o3.stamp_orb3(orb_cache, "orb3_solar_thermal_wing_140m", loc=(-23.0, 0.0, +31.0), rot_deg=(24.0, 0.0, 180.0), collection=col)
    o3.stamp_orb3(orb_cache, "orb3_solar_thermal_wing_140m", loc=(+20.0, 0.0, -40.0), rot_deg=(-22.0, 0.0, -18.0), scale=0.82, collection=col)
    o3.stamp_orb3(orb_cache, "orb3_solar_thermal_wing_140m", loc=(-20.0, 0.0, -40.0), rot_deg=(-22.0, 0.0, 198.0), scale=0.82, collection=col)

    # Twin Sweeping 80m Cantilevered Docking Piers in the open foreground quadrants (SE & SW, Z = +16m)!
    o3.stamp_orb3(orb_cache, "orb3_cantilever_docking_arm_80m", loc=(+28.0, -28.0, +16.0), rot_deg=(0.0, 0.0, -135.0), collection=col)
    o3.stamp_orb3(orb_cache, "orb3_cantilever_docking_arm_80m", loc=(-28.0, -28.0, +16.0), rot_deg=(0.0, 0.0, +135.0), collection=col)

    # Twin Insulated Gold-Foil Fuel Depot Pods mounted symmetrically in rear quadrants (NE & NW, Z = -18m)!
    o3.stamp_orb3(orb_cache, "orb3_fuel_depot_pod_48m", loc=(+48.0, +48.0, -18.0), rot_deg=(0.0, 0.0, +45.0), collection=col)
    o3.stamp_orb3(orb_cache, "orb3_fuel_depot_pod_48m", loc=(-48.0, +48.0, -18.0), rot_deg=(0.0, 0.0, -45.0), collection=col)

    # Concentrated `micro_kit` + `core_luxury` radomes & floodlights around the docking crown & piers
    for sx in (-1.0, 1.0):
        ind_asm.stamp("mk_comms_dish_assembly__core_luxury", loc=(sx * 26.0, -26.0, +25.0), rot_deg=(0.0, 0.0, sx * -35.0), scale=2.4)
        asm.stamp("mk_phased_radar_panel", loc=(sx * 16.0, -16.0, +46.5), rot_deg=(0.0, 0.0, sx * -40.0), scale=2.2)

    # 2. Razor-Sharp Red/Cyan Holographic Docking Approach Laser Corridors!
    add_docking_laser_corridor(col, "DrydockApproachLasers", (0.0, -138.0, -38.0), (0.0, -260.0, -38.0), half_w=16.5, half_h=10.5, n_hoops=5)
    add_docking_laser_corridor(col, "Pad1ApproachLasers", (+84.0, -84.0, +18.0), (+145.0, -145.0, +24.0), half_w=9.5, half_h=5.5, n_hoops=4)
    add_docking_laser_corridor(col, "Pad2ApproachLasers", (-84.0, -84.0, +18.0), (-145.0, -145.0, +24.0), half_w=9.5, half_h=5.5, n_hoops=4)

    # 3. Real Sculpted Wyvern V4.5 Starships (1 Docked on Pad 2 w/ Gear, 1 Approaching cleanly in Space, 1 Inside Drydock!)
    wyverns.place(col, (-71.84, -71.84, +16.06), rot_deg=(0.0, 0.0, -45.0), scale=1.0, deployed_gear=True, tag="Wyvern_DockedPad2")
    # Approaching Wyvern banking cleanly in foreground-left against deep-space/horizon contrast!
    wyverns.place(col, (-142.0, -238.0, +48.0), rot_deg=(+6.0, -16.0, -135.0), scale=1.25, deployed_gear=False, tag="Wyvern_Approaching")
    # Third Wyvern cradled inside the illuminated Capital Drydock!
    wyverns.place(col, (0.0, -82.0, -38.5), rot_deg=(0.0, 0.0, 180.0), scale=1.0, deployed_gear=False, tag="Wyvern_InDrydock")

    # 4. Colossal Glowing Curved Planet + Electric Rayleigh Atmosphere Limb curving across LOWER HALF
    #    leaving 45% crisp starry deep space above so axial monolith & comms needle silhouette heroically!
    sun_dir = (-0.64, -0.44, 0.63)
    add_curved_planet(
        col,
        center=(+560.0, +3380.0, -3720.0),
        radius=2980.0,
        style="terran_azure",
        sun_dir=sun_dir,
        tag="CorePlanet",
    )

    # 5. Crisp High-Contrast Orbital Sunlight + Cool Blue Planet-Albedo Earthshine Fill + Drydock Bay Lights
    sun = add_light(col, "OrbitalSun", "SUN", (-400, -300, 400), energy=6.4, color=(1.00, 0.96, 0.91), angle_deg=0.55)
    aim_light(sun, (0.0, 0.0, 0.0))
    earth = add_light(col, "PlanetEarthshine", "SUN", (400, 600, -500), energy=1.55, color=(0.24, 0.58, 1.00), angle_deg=42.0)
    aim_light(earth, (0.0, 0.0, 0.0))
    add_light(col, "DrydockGlowA", "POINT", (0.0, -82.0, -32.0), energy=7.5e6, color=(1.00, 0.86, 0.66), size=10.0)
    add_light(col, "ReactorBlueGlow", "POINT", (0.0, 0.0, -90.0), energy=9.0e6, color=(0.18, 0.84, 1.00), size=12.0)

    # Heroic wide orbital framing: upper axial monolith + dorsal comms needle soar into starry deep space!
    set_camera(scene, eye=(-290.0, -460.0, +126.0), target=(+8.0, -10.0, -8.0), lens=28.0)

    out_jpg = os.path.join(OUT_DIR, "orb3_1_orbital_hub_planet_hero.jpg")
    scene.render.filepath = out_jpg
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    print(f"[preview_orbital_v3] Shot 1 rendered -> {out_jpg} ({dt:.1f}s)", flush=True)
    return dt


# ==============================================================================================
# 5. SHOT 2: Dramatic Closeup Inside Open 110m Capital Drydock Cradle w/ Wyvern V4.5
# ==============================================================================================
def render_shot_2_capital_drydock_closeup(
    scene: bpy.types.Scene,
    orb_cache: dict[str, bpy.types.Mesh],
    mk_cache: dict[str, bpy.types.Mesh],
    aero_mats: dict[str, bpy.types.Material],
    wyverns: WyvernOrbitalCache,
    samples: int,
) -> float:
    t0 = time.time()
    clear_scene_keep_caches(scene)
    configure_render(scene, 1600, 900, samples=samples, exposure=0.08)
    set_deep_space_world(scene, earthshine_rgb=(0.10, 0.24, 0.46), earthshine_strength=0.40)

    col = bpy.data.collections.new("Shot2_CapitalDrydockCloseup")
    scene.collection.children.link(col)
    asm = mk.MicroAssembler(mk_cache, collection=col, mat_overrides=aero_mats)
    ind_asm = mk.MicroAssembler(mk_cache, collection=col)

    # 1. Hero 110m Capital Drydock Cradle at origin (open interior bay: X=-20..+20, Y=-55..+55, Z=-14..+14!)
    o3.stamp_orb3(orb_cache, "orb3_capital_drydock_cradle_110m", loc=(0.0, 0.0, 0.0), collection=col)

    # 2. Concentrated `industrial_heavy` `micro_kit_variants` & `micro_kit` hardware along the drydock flanks!
    for ay in (-33.0, -16.5, 0.0, +16.5, +33.0):
        for sx in (-1.0, 1.0):
            # Pipe-Carrier Trusses & Valve-Manifold Decks lining the service gantries!
            ind_asm.stamp("mk_warren_truss_4m__industrial_heavy", loc=(sx * 19.6, ay, -5.8), rot_deg=(0.0, 0.0, 90.0), scale=(2.4, 1.35, 1.45))
            ind_asm.stamp("mk_maint_balcony_4m__industrial_heavy", loc=(sx * 20.6, ay - 6.0, -2.5), rot_deg=(0.0, 0.0, -90.0 * sx), scale=1.35)
            # Smelter Floodlight Banks aimed inward onto the suspended Wyvern V4.5!
            ind_asm.stamp("mk_floodlight_bank__industrial_heavy", loc=(sx * 18.8, ay + 5.5, +7.8), rot_deg=(0.0, 180.0, -90.0 * sx), scale=1.65)
            asm.stamp("mk_pipe_bundle_4m", loc=(sx * 20.8, ay, +5.0), rot_deg=(0.0, 0.0, 90.0), scale=1.85)
    # Suspended overhead bridge-crane trolley hoists + foreground `HANGAR BAY 01` signage!
    asm.stamp("mk_gantry_trolley_hoist", loc=(-4.5, -10.0, +10.2), scale=2.2)
    asm.stamp("mk_gantry_trolley_hoist", loc=(+5.5, +14.0, +10.2), scale=2.0)
    asm.stamp("mk_holo_sign_housing", loc=(+17.5, -16.5, +4.8), rot_deg=(0.0, 0.0, -90.0), scale=2.4)
    asm.stamp("mk_holo_sign_housing", loc=(0.0, +16.5, +10.8), scale=2.6)
    # Foreground flank industrial Pipe-Manifold Wall + cargo staging cluster on left walkway
    ind_asm.stamp("mk_armor_panel_4m__industrial_heavy", loc=(-20.6, -24.0, -2.2), rot_deg=(0.0, 0.0, +90.0), scale=1.35)
    ind_asm.stamp("mkf_strapped_cargo_cluster", loc=(-19.2, -21.0, -2.4), scale=1.15)

    # Crisp red/cyan approach lasers guiding out the far +Y open portal into deep space!
    add_docking_laser_corridor(col, "DrydockExitLasers", (0.0, +56.0, 0.0), (0.0, +165.0, 0.0), half_w=15.0, half_h=9.0, n_hoops=4)

    # 3. Massive Station Habitat Ring Arc & Solar Wing visible sweeping majestically outside the open cradle!
    o3.stamp_orb3(orb_cache, "orb3_habitat_ring_arc_90deg", loc=(-65.0, +235.0, +58.0), rot_deg=(8.0, -6.0, -112.0), collection=col)
    o3.stamp_orb3(orb_cache, "orb3_solar_thermal_wing_140m", loc=(+38.0, +115.0, +42.0), rot_deg=(18.0, 12.0, 15.0), scale=0.85, collection=col)

    # 4. HERO SHIP: Real Sculpted Wyvern V4.5 Suspended in Zero-G Inside the Open Capital Drydock!
    # Nose points along local -Y -> rot_z = -24 deg points heroically toward front-left camera in 3/4 profile!
    wyverns.place(col, (+0.8, -4.5, -1.2), rot_deg=(+4.0, -7.0, -26.0), scale=1.08, deployed_gear=False, tag="Wyvern_DrydockHero")

    # 5. Colossal Glowing Blue Planet Curving Dramatically Behind the Open Drydock Arches w/ Starry Space Above!
    sun_dir = (-0.58, -0.40, 0.71)
    add_curved_planet(
        col,
        center=(+460.0, +3150.0, -3150.0),
        radius=2950.0,
        style="terran_azure",
        sun_dir=sun_dir,
        tag="DrydockPlanet",
    )

    # 6. Dramatic High-Contrast Orbital Sun + Warm Drydock Floodlights + Cool Azure Planet Back-Rim!
    sun = add_light(col, "DrydockSun", "SUN", (-300, -240, 320), energy=5.8, color=(1.00, 0.96, 0.90), angle_deg=0.65)
    aim_light(sun, (0.0, 0.0, 0.0))
    earth = add_light(col, "DrydockEarthshine", "SUN", (250, 500, -450), energy=1.65, color=(0.24, 0.62, 1.00), angle_deg=35.0)
    aim_light(earth, (0.0, 0.0, 0.0))
    # Focused floodlight beams raking across the sculpted Wyvern V4.5 hull & mag-clamp arms!
    fl1 = add_light(col, "BayFloodLeft", "SPOT", (-12.0, -16.5, +9.2), energy=2.6e5, color=(1.00, 0.90, 0.74), size=1.4, spot_deg=68.0)
    aim_light(fl1, (+0.8, -4.5, -1.2))
    fl2 = add_light(col, "BayFloodRight", "SPOT", (+12.0, +16.5, +9.2), energy=2.2e5, color=(0.80, 0.92, 1.00), size=1.6, spot_deg=72.0)
    aim_light(fl2, (+0.8, -4.5, -1.2))
    add_light(col, "BayAmberWork", "POINT", (+10.5, -15.5, -1.8), energy=4.5e4, color=(1.00, 0.56, 0.14), size=0.8)
    add_light(col, "BayCyanFill", "POINT", (-11.0, +4.0, -6.5), energy=5.5e4, color=(0.18, 0.86, 1.00), size=2.2)

    set_camera(scene, eye=(-13.8, -32.5, +3.6), target=(+1.6, +3.0, -0.4), lens=23.0)

    out_jpg = os.path.join(OUT_DIR, "orb3_2_capital_drydock_wyvern_scale.jpg")
    scene.render.filepath = out_jpg
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    print(f"[preview_orbital_v3] Shot 2 rendered -> {out_jpg} ({dt:.1f}s)", flush=True)
    return dt


# ==============================================================================================
# 6. SHOT 3: Navigable Orbital Spaceport Galleria & Star-Observation Concourse Interior
# ==============================================================================================
def render_shot_3_orbital_galleria_interior(
    scene: bpy.types.Scene,
    orb_cache: dict[str, bpy.types.Mesh],
    mk_cache: dict[str, bpy.types.Mesh],
    aero_mats: dict[str, bpy.types.Material],
    wyverns: WyvernOrbitalCache,
    samples: int,
) -> float:
    t0 = time.time()
    clear_scene_keep_caches(scene)
    configure_render(scene, 1600, 900, samples=samples, exposure=0.12)
    set_deep_space_world(scene, earthshine_rgb=(0.10, 0.22, 0.42), earthshine_strength=0.35)

    col = bpy.data.collections.new("Shot3_OrbitalGalleriaInterior")
    scene.collection.children.link(col)
    lux_asm = mk.MicroAssembler(mk_cache, collection=col)
    asm = mk.MicroAssembler(mk_cache, collection=col, mat_overrides=aero_mats)

    # 1. Soaring 36m x 22m x 14m White-Composite & Gold Aerospace Galleria Concourse Shell!
    o3.stamp_orb3(orb_cache, "orb3_galleria_concourse_interior_36m", loc=(0.0, 0.0, 0.0), collection=col)

    # 2. Concentrated `core_luxury` `micro_kit_variants` Interior Dressing!
    # Executive Flight Check-In Desk (`PRT-03` / `NAV-01` screens) + sculpted matte ergonomic chairs!
    lux_asm.stamp("mk_int_tactical_console__core_luxury", loc=(-5.8, +2.6, 0.0), rot_deg=(0.0, 0.0, -32.0), scale=1.12)
    asm.stamp("mk_int_ergo_chair", loc=(-4.95, +1.55, 0.0), rot_deg=(0.0, 0.0, 152.0), scale=1.02)
    lux_asm.stamp("mk_int_tactical_console__core_luxury", loc=(+7.4, +1.8, 0.0), rot_deg=(0.0, 0.0, +38.0), scale=1.08)
    asm.stamp("mk_int_ergo_chair", loc=(+6.55, +0.85, 0.0), rot_deg=(0.0, 0.0, -142.0), scale=1.02)

    # Civic Glass Portals framing departure airlock gates along rear & side concourse!
    lux_asm.stamp("mk_int_bulkhead_frame__core_luxury", loc=(-11.5, -10.55, 0.0), rot_deg=(0.0, 0.0, 180.0), scale=1.18)
    lux_asm.stamp("mk_int_bulkhead_frame__core_luxury", loc=(+3.5, -10.55, 0.0), rot_deg=(0.0, 0.0, 180.0), scale=1.18)
    # Elevated Mezzanine Glass VIP Balconies & Executive Lounge Desks!
    lux_asm.stamp("mk_maint_balcony_4m__core_luxury", loc=(-6.0, -5.2, 4.70), rot_deg=(0.0, 0.0, 180.0), scale=1.15)
    lux_asm.stamp("mk_maint_balcony_4m__core_luxury", loc=(+6.0, -5.2, 4.70), rot_deg=(0.0, 0.0, 180.0), scale=1.15)
    lux_asm.stamp("mk_int_tactical_console__core_luxury", loc=(0.0, -7.8, 4.72), rot_deg=(0.0, 0.0, 180.0), scale=1.05)
    # Civic Aero Uplights sculpting the towering curved white-composite arch ribs!
    for ux in (-11.6, -5.6, +5.6, +11.6):
        lux_asm.stamp("mk_floodlight_bank__core_luxury", loc=(ux, +9.4, 0.0), rot_deg=(0.0, 0.0, 180.0), scale=0.82)

    # 3. `micro_kit_frontier` Ornamental Bonsai Lounge Planters, Civic Seating & `PRT-03` Transit Totems!
    # Hero sculptural courtyard bonsai planter tree framed dramatically in mid-center concourse!
    lux_asm.stamp("mkf_sculpted_planter_tree", loc=(+1.6, +4.2, 0.0), rot_deg=(0.0, 0.0, 24.0), scale=1.42)
    lux_asm.stamp("mkf_sculpted_planter_tree", loc=(-12.6, +5.2, 0.0), rot_deg=(0.0, 0.0, -35.0), scale=1.18)
    # Sculpted curved stone-and-titanium observation benches facing the curved panoramic planet vista!
    lux_asm.stamp("mkf_civic_planter_bench_4m", loc=(+1.6, +7.6, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=1.05)
    lux_asm.stamp("mkf_civic_planter_bench_4m", loc=(-8.4, +7.6, 0.0), rot_deg=(0.0, 0.0, -10.0), scale=1.05)
    # Crisp `PRT-03 // FLIGHT DEPARTURES` freestanding wayfinding transit totems!
    lux_asm.stamp("mkf_transit_totem_holo", loc=(-2.2, -1.2, 0.0), rot_deg=(0.0, 0.0, -26.0), scale=1.18)
    lux_asm.stamp("mkf_transit_totem_holo", loc=(+10.8, +5.8, 0.0), rot_deg=(0.0, 0.0, +42.0), scale=1.15)

    # 4. BREATHTAKING EXTERIOR SPACE VISTA FRAMED THROUGH THE FLOOR-TO-CELLING CURVED PANORAMIC DOME (+Y > +12m)!
    # Giant curved 440m pearl-white centrifuge habitat ring sweeping cleanly across the upper dome vista!
    o3.stamp_orb3(orb_cache, "orb3_habitat_ring_arc_90deg", loc=(-24.0, +252.0, +30.0), rot_deg=(12.0, -8.0, -118.0), collection=col)
    # Real sculpted Wyvern V4.5 gliding 100% unobstructed right past the panoramic dome in zero-G!
    wyverns.place(col, (+3.5, +46.0, +6.5), rot_deg=(+6.0, -15.0, +64.0), scale=1.02, deployed_gear=False, tag="Wyvern_GalleriaFlyby")

    # Colossal curved blue planet + seamless Rayleigh atmosphere filling the lower/mid dome w/ starry space above!
    sun_dir = (-0.52, -0.42, 0.74)
    add_curved_planet(
        col,
        center=(+320.0, +2680.0, -2640.0),
        radius=3000.0,
        style="terran_azure",
        sun_dir=sun_dir,
        tag="GalleriaPlanet",
    )

    # 5. Lighting Hygiene: ALL Interior Lights use `hide_glossy=True` -> ZERO white reflection orbs on dome glass!
    sun = add_light(col, "GalleriaOrbitalSun", "SUN", (-320, +120, 260), energy=5.4, color=(1.00, 0.96, 0.90), angle_deg=0.70)
    aim_light(sun, (0.0, +40.0, +4.0))
    add_light(col, "GalleriaCeilA", "AREA", (-7.0, -2.0, 12.2), energy=2.8e4, color=(1.00, 0.95, 0.88), size=8.0, size_y=7.0, hide_glossy=True)
    add_light(col, "GalleriaCeilB", "AREA", (+6.5, -2.0, 12.2), energy=2.6e4, color=(1.00, 0.95, 0.88), size=8.0, size_y=7.0, hide_glossy=True)
    add_light(col, "GalleriaFrontFill", "AREA", (0.0, +6.0, 8.8), energy=1.6e4, color=(0.76, 0.90, 1.00), size=14.0, size_y=4.0, rot_deg=(-25.0, 0.0, 0.0), hide_glossy=True)
    sp_tree = add_light(col, "BonsaiKey", "SPOT", (+0.5, +0.5, 9.5), energy=2.2e4, color=(1.00, 0.94, 0.82), size=1.2, spot_deg=54.0, hide_glossy=True)
    aim_light(sp_tree, (+1.6, +4.2, +1.5))
    sp_desk = add_light(col, "DeskKey", "SPOT", (-8.5, -1.0, 7.5), energy=1.6e4, color=(0.94, 0.96, 1.00), size=1.0, spot_deg=58.0, hide_glossy=True)
    aim_light(sp_desk, (-5.8, +2.6, +1.0))

    # Sweeping architectural camera framing Executive Desk, PRT-03 Totem, Bonsai Planters, Arch Ribs, VIP Stair & Unobstructed Wyvern + Planet!
    set_camera(scene, eye=(-13.6, -6.2, +2.60), target=(+1.6, +11.5, +4.1), lens=19.5)

    out_jpg = os.path.join(OUT_DIR, "orb3_3_orbital_galleria_interior.jpg")
    scene.render.filepath = out_jpg
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    print(f"[preview_orbital_v3] Shot 3 rendered -> {out_jpg} ({dt:.1f}s)", flush=True)
    return dt


# ==============================================================================================
# 7. SHOT 4: Navigable Drydock Control & Engineering Gallery Looking Onto Floodlit Wyvern V4.5
# ==============================================================================================
def render_shot_4_drydock_control_gallery(
    scene: bpy.types.Scene,
    orb_cache: dict[str, bpy.types.Mesh],
    mk_cache: dict[str, bpy.types.Mesh],
    aero_mats: dict[str, bpy.types.Material],
    wyverns: WyvernOrbitalCache,
    samples: int,
) -> float:
    t0 = time.time()
    clear_scene_keep_caches(scene)
    configure_render(scene, 1600, 900, samples=samples, exposure=0.10)
    set_deep_space_world(scene, earthshine_rgb=(0.09, 0.22, 0.42), earthshine_strength=0.38)

    col = bpy.data.collections.new("Shot4_DrydockControlGallery")
    scene.collection.children.link(col)
    ind_asm = mk.MicroAssembler(mk_cache, collection=col)
    asm = mk.MicroAssembler(mk_cache, collection=col, mat_overrides=aero_mats)

    # 1. Navigable 28m x 16m x 10m Drydock Control & Engineering Gallery Shell!
    o3.stamp_orb3(orb_cache, "orb3_drydock_engineering_interior_28m", loc=(0.0, 0.0, 0.0), collection=col)

    # 2. Concentrated `industrial_heavy` `micro_kit_variants` + `micro_kit` Interior Hardware!
    # Three `Refinery/Engineering Control Desks` (`ENG-02`/`NAV-01`/`PRT-03` screens!) + matte `canvas_tarp` chairs!
    ind_asm.stamp("mk_int_tactical_console__industrial_heavy", loc=(-4.4, +2.6, 0.16), rot_deg=(0.0, 0.0, -28.0), scale=1.06)
    asm.stamp("mk_int_ergo_chair", loc=(-3.75, +1.55, 0.16), rot_deg=(0.0, 0.0, 158.0), scale=1.04)

    ind_asm.stamp("mk_int_tactical_console__industrial_heavy", loc=(+1.8, +4.4, 0.16), rot_deg=(0.0, 0.0, +8.0), scale=1.04)
    asm.stamp("mk_int_ergo_chair", loc=(+1.95, +3.25, 0.16), rot_deg=(0.0, 0.0, -170.0), scale=1.02)

    ind_asm.stamp("mk_int_tactical_console__industrial_heavy", loc=(+7.2, +2.8, 0.16), rot_deg=(0.0, 0.0, +36.0), scale=1.02)
    asm.stamp("mk_int_ergo_chair", loc=(+6.45, +1.85, 0.16), rot_deg=(0.0, 0.0, -140.0), scale=1.02)

    # Center-left Holographic Drydock Alignment Pedestal + 3D Steel-Grate Floor Trenches!
    asm.stamp("mk_int_holo_pedestal", loc=(-0.8, +0.2, 0.16), rot_deg=(0.0, 0.0, 16.0), scale=1.05)
    for tx in (-7.2, +7.2):
        for ty in (-1.5, +2.5):
            asm.stamp("mk_int_grate_trench_4m", loc=(tx, ty, 0.02), rot_deg=(0.0, 0.0, 90.0))

    # Left & Right Industrial Side Walls: `Pipe-Manifold Walls`, `Hazard Airlock Portal`, `Valve-Manifold Deck`!
    ind_asm.stamp("mk_armor_panel_4m__industrial_heavy", loc=(-13.5, +4.2, 0.0), rot_deg=(0.0, 0.0, +90.0), scale=1.08)
    ind_asm.stamp("mk_armor_panel_4m__industrial_heavy", loc=(-13.5, +0.2, 0.0), rot_deg=(0.0, 0.0, +90.0), scale=1.08)
    ind_asm.stamp("mk_int_bulkhead_frame__industrial_heavy", loc=(-13.4, -3.8, 0.0), rot_deg=(0.0, 0.0, +90.0), scale=1.08)
    ind_asm.stamp("mk_armor_panel_4m__industrial_heavy", loc=(+13.5, +4.6, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=1.05)
    ind_asm.stamp("mk_maint_balcony_4m__industrial_heavy", loc=(-9.2, -4.1, 4.22), rot_deg=(0.0, 0.0, 180.0), scale=1.08)
    ind_asm.stamp("mk_maint_balcony_4m__industrial_heavy", loc=(+4.0, -4.1, 4.22), rot_deg=(0.0, 0.0, 180.0), scale=1.08)
    asm.stamp("mk_int_pipe_chase_bay", loc=(-13.2, +6.6, 0.0), rot_deg=(0.0, 0.0, +90.0))
    asm.stamp("mk_int_wall_cabinet", loc=(+13.2, -2.5, 0.0), rot_deg=(0.0, 0.0, -90.0))

    # 3. FLOODLIT CAPITAL DRYDOCK CRADLE & 100% UNOBSTRUCTED WYVERN V4.5 DIRECTLY OUTSIDE THE CANTED WINDOW!
    # Placed at (+12, +66, +6.2) rotated -26 deg so our camera looks STRAIGHT INTO the open illuminated
    # drydock bay mouth along its sweeping curved white/titanium arches (ZERO flank wall blocking or clipping!).
    # Exact bay centerline at Y_local = -24m:
    #   dir(-Y_local) = (-sin(26), -cos(26)) = (-0.4384, -0.8988)
    #   center = (12 - 24*0.4384, 66 - 24*0.8988, 6.2) = (+1.48, +44.43, +6.2) -> >9m clear on every side!
    o3.stamp_orb3(orb_cache, "orb3_capital_drydock_cradle_110m", loc=(+12.0, +66.0, +6.2), rot_deg=(0.0, 0.0, -26.0), collection=col)
    wyverns.place(col, (+1.5, +44.4, +5.8), rot_deg=(+4.0, -8.0, -14.0), scale=1.08, deployed_gear=False, tag="Wyvern_ControlView")

    # Colossal curved blue planet limb & seamless Rayleigh atmosphere glowing behind the open drydock cradle!
    sun_dir = (-0.56, -0.40, 0.72)
    add_curved_planet(
        col,
        center=(+420.0, +2840.0, -2740.0),
        radius=2950.0,
        style="terran_azure",
        sun_dir=sun_dir,
        tag="ControlPlanet",
    )

    # 4. Crisp Lighting: ALL Interior Lights use `hide_glossy=True` -> ZERO white glare orbs on canted glass!
    sun = add_light(col, "ExtDrydockSun", "SUN", (-280, -180, 260), energy=6.2, color=(1.00, 0.96, 0.90), angle_deg=0.60)
    aim_light(sun, (+1.5, +44.4, +5.8))
    ext_fl1 = add_light(col, "ExtBayFloodA", "SPOT", (-10.0, +26.0, +16.0), energy=5.8e5, color=(1.00, 0.90, 0.72), size=1.8, spot_deg=68.0)
    aim_light(ext_fl1, (+1.5, +44.4, +5.8))
    ext_fl2 = add_light(col, "ExtBayFloodB", "SPOT", (+16.0, +28.0, +15.0), energy=4.5e5, color=(0.76, 0.92, 1.00), size=1.8, spot_deg=68.0)
    aim_light(ext_fl2, (+1.5, +44.4, +5.8))
    add_light(col, "IntOverheadA", "AREA", (-4.5, +1.0, 8.4), energy=9.5e3, color=(0.82, 0.92, 1.00), size=5.0, size_y=4.0, hide_glossy=True)
    add_light(col, "IntOverheadB", "AREA", (+4.8, +1.0, 8.4), energy=8.0e3, color=(1.00, 0.88, 0.72), size=5.0, size_y=4.0, hide_glossy=True)
    add_light(col, "IntAmberWork", "POINT", (-8.5, +2.0, 3.6), energy=5.0e3, color=(1.00, 0.58, 0.16), size=1.2, hide_glossy=True)
    add_light(col, "IntCyanHolo", "POINT", (-0.8, +0.2, 2.2), energy=3.2e3, color=(0.14, 0.90, 1.00), size=0.8, hide_glossy=True)

    set_camera(scene, eye=(-9.6, -3.2, +2.55), target=(+1.2, +28.0, +4.6), lens=20.0)

    out_jpg = os.path.join(OUT_DIR, "orb3_4_drydock_control_gallery.jpg")
    scene.render.filepath = out_jpg
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    print(f"[preview_orbital_v3] Shot 4 rendered -> {out_jpg} ({dt:.1f}s)", flush=True)
    return dt


# ==============================================================================================
# 8. SHOT 5: Small-Scale ~95m Frontier Orbital Relay & Fuel Waystation Against Sunset Terminator
# ==============================================================================================
def render_shot_5_frontier_orbital_relay(
    scene: bpy.types.Scene,
    orb_cache: dict[str, bpy.types.Mesh],
    mk_cache: dict[str, bpy.types.Mesh],
    wyverns: WyvernOrbitalCache,
    samples: int,
) -> float:
    t0 = time.time()
    clear_scene_keep_caches(scene)
    configure_render(scene, 1600, 900, samples=samples, exposure=0.08)
    set_deep_space_world(scene, earthshine_rgb=(0.16, 0.14, 0.28), earthshine_strength=0.38)

    col = bpy.data.collections.new("Shot5_FrontierOrbitalRelay")
    scene.collection.children.link(col)

    frontier_orb_mats = o3.build_orb3_materials("frontier_relay")
    ind_asm = mk.MicroAssembler(mk_cache, collection=col)
    f_mk_mats = mk.build_theme_materials("military_sherman", climate="none", climate_amount=0.0, wealth=0.68, wear=0.36)
    asm = mk.MicroAssembler(mk_cache, collection=col, mat_overrides=f_mk_mats)

    # 1. Compact Monolithic 52m Frontier Orbital Relay Core (exact same aerospace grammar scaled down!)
    o3.stamp_orb3(orb_cache, "orb3_frontier_relay_core_52m", loc=(0.0, 0.0, 0.0), mat_overrides=frontier_orb_mats, collection=col)

    # 2. Compact Rear Gold-Foil Propellant Depot Pod docked cleanly onto +Y collar -> Total length ~95m!
    o3.stamp_orb3(
        orb_cache, "orb3_fuel_depot_pod_48m",
        loc=(0.0, +27.0, -3.5), rot_deg=(0.0, 0.0, 90.0), scale=0.64,
        mat_overrides=frontier_orb_mats, collection=col,
    )
    # Bespoke hand-crafted connecting docking truss bridge tying fuel depot cleanly into relay core!
    ind_asm.stamp("mk_warren_truss_4m__industrial_heavy", loc=(0.0, +13.2, -3.5), rot_deg=(0.0, 0.0, 90.0), scale=(1.5, 1.4, 1.4))

    # 3. Concentrated `micro_kit` + `industrial_heavy` dressing on the cantilevered docking pad & relay mast!
    for sx in (-1.0, 1.0):
        ind_asm.stamp("mk_floodlight_bank__industrial_heavy", loc=(sx * 9.8, -23.0, -2.9), rot_deg=(0.0, 0.0, sx * -32.0), scale=1.25)
        asm.stamp("mk_laser_beacon_arm", loc=(sx * 8.6, -46.8, -3.4), scale=1.55)
        asm.stamp("mk_cryo_sphere_cluster", loc=(sx * 7.2, +10.0, -12.0), rot_deg=(0.0, 0.0, sx * 45.0), scale=1.65)
    asm.stamp("mk_phased_radar_panel", loc=(-6.5, +13.5, +13.2), rot_deg=(0.0, 0.0, 22.0), scale=1.5)
    asm.stamp("mk_sensor_mast_tall", loc=(+5.2, +11.8, +14.8), scale=1.85)

    # Crisp red/cyan laser approach guide corridor projecting out from the cantilevered octagonal pad!
    add_docking_laser_corridor(col, "RelayPadLasers", (0.0, -48.5, -2.5), (0.0, -115.0, +2.0), half_w=8.5, half_h=4.6, n_hoops=4)

    # 4. HERO DOCKED SHIP: Real Sculpted Wyvern V4.5 Parked on Deployed Landing Gear on the Octagonal Pad!
    # Pad top is at (0, -33.5, Z = -3.18m)
    wyverns.place(col, (0.0, -33.5, -3.16), rot_deg=(0.0, 0.0, -155.0), scale=0.92, deployed_gear=True, tag="Wyvern_RelayPad")

    # 5. Dramatic Sunset Planetary Terminator Backdrop (fiery amber-crimson sunset limb curving diagonally
    #    across lower half while crisp starry deep space silhouettes the upper relay mast & glowing radiators!)
    sun_dir = (-0.82, +0.34, +0.46)
    add_curved_planet(
        col,
        center=(+1080.0, +3020.0, -3140.0),
        radius=2880.0,
        style="sunset_terminator",
        sun_dir=sun_dir,
        tag="FrontierPlanet",
    )

    # 6. Dramatic Grazing Golden-Sunset Orbital Sunlight + Cool Sapphire Space Fill + Warm Pad Beacons!
    sun = add_light(col, "SunsetOrbitalSun", "SUN", (-320, +160, +180), energy=6.8, color=(1.00, 0.74, 0.44), angle_deg=0.65)
    aim_light(sun, (0.0, -10.0, 0.0))
    fill = add_light(col, "FrontierSpaceFill", "SUN", (+220, -320, -200), energy=1.45, color=(0.24, 0.52, 0.96), angle_deg=40.0)
    aim_light(fill, (0.0, -10.0, 0.0))
    pad_key = add_light(col, "RelayPadSpot", "SPOT", (-12.0, -20.0, +8.0), energy=2.2e5, color=(1.00, 0.90, 0.74), size=1.4, spot_deg=65.0)
    aim_light(pad_key, (0.0, -33.5, -2.0))
    add_light(col, "RelayRadiatorWarm", "POINT", (0.0, 0.0, +6.0), energy=1.2e5, color=(1.00, 0.30, 0.06), size=3.5)

    # Full unclipped silhouette capturing dorsal relay dish + red strobe, glowing radiators, gold fuel pod & docked Wyvern!
    set_camera(scene, eye=(-76.0, -104.0, +24.0), target=(+1.5, -6.0, +6.0), lens=28.0)

    out_jpg = os.path.join(OUT_DIR, "orb3_5_frontier_orbital_relay_small.jpg")
    scene.render.filepath = out_jpg
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    print(f"[preview_orbital_v3] Shot 5 rendered -> {out_jpg} ({dt:.1f}s)", flush=True)
    return dt


# ==============================================================================================
# Main CLI Entrypoint (Builds 12 GLBs + Renders All 5 1600x900 96-Sample Cycles OptiX Shots!)
# ==============================================================================================
def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build & render Orbital Station & Capital Drydock v3 on NVIDIA L4 GPU.")
    parser.add_argument("--samples", type=int, default=96)
    parser.add_argument("--shots", default="1,2,3,4,5", help="Comma-separated shot indices to render (1..5).")
    parser.add_argument("--skip-export", action="store_true", help="Skip re-exporting the 12 GLBs.")
    args = parser.parse_args(argv)

    want_shots = {int(s.strip()) for s in args.shots.split(",") if s.strip()}
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    t_all = time.time()
    orb_cache, _, manifest = o3.build_orb3_kit_cache(
        theme="core_aerospace",
        export_dir=(None if args.skip_export else OUT_DIR),
        verbose=True,
    )
    mk_cache, aero_mats = build_selective_micro_caches()
    wyverns = WyvernOrbitalCache()

    timings: dict[str, float] = {}
    if 1 in want_shots:
        timings["orb3_1_orbital_hub_planet_hero.jpg"] = render_shot_1_orbital_hub_hero(scene, orb_cache, mk_cache, aero_mats, wyverns, args.samples)
    if 2 in want_shots:
        timings["orb3_2_capital_drydock_wyvern_scale.jpg"] = render_shot_2_capital_drydock_closeup(scene, orb_cache, mk_cache, aero_mats, wyverns, args.samples)
    if 3 in want_shots:
        timings["orb3_3_orbital_galleria_interior.jpg"] = render_shot_3_orbital_galleria_interior(scene, orb_cache, mk_cache, aero_mats, wyverns, args.samples)
    if 4 in want_shots:
        timings["orb3_4_drydock_control_gallery.jpg"] = render_shot_4_drydock_control_gallery(scene, orb_cache, mk_cache, aero_mats, wyverns, args.samples)
    if 5 in want_shots:
        timings["orb3_5_frontier_orbital_relay_small.jpg"] = render_shot_5_frontier_orbital_relay(scene, orb_cache, mk_cache, wyverns, args.samples)

    total_s = time.time() - t_all
    report = {
        "kit": "orbital_v3",
        "samples": args.samples,
        "resolution": [1600, 900],
        "module_count": manifest["module_count"],
        "total_unique_tris": manifest["total_unique_tris"],
        "render_timings_s": {k: round(v, 2) for k, v in timings.items()},
        "total_wall_s": round(total_s, 2),
    }
    print(f"[preview_orbital_v3] ALL DONE in {total_s:.1f}s | {json.dumps(report)}", flush=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Track S1B-V5.5 Master Build, Export & Photorealistic Cycles OptiX Showcase Renderer (`Halcyon V5.5` + `Bastion V5.5`).

Usage (run on LIVE AWS NVIDIA L4 GPU via Tools/cloud_gpu.py):
    python3 Tools/cloud_gpu.py blender Tools/blender/ship_kits/preview_ships_s1b.py \
      --sync-out SourceAssets/generated/ships_v5

Produces strictly inside SourceAssets/generated/ships_v5/:
  - halcyon_v5/halcyon_v5.glb + halcyon_v5_report.json
  - halcyon_v5/halcyon_v5_1_hero_3q_exterior.jpg              (Crisp raking daylight starport tarmac 3/4 hero)
  - halcyon_v5/halcyon_v5_2_aft_drives_and_profile.jpg       (Pure side profile + low-3/4 stern drives & ramp)
  - halcyon_v5/halcyon_v5_3_bridge_and_engineering_interior.jpg
  - bastion_v5/bastion_v5.glb + bastion_v5_report.json
  - bastion_v5/bastion_v5_1_hero_3q_capital_carrier.jpg      (Hard-sun high-orbit over soft planet limb)
  - bastion_v5/bastion_v5_2_aft_capital_engines_and_hangar.jpg
  - bastion_v5/bastion_v5_3_capital_bridge_and_reactor_hall.jpg
  - ships_s1b_master_sheet_6up.jpg

All JPEGs are strictly <= 1400x1000 and < 460 KB.
"""

from __future__ import annotations

import math
import os
import sys
import tempfile
import time
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402
from ship_kits.build_bastion_v5 import BASTION_OUT_DIR, build_bastion_v5_scene  # noqa: E402
from ship_kits.build_halcyon_v5 import HALCYON_OUT_DIR, build_halcyon_v5_scene  # noqa: E402
from ship_kits.preview_tessel_yards_kit import (  # noqa: E402
    add_area_light,
    add_camera,
    add_point_light,
    clear_objects,
    fit_rgb_u8,
    render_to_u8,
    save_jpeg_under_limit,
)
from ship_kits.ship_materials_lib import (  # noqa: E402
    _draw_text,
    _fill_rect,
    build_tessel_yards_materials,
)

SHIPS_V5_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v5")


# ---------------------------------------------------------------------------
# Cycles Configuration & Photorealistic Lighting / Environment Worlds
# ---------------------------------------------------------------------------
def configure_ship_cycles(
    scene: bpy.types.Scene,
    width: int,
    height: int,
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
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        try:
            scene.view_settings.look = "AgX - Medium High Contrast"
        except Exception:
            pass


def set_daylight_tarmac_world(
    scene: bpy.types.Scene,
    horizon=(0.78, 0.83, 0.88),
    mid_sky=(0.50, 0.63, 0.78),
    zenith=(0.28, 0.44, 0.66),
    ground=(0.34, 0.34, 0.32),
    strength: float = 2.55,
) -> None:
    """Realistic luminous pale overcast-blue/hazy outdoor planetary daylight sky (Edwards AFB / Andor starport!)."""
    world = bpy.data.worlds.get("S1BDaylightWorld") or bpy.data.worlds.new("S1BDaylightWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = -0.05
    mr.inputs["From Max"].default_value = 0.58

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (*ground, 1.0)
    e1 = cr.elements.new(0.10)
    e1.color = (*horizon, 1.0)
    e2 = cr.elements.new(0.42)
    e2.color = (*mid_sky, 1.0)
    cr.elements[1].position = 0.90
    cr.elements[1].color = (*zenith, 1.0)

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def set_high_orbit_world(
    scene: bpy.types.Scene,
    horizon=(0.048, 0.078, 0.125),
    zenith=(0.0025, 0.0038, 0.0075),
    nadir=(0.024, 0.044, 0.076),
    strength: float = 0.65,
    stars: bool = True,
) -> None:
    """Dead-serious realistic high-orbit space sky (deep space black + subtle cool planet-albedo nadir + crisp pinpoint stars)."""
    world = bpy.data.worlds.get("S1BOrbitalWorld") or bpy.data.worlds.new("S1BOrbitalWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = -0.55
    mr.inputs["From Max"].default_value = 0.32

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*nadir, 1.0)
    e1 = ramp.color_ramp.elements.new(0.45)
    e1.color = (*horizon, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (*zenith, 1.0)

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])

    if stars:
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 440.0
        nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])

        sr = nt.nodes.new("ShaderNodeValToRGB")
        sr.color_ramp.elements[0].position = 0.0
        sr.color_ramp.elements[0].color = (0.94, 0.96, 1.0, 1.0)
        sr.color_ramp.elements[1].position = 0.020
        sr.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
        nt.links.new(vor.outputs["Distance"], sr.inputs["Fac"])

        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "ADD"
        mix.inputs[0].default_value = 0.85
        nt.links.new(ramp.outputs["Color"], mix.inputs[6])
        nt.links.new(sr.outputs["Color"], mix.inputs[7])
        nt.links.new(mix.outputs[2], bg.inputs["Color"])
    else:
        nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])

    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


# ---------------------------------------------------------------------------
# Realistic Staging Props (Matte Weathered Concrete Starport Tarmac + Orbital Planet Limb)
# ---------------------------------------------------------------------------
def _make_matte_tarmac_material(name: str = "S1B_MatteStarportTarmac") -> bpy.types.Material:
    """Dead-matte weathered concrete/titanium starport apron (Roughness 0.82-0.95, Coat=0.0!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.roughness = 0.88
    mat.metallic = 0.0
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.0

    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Large-scale concrete airport apron slabs (16m joints, subtle seams — ZERO bathroom tile grid!)
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 0.055
    brick.inputs["Mortar Size"].default_value = 0.004
    brick.inputs["Mortar Smooth"].default_value = 0.35
    brick.inputs["Color1"].default_value = (0.35, 0.355, 0.345, 1.0)
    brick.inputs["Color2"].default_value = (0.31, 0.315, 0.308, 1.0)
    brick.inputs["Mortar"].default_value = (0.19, 0.195, 0.19, 1.0)
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.065
    n_macro.inputs["Detail"].default_value = 8.0
    n_macro.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 3.8
    n_fine.inputs["Detail"].default_value = 7.0
    n_fine.inputs["Roughness"].default_value = 0.78
    nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])

    grime_ramp = nt.nodes.new("ShaderNodeValToRGB")
    grime_ramp.color_ramp.elements[0].position = 0.28
    grime_ramp.color_ramp.elements[0].color = (0.64, 0.64, 0.62, 1.0)
    grime_ramp.color_ramp.elements[1].position = 0.75
    grime_ramp.color_ramp.elements[1].color = (1.12, 1.10, 1.06, 1.0)
    nt.links.new(n_macro.outputs["Fac"], grime_ramp.inputs["Fac"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.blend_type = "MULTIPLY"
    mix_col.clamp_result = True
    mix_col.inputs[0].default_value = 0.75
    nt.links.new(brick.outputs["Color"], mix_col.inputs[6])
    nt.links.new(grime_ramp.outputs["Color"], mix_col.inputs[7])

    # Subtle thruster soot blast scorch mark centered behind Halcyon's stern drives (around X=-26)
    sub_pos = nt.nodes.new("ShaderNodeVectorMath")
    sub_pos.operation = "DISTANCE"
    sub_pos.inputs[1].default_value = (-26.0, 0.0, 0.0)
    nt.links.new(tc.outputs["Object"], sub_pos.inputs[0])

    scorch_rng = nt.nodes.new("ShaderNodeMapRange")
    scorch_rng.clamp = True
    scorch_rng.inputs["From Min"].default_value = 3.5
    scorch_rng.inputs["From Max"].default_value = 18.0
    scorch_rng.inputs["To Min"].default_value = 0.56
    scorch_rng.inputs["To Max"].default_value = 1.0
    nt.links.new(sub_pos.outputs["Value"], scorch_rng.inputs["Value"])

    mix_scorch = nt.nodes.new("ShaderNodeMix")
    mix_scorch.data_type = "RGBA"
    mix_scorch.blend_type = "MULTIPLY"
    mix_scorch.clamp_result = True
    mix_scorch.inputs[0].default_value = 0.85
    nt.links.new(mix_col.outputs[2], mix_scorch.inputs[6])
    nt.links.new(scorch_rng.outputs["Result"], mix_scorch.inputs[7])
    nt.links.new(mix_scorch.outputs[2], bsdf.inputs["Base Color"])

    # Strictly matte concrete roughness (0.82 .. 0.95 — ZERO mirror reflection!)
    r_rng = nt.nodes.new("ShaderNodeMapRange")
    r_rng.clamp = True
    r_rng.inputs["From Min"].default_value = 0.25
    r_rng.inputs["From Max"].default_value = 0.75
    r_rng.inputs["To Min"].default_value = 0.82
    r_rng.inputs["To Max"].default_value = 0.95
    nt.links.new(n_macro.outputs["Fac"], r_rng.inputs["Value"])
    nt.links.new(r_rng.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(n_fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_faded_paint_mat(name: str, rgb: tuple[float, float, float]) -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.88
        bsdf.inputs["Metallic"].default_value = 0.0
        if bsdf.inputs.get("Specular IOR Level") is not None:
            bsdf.inputs["Specular IOR Level"].default_value = 0.18
        if bsdf.inputs.get("Coat Weight") is not None:
            bsdf.inputs["Coat Weight"].default_value = 0.0
    return mat


def spawn_starport_tarmac_pad(scene: bpy.types.Scene, z_ground: float = -2.85) -> list[bpy.types.Object]:
    """Spawns a realistic dead-matte weathered concrete starport tarmac apron under Halcyon V5.5."""
    created: list[bpy.types.Object] = []
    tarmac_mat = _make_matte_tarmac_material()
    line_ochre = _make_faded_paint_mat("S1B_TarmacPaintOchre", (0.50, 0.42, 0.22))
    line_chalk = _make_faded_paint_mat("S1B_TarmacPaintChalk", (0.58, 0.57, 0.54))

    # Expansive matte starport tarmac ground plane reaching cleanly to horizon
    bpy.ops.mesh.primitive_plane_add(size=720.0, location=(0.0, 0.0, z_ground))
    ground = bpy.context.active_object
    ground.name = "_S1B_Staging_TarmacGround"
    ground.data.materials.append(tarmac_mat)
    created.append(ground)

    # Subtle faded painted starport landing box boundary lines & centerline tick marks (0.012m flush above slab)
    def _strip(nm: str, loc, sx: float, sy: float, mat):
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(loc[0], loc[1], z_ground + 0.012))
        ob = bpy.context.active_object
        ob.name = nm
        ob.scale = (sx, sy, 1.0)
        ob.data.materials.append(mat)
        created.append(ob)

    # Faded octagonal/rectangular landing bay perimeter stripes around Halcyon's footprint
    for sy in (-17.5, +17.5):
        _strip(f"_S1B_Staging_BayLine_{sy}", (0.0, sy, 0.0), 66.0, 0.42, line_ochre)
        _strip(f"_S1B_Staging_BaySub_{sy}",  (0.0, sy + (1.2 if sy > 0 else -1.2), 0.0), 62.0, 0.16, line_chalk)
    for sx in (-33.0, +33.0):
        _strip(f"_S1B_Staging_EndLine_{sx}", (sx, 0.0, 0.0), 0.42, 35.4, line_ochre)
    for cx in (-26.0, -14.0, -2.0, +10.0, +22.0):
        _strip(f"_S1B_Staging_CenterTick_{cx}", (cx, 0.0, 0.0), 4.2, 0.28, line_chalk)

    return created


def spawn_orbital_planet_limb(scene: bpy.types.Scene) -> list[bpy.types.Object]:
    """Spawns a huge self-lit photorealistic curved planetary limb far below Bastion (ZERO ship shadow on planet!)."""
    mat_name = "S1B_OrbitalPlanetLimb_V2"
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        mat = bpy.data.materials.new(name=mat_name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        emi = nt.nodes.new("ShaderNodeEmission")
        emi.inputs["Strength"].default_value = 1.05

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        tc = nt.nodes.new("ShaderNodeTexCoord")

        # Lambertian day/terminator shading driven cleanly by orbital sun direction (never casts/receives ship shadow!)
        sun_dot = nt.nodes.new("ShaderNodeVectorMath")
        sun_dot.operation = "DOT_PRODUCT"
        sun_dot.inputs[1].default_value = (0.58, -0.58, 0.56)
        nt.links.new(geom.outputs["Normal"], sun_dot.inputs[0])

        term_rng = nt.nodes.new("ShaderNodeMapRange")
        term_rng.clamp = True
        term_rng.inputs["From Min"].default_value = -0.15
        term_rng.inputs["From Max"].default_value = 0.72
        term_rng.inputs["To Min"].default_value = 0.03
        term_rng.inputs["To Max"].default_value = 1.0
        nt.links.new(sun_dot.outputs["Value"], term_rng.inputs["Value"])

        # Swirling continental clouds + deep orbital ocean palette
        n_cloud = nt.nodes.new("ShaderNodeTexNoise")
        n_cloud.inputs["Scale"].default_value = 4.5
        n_cloud.inputs["Detail"].default_value = 10.0
        n_cloud.inputs["Roughness"].default_value = 0.64
        nt.links.new(tc.outputs["Object"], n_cloud.inputs["Vector"])

        cloud_ramp = nt.nodes.new("ShaderNodeValToRGB")
        cloud_ramp.color_ramp.elements[0].position = 0.36
        cloud_ramp.color_ramp.elements[0].color = (0.04, 0.075, 0.135, 1.0)
        e1 = cloud_ramp.color_ramp.elements.new(0.54)
        e1.color = (0.14, 0.20, 0.28, 1.0)
        cloud_ramp.color_ramp.elements[1].position = 0.74
        cloud_ramp.color_ramp.elements[1].color = (0.52, 0.58, 0.64, 1.0)
        nt.links.new(n_cloud.outputs["Fac"], cloud_ramp.inputs["Fac"])

        lit_surf = nt.nodes.new("ShaderNodeMix")
        lit_surf.data_type = "RGBA"
        lit_surf.blend_type = "MULTIPLY"
        lit_surf.clamp_result = True
        lit_surf.inputs[0].default_value = 1.0
        nt.links.new(cloud_ramp.outputs["Color"], lit_surf.inputs[6])
        nt.links.new(term_rng.outputs["Result"], lit_surf.inputs[7])

        # Soft glowing Rayleigh blue-white atmospheric horizon limb!
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.30
        limb_ramp = nt.nodes.new("ShaderNodeValToRGB")
        limb_ramp.color_ramp.elements[0].position = 0.52
        limb_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        limb_ramp.color_ramp.elements[1].position = 0.95
        limb_ramp.color_ramp.elements[1].color = (0.34, 0.56, 0.84, 1.0)
        nt.links.new(lw.outputs["Facing"], limb_ramp.inputs["Fac"])

        add_atm = nt.nodes.new("ShaderNodeMix")
        add_atm.data_type = "RGBA"
        add_atm.blend_type = "ADD"
        add_atm.clamp_result = True
        add_atm.inputs[0].default_value = 0.85
        nt.links.new(lit_surf.outputs[2], add_atm.inputs[6])
        nt.links.new(limb_ramp.outputs["Color"], add_atm.inputs[7])

        nt.links.new(add_atm.outputs[2], emi.inputs["Color"])
        nt.links.new(emi.outputs["Emission"], out.inputs["Surface"])

    # Far below & behind carrier so curved planetary horizon frames lower quarter cleanly!
    bpy.ops.mesh.primitive_uv_sphere_add(segments=72, ring_count=36, radius=2800.0, location=(-520.0, 1150.0, -3180.0))
    planet = bpy.context.active_object
    planet.name = "_S1B_Staging_PlanetLimb"
    bpy.ops.object.shade_smooth()
    planet.data.materials.append(mat)
    try:
        planet.visible_shadow = False
    except Exception:
        pass
    return [planet]


def remove_staging_objects(objs: list[bpy.types.Object]) -> None:
    for ob in objs:
        try:
            me = ob.data if ob.type == "MESH" else None
            bpy.data.objects.remove(ob, do_unlink=True)
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Light & Composition Helpers
# ---------------------------------------------------------------------------
def _mute_light_orbs(light_obj: bpy.types.Object) -> bpy.types.Object:
    for attr in ("visible_glossy", "visible_transmission", "visible_camera"):
        if hasattr(light_obj, attr):
            try:
                setattr(light_obj, attr, False)
            except Exception:
                pass
    return light_obj


def add_int_area(scene: bpy.types.Scene, name: str, pos, target, energy: float, color, size: float, size_y: float | None = None) -> bpy.types.Object:
    return _mute_light_orbs(add_area_light(scene, name, pos, target, energy=energy, color=color, size=size, size_y=size_y))


def add_int_point(scene: bpy.types.Scene, name: str, pos, energy: float, color, radius: float = 0.35) -> bpy.types.Object:
    return _mute_light_orbs(add_point_light(scene, name, pos, energy=energy, color=color, radius=radius))


def add_sun_light(
    scene: bpy.types.Scene,
    name: str,
    direction_from: tuple[float, float, float],
    energy: float = 5.4,
    color=(1.0, 0.97, 0.92),
    angle_deg: float = 0.85,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle_deg)
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    v = Vector(direction_from)
    lo.location = v
    lo.rotation_euler = (-v).normalized().to_track_quat("-Z", "Y").to_euler()
    return lo


def clear_lights_and_cameras(scene: bpy.types.Scene) -> None:
    for obj in list(scene.objects):
        if obj.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(obj, do_unlink=True)
    for cam in list(bpy.data.cameras):
        if cam.users == 0:
            bpy.data.cameras.remove(cam)
    for lgt in list(bpy.data.lights):
        if lgt.users == 0:
            bpy.data.lights.remove(lgt)


def compose_side_by_side(
    left_rgb: np.ndarray,
    right_rgb: np.ndarray,
    left_label: str,
    right_label: str,
    header_title: str,
    header_stat: str,
    out_w: int = 1380,
    out_h: int = 690,
) -> np.ndarray:
    """Composes two crisp eye-level interior panels side-by-side (restrained matte naval HUD — ZERO toy orange!)."""
    pad = 8
    header_h = 44
    footer_h = 28
    panel_w = (out_w - pad * 3) // 2
    panel_h = out_h - header_h - footer_h - pad * 2

    canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    canvas[:, :] = (12, 14, 17)

    _fill_rect(canvas, 0, 0, out_w, header_h, (18, 21, 25))
    _fill_rect(canvas, 0, header_h - 3, out_w, header_h, (94, 106, 86))  # Muted sage-olive trim bar
    _draw_text(canvas, header_title, 16, 14, scale=2, col=(224, 224, 218))
    _draw_text(canvas, header_stat, out_w - len(header_stat) * 12 - 16, 14, scale=2, col=(162, 178, 152))

    y0 = header_h + pad
    for idx, (img, lbl) in enumerate(((left_rgb, left_label), (right_rgb, right_label))):
        x0 = pad + idx * (panel_w + pad)
        fitted = fit_rgb_u8(img, panel_w, panel_h, bg=(10, 12, 15))
        canvas[y0:y0 + panel_h, x0:x0 + panel_w] = fitted
        ly = y0 + panel_h + 2
        _fill_rect(canvas, x0, ly, x0 + panel_w, ly + footer_h - 2, (18, 21, 25))
        _fill_rect(canvas, x0, ly, x0 + 5, ly + footer_h - 2, (92, 148, 168) if idx == 0 else (112, 126, 98))
        _draw_text(canvas, lbl, x0 + 14, ly + 8, scale=1, col=(218, 220, 216))

    return canvas


def compose_stacked_profile_and_aft(
    top_rgb: np.ndarray,
    bot_rgb: np.ndarray,
    out_w: int = 1360,
    out_h: int = 880,
) -> np.ndarray:
    """Clean borderless stacked showcase: pure side silhouette on top + dramatic low-3/4 stern drives on bottom."""
    gap = 6
    top_h = int(out_h * 0.44)
    bot_h = out_h - top_h - gap
    canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    canvas[:, :] = (18, 21, 25)
    canvas[:top_h, :] = fit_rgb_u8(top_rgb, out_w, top_h, bg=(16, 19, 24))
    canvas[top_h + gap:, :] = fit_rgb_u8(bot_rgb, out_w, bot_h, bg=(16, 19, 24))
    return canvas


def compose_borderless_pair(left_rgb: np.ndarray, right_rgb: np.ndarray, out_w: int = 1280, out_h: int = 640) -> np.ndarray:
    pad = 4
    pw = (out_w - pad) // 2
    canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    canvas[:, :] = (16, 19, 23)
    canvas[:, :pw] = fit_rgb_u8(left_rgb, pw, out_h, bg=(10, 12, 15))
    canvas[:, pw + pad:pw + pad + pw] = fit_rgb_u8(right_rgb, pw, out_h, bg=(10, 12, 15))
    return canvas


def build_master_6up_sheet(
    shots: list[tuple[str, np.ndarray]],
    halcyon_rep: dict[str, Any],
    bastion_rep: dict[str, Any],
    out_w: int = 1400,
    out_h: int = 900,
) -> np.ndarray:
    """Stitches all 6 showcase shots into a crisp dead-serious 3x2 Fleet Master Sheet (ZERO toy orange!)."""
    pad = 8
    header_h = 50
    cap_h = 26
    cols, rows = 3, 2
    tile_w = (out_w - pad * (cols + 1)) // cols
    tile_h = (out_h - header_h - pad * (rows + 1)) // rows
    img_h = tile_h - cap_h

    canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    canvas[:, :] = (11, 13, 16)

    _fill_rect(canvas, 0, 0, out_w, header_h, (18, 21, 25))
    _fill_rect(canvas, 0, header_h - 3, out_w, header_h, (94, 108, 86))
    _draw_text(canvas, "TESSEL YARDS // HALCYON V5.5 CORVETTE + BASTION V5.5 CARRIER", 16, 16, scale=2, col=(228, 228, 222))
    stat = f"H:{halcyon_rep['length']:.0f}M | B:{bastion_rep['length']:.0f}M | MATTE-SATIN V5.5"
    _draw_text(canvas, stat, out_w - len(stat) * 12 - 16, 16, scale=2, col=(162, 178, 154))

    for idx, (label, rgb) in enumerate(shots[:6]):
        r, c = divmod(idx, cols)
        x0 = pad + c * (tile_w + pad)
        y0 = header_h + pad + r * (tile_h + pad)
        fitted = fit_rgb_u8(rgb, tile_w, img_h, bg=(10, 12, 15))
        canvas[y0:y0 + img_h, x0:x0 + tile_w] = fitted
        _fill_rect(canvas, x0, y0 + img_h, x0 + tile_w, y0 + tile_h, (18, 21, 25))
        accent = (92, 148, 168) if r == 0 else (112, 126, 98)
        _fill_rect(canvas, x0, y0 + img_h, x0 + 5, y0 + tile_h, accent)
        _draw_text(canvas, label, x0 + 12, y0 + img_h + 9, scale=1, col=(218, 220, 216))

    return canvas


# ---------------------------------------------------------------------------
# Render Suites for Halcyon V5.5 (Curved-Upper / Tucked-Underbelly Corvette!)
# ---------------------------------------------------------------------------
def add_halcyon_interior_lights(scene: bpy.types.Scene) -> None:
    """Grounded cinematic aerospace lighting inside Halcyon V5.5's Bridge, Engine Room & Cargo Hold."""
    # Overhanging Panoramic Bridge (X = 15.0 .. 26.8, Z = 3.18 .. 6.0)
    add_int_point(scene, "H_BridgeHolo", (19.60, 0.0, 4.55), energy=290.0, color=(0.24, 0.80, 0.96), radius=0.45)
    add_int_area(scene, "H_BridgeTop1", (18.2, 0.0, 5.75), (19.6, 0.0, 3.2), energy=260.0, color=(0.98, 0.94, 0.86), size=2.4, size_y=1.8)
    add_int_area(scene, "H_BridgeTop2", (22.6, 0.0, 5.62), (23.4, 0.0, 3.2), energy=220.0, color=(0.90, 0.95, 1.0), size=2.2, size_y=1.6)
    add_int_point(scene, "H_BridgeHelmGlow", (23.8, 0.0, 4.15), energy=85.0, color=(0.28, 0.82, 0.96), radius=0.35)
    add_int_point(scene, "H_BridgePortGlow", (22.1, +2.1, 4.15), energy=70.0, color=(0.28, 0.82, 0.96), radius=0.30)
    add_int_point(scene, "H_BridgeStbdGlow", (22.1, -2.1, 4.15), energy=70.0, color=(0.94, 0.72, 0.36), radius=0.30)

    # 2-Story Engine Room (X = -10.5 .. -0.5, Z = 0.0 .. 6.05) — crisp industrial lighting, ZERO toy orange cast!
    add_int_area(scene, "H_EngTop1", (-3.8, 0.0, 5.64), (-4.8, 0.0, 0.2), energy=860.0, color=(0.95, 0.96, 0.98), size=4.6, size_y=3.2)
    add_int_area(scene, "H_EngTop2", (-8.0, 0.0, 5.64), (-7.5, 0.0, 0.5), energy=760.0, color=(0.98, 0.94, 0.86), size=4.0, size_y=3.0)
    add_int_point(scene, "H_EngManPort", (-7.3, +2.45, 1.55), energy=290.0, color=(0.24, 0.76, 0.94), radius=0.55)
    add_int_point(scene, "H_EngManStbd", (-7.3, -2.45, 1.55), energy=290.0, color=(0.24, 0.76, 0.94), radius=0.55)
    add_int_point(scene, "H_JumpCore",   (-8.3,  0.0,  1.50), energy=360.0, color=(0.28, 0.84, 0.98), radius=0.55)
    add_int_point(scene, "H_ReactorPort", (-3.9, +3.45, 1.15), energy=190.0, color=(0.94, 0.70, 0.34), radius=0.45)
    add_int_point(scene, "H_ShieldStbd",  (-3.9, -3.45, 1.15), energy=190.0, color=(0.26, 0.80, 0.96), radius=0.45)
    add_int_point(scene, "H_UnderGrate",  (-4.5,  0.0,  0.10), energy=115.0, color=(0.92, 0.68, 0.32), radius=0.45)

    # Rear Cargo Hold illumination (visible looking up the open hydraulic stern ramp!)
    add_int_area(scene, "H_CargoTop", (-13.6, 0.0, 2.75), (-14.2, 0.0, 0.0), energy=480.0, color=(0.98, 0.92, 0.80), size=4.0, size_y=2.8)


def render_halcyon_shots(
    scene: bpy.types.Scene,
    tmp_png: str,
    report: dict[str, Any],
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    os.makedirs(HALCYON_OUT_DIR, exist_ok=True)
    tarmac_objs = spawn_starport_tarmac_pad(scene, z_ground=-2.85)

    try:
        # ---- SHOT 1: Dramatic Daylight Starport Tarmac 3/4 Hero (Overhanging Bridge + Curved Upper + Tucked Underbelly!) ----
        clear_lights_and_cameras(scene)
        configure_ship_cycles(scene, 1360, 800, samples=104, exposure=0.14)
        set_daylight_tarmac_world(scene, strength=2.55)
        # Single crisp raking afternoon daylight sun (~26 deg elevation) -> razor-sharp architectural shadows!
        add_sun_light(scene, "DaylightKeySun", (42.0, 42.0, 30.0), energy=6.2, color=(1.0, 0.97, 0.92), angle_deg=0.90)
        add_halcyon_interior_lights(scene)
        cam = add_camera(scene, (47.5, 32.5, 9.4), (2.4, 0.0, 2.2), lens=37.5)
        cam.data.clip_end = 1000.0
        shot1 = render_to_u8(scene, tmp_png)
        sz1 = save_jpeg_under_limit(os.path.join(HALCYON_OUT_DIR, "halcyon_v5_1_hero_3q_exterior.jpg"), shot1)
        print(f"[preview_s1b] Halcyon Shot 1 saved ({sz1 // 1024} KB)", flush=True)

        # ---- SHOT 2A: Pure Full-Length Side Profile on Daylight Tarmac (100% Nose-to-Tail Uncropped!) ----
        clear_lights_and_cameras(scene)
        configure_ship_cycles(scene, 1360, 410, samples=96, exposure=0.14)
        set_daylight_tarmac_world(scene, strength=2.60)
        add_sun_light(scene, "ProfileSun", (28.0, 48.0, 28.0), energy=6.0, color=(1.0, 0.97, 0.92), angle_deg=0.95)
        add_halcyon_interior_lights(scene)
        cam = add_camera(scene, (0.2, 114.0, 2.8), (0.2, 0.0, 2.4), lens=55.0)
        cam.data.clip_end = 1000.0
        profile_img = render_to_u8(scene, tmp_png)

        # ---- SHOT 2B: Dramatic Low-3/4 Stern Drives, Cowlings & Open Hydraulic Boarding Ramp (100% All 4 Drives!) ----
        clear_lights_and_cameras(scene)
        configure_ship_cycles(scene, 1360, 500, samples=96, exposure=0.14)
        set_daylight_tarmac_world(scene, strength=2.55)
        add_sun_light(scene, "SternDaylightSun", (-34.0, 46.0, 28.0), energy=6.0, color=(1.0, 0.97, 0.92), angle_deg=0.90)
        for ey, ez in ((+3.85, 4.60), (-3.85, 4.60), (+8.45, 4.16), (-8.45, 4.16)):
            add_point_light(scene, f"IonGlow_{ey}", (-27.8, ey, ez), energy=1800.0, color=(0.24, 0.68, 1.0), radius=1.0)
        add_halcyon_interior_lights(scene)
        cam = add_camera(scene, (-53.5, 34.5, 8.8), (-2.8, 0.0, 2.4), lens=33.5)
        cam.data.clip_end = 1000.0
        stern_img = render_to_u8(scene, tmp_png)

        shot2 = compose_stacked_profile_and_aft(profile_img, stern_img, out_w=1360, out_h=880)
        sz2 = save_jpeg_under_limit(os.path.join(HALCYON_OUT_DIR, "halcyon_v5_2_aft_drives_and_profile.jpg"), shot2)
        print(f"[preview_s1b] Halcyon Shot 2 saved ({sz2 // 1024} KB)", flush=True)

        # ---- SHOT 3A: Eye-Level Inside Halcyon's Overhanging Panoramic Command Bridge ----
        clear_lights_and_cameras(scene)
        configure_ship_cycles(scene, 820, 720, samples=96, exposure=0.35)
        set_daylight_tarmac_world(scene, strength=1.85)
        add_sun_light(scene, "BridgeSun", (48.0, 26.0, 26.0), energy=5.2, color=(1.0, 0.96, 0.90), angle_deg=1.2)
        add_halcyon_interior_lights(scene)
        cam = add_camera(scene, (16.75, -1.92, 4.96), (26.8, 0.05, 4.02), lens=18.5)
        cam.data.clip_start = 0.05
        cam.data.clip_end = 800.0
        bridge_img = render_to_u8(scene, tmp_png)

        # ---- SHOT 3B: Eye-Level Inside Halcyon's 2-Story Physicalized Engine Room ----
        clear_lights_and_cameras(scene)
        configure_ship_cycles(scene, 820, 720, samples=96, exposure=0.45)
        set_high_orbit_world(scene, horizon=(0.04, 0.05, 0.07), zenith=(0.01, 0.015, 0.025), nadir=(0.01, 0.01, 0.015), strength=0.25, stars=False)
        add_halcyon_interior_lights(scene)
        add_int_area(scene, "H_EngCamFill", (-1.4, -1.8, 3.6), (-6.2, 2.2, 1.5), energy=360.0, color=(0.94, 0.96, 0.98), size=2.4, size_y=1.6)
        cam = add_camera(scene, (-0.95, -2.62, 2.08), (-8.0, 1.05, 1.92), lens=17.5)
        cam.data.clip_start = 0.05
        cam.data.clip_end = 150.0
        eng_img = render_to_u8(scene, tmp_png)

        shot3 = compose_side_by_side(
            bridge_img,
            eng_img,
            "A. OVERHANGING PANORAMIC BRIDGE // HOLO NAV + 3 CREW STATIONS",
            "B. 2-STORY ENGINE ROOM // MANIFOLDS, JUMP CORE, BAYS + MEZZANINE",
            "HALCYON V5.5 // WALKABLE 2-DECK CORVETTE INTERIOR (KF-207)",
            f"{report['length']:.1f}M L | {report['triangles']:,d} TRIS",
        )
        shot3_clean = compose_borderless_pair(bridge_img, eng_img)
        sz3 = save_jpeg_under_limit(os.path.join(HALCYON_OUT_DIR, "halcyon_v5_3_bridge_and_engineering_interior.jpg"), shot3)
        print(f"[preview_s1b] Halcyon Shot 3 saved ({sz3 // 1024} KB)", flush=True)
        return shot1, shot2, shot3, shot3_clean
    finally:
        remove_staging_objects(tarmac_objs)


# ---------------------------------------------------------------------------
# Render Suites for Bastion V5.5 (Fleet Capital Carrier — High-Orbit Hard Sun!)
# ---------------------------------------------------------------------------
def add_bastion_interior_lights(scene: bpy.types.Scene) -> None:
    """Monumental grounded lighting inside Bastion V5.5's Hangar, Starboard Bridge & Reactor Cathedral."""
    # Through-Deck Cathedral Hangar Bay
    for hx in (-42.0, -18.0, +6.0, +30.0, +46.0):
        add_int_area(scene, f"B_HangarTop_{hx}", (hx, 0.0, 8.65), (hx, 0.0, 0.0),
                     energy=11000.0, color=(0.98, 0.94, 0.86), size=10.0, size_y=6.5)
    add_int_point(scene, "B_BowPortalCyan", (48.5, 0.0, 4.5), energy=5600.0, color=(0.24, 0.80, 0.96), radius=2.5)
    add_int_point(scene, "B_SternPortalCyan", (-54.5, 0.0, 4.5), energy=5600.0, color=(0.24, 0.80, 0.96), radius=2.5)

    # Starboard Conning Tower Capital Command Bridge (Y = -12.4, Z = +16.2 .. +20.0)
    add_int_point(scene, "B_BridgeHolo", (9.50, -12.4, 17.80), energy=460.0, color=(0.24, 0.80, 0.96), radius=0.60)
    add_int_area(scene, "B_BridgeTop1", (6.5, -12.4, 19.55), (9.5, -12.4, 16.3), energy=540.0, color=(0.98, 0.94, 0.86), size=4.0, size_y=3.0)
    add_int_area(scene, "B_BridgeTop2", (12.8, -12.4, 19.45), (13.4, -12.4, 16.3), energy=460.0, color=(0.90, 0.95, 1.0), size=3.8, size_y=2.8)
    add_int_point(scene, "B_BridgeHelmGlow", (13.6, -12.4, 17.35), energy=130.0, color=(0.26, 0.82, 0.96), radius=0.40)
    add_int_point(scene, "B_BridgeATRGlow",  (12.0,  -9.6, 17.35), energy=100.0, color=(0.26, 0.82, 0.96), radius=0.35)
    add_int_point(scene, "B_BridgeWeapGlow", (12.0, -15.2, 17.35), energy=100.0, color=(0.92, 0.70, 0.34), radius=0.35)

    # Capital Engineering & Reactor Drive Cathedral (X = -48.5 .. -24.0, Z = +10.4 .. +16.6)
    add_int_area(scene, "B_ReactTop1", (-31.5, 0.0, 15.95), (-33.5, 0.0, 10.4), energy=2800.0, color=(0.94, 0.96, 0.98), size=7.5, size_y=5.5)
    add_int_area(scene, "B_ReactTop2", (-41.5, 0.0, 15.95), (-41.0, 0.0, 10.6), energy=2600.0, color=(0.98, 0.94, 0.86), size=7.5, size_y=5.5)
    add_int_point(scene, "B_JumpCathedral", (-41.2,  0.0, 12.8), energy=1450.0, color=(0.24, 0.82, 0.98), radius=0.95)
    add_int_point(scene, "B_ManPort",       (-38.8, +3.6, 12.6), energy=780.0,  color=(0.24, 0.78, 0.96), radius=0.75)
    add_int_point(scene, "B_ManStbd",       (-38.8, -3.6, 12.6), energy=780.0,  color=(0.24, 0.78, 0.96), radius=0.75)
    add_int_point(scene, "B_PwrPort",       (-32.8, +5.8, 12.0), energy=480.0,  color=(0.94, 0.70, 0.34), radius=0.65)
    add_int_point(scene, "B_PwrStbd",       (-32.8, -5.8, 12.0), energy=480.0,  color=(0.26, 0.80, 0.96), radius=0.65)
    # Recessed Open Grated Sub-Floor Conduit Trench under-lights shining cleanly through the iron grating!
    add_int_point(scene, "B_TrenchGlow1",   (-30.5,  0.0, 10.12), energy=260.0, color=(0.94, 0.68, 0.28), radius=0.45)
    add_int_point(scene, "B_TrenchGlow2",   (-36.0,  0.0, 10.12), energy=280.0, color=(0.24, 0.80, 0.96), radius=0.45)
    add_int_point(scene, "B_TrenchGlow3",   (-41.0,  0.0, 10.12), energy=260.0, color=(0.94, 0.68, 0.28), radius=0.45)


def render_bastion_shots(
    scene: bpy.types.Scene,
    tmp_png: str,
    report: dict[str, Any],
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    os.makedirs(BASTION_OUT_DIR, exist_ok=True)
    planet_objs = spawn_orbital_planet_limb(scene)

    try:
        # ---- SHOT 4: Dramatic Hard-Sun High-Orbit Front-Starboard 3/4 Capital Carrier Hero ----
        # Shows towering Starboard Conning Island + Aft Sensor Boom + Broad Overhanging Deck + Deep Trussed Ventral Keel!
        clear_lights_and_cameras(scene)
        configure_ship_cycles(scene, 1360, 800, samples=104, exposure=0.28)
        set_high_orbit_world(scene, strength=0.85, stars=True)
        # Single razor-sharp hard orbital key sun (~28 deg elevation raking starboard hull & terraced flight deck!)
        add_sun_light(scene, "OrbitalHardSun", (105.0, -128.0, 78.0), energy=7.8, color=(1.0, 0.98, 0.94), angle_deg=0.55)
        # Realistic cool sunlit planet-albedo uplight illuminating deep ventral keel trusses & drop-pod silos!
        add_area_light(scene, "PlanetAlbedoFill", (20.0, -35.0, -98.0), (0.0, 0.0, -2.0), energy=260000.0, color=(0.58, 0.72, 0.88), size=110.0)
        add_bastion_interior_lights(scene)
        cam = add_camera(scene, (148.0, -96.0, 25.5), (2.0, -2.5, 3.0), lens=36.0)
        cam.data.clip_end = 9000.0
        shot4 = render_to_u8(scene, tmp_png)
        sz4 = save_jpeg_under_limit(os.path.join(BASTION_OUT_DIR, "bastion_v5_1_hero_3q_capital_carrier.jpg"), shot4)
        print(f"[preview_s1b] Bastion Shot 4 saved ({sz4 // 1024} KB)", flush=True)

        # ---- SHOT 5: Dramatic Stern-Starboard 3/4 Stacked 6-Drive Block (4 Upper + 2 Deep Keel!) & Hangar Mouth ----
        clear_lights_and_cameras(scene)
        configure_ship_cycles(scene, 1360, 800, samples=104, exposure=0.28)
        set_high_orbit_world(scene, strength=0.85, stars=True)
        add_sun_light(scene, "CapSternHardSun", (-82.0, -124.0, 74.0), energy=7.4, color=(1.0, 0.98, 0.94), angle_deg=0.55)
        add_area_light(scene, "CapSternPlanetFill", (-28.0, -20.0, -94.0), (-24.0, 0.0, -2.0), energy=240000.0, color=(0.58, 0.72, 0.88), size=105.0)
        for side in (-1.0, 1.0):
            for ex, ey, ez in ((-74.0, side * 17.2, 7.6), (-70.2, side * 26.8, 4.5), (-69.6, side * 7.2, -6.3)):
                add_point_light(scene, f"CapIon_{ex}_{ey}", (ex, ey, ez), energy=14000.0, color=(0.24, 0.66, 1.0), radius=2.2)
        add_bastion_interior_lights(scene)
        cam = add_camera(scene, (-146.0, -86.0, 21.0), (-16.0, -2.0, 3.2), lens=33.5)
        cam.data.clip_end = 9000.0
        shot5 = render_to_u8(scene, tmp_png)
        sz5 = save_jpeg_under_limit(os.path.join(BASTION_OUT_DIR, "bastion_v5_2_aft_capital_engines_and_hangar.jpg"), shot5)
        print(f"[preview_s1b] Bastion Shot 5 saved ({sz5 // 1024} KB)", flush=True)

        # ---- SHOT 6A: Eye-Level Inside Bastion's Elevated Starboard Conning Tower Capital Bridge ----
        clear_lights_and_cameras(scene)
        configure_ship_cycles(scene, 820, 720, samples=96, exposure=0.42)
        set_high_orbit_world(scene, horizon=(0.14, 0.24, 0.38), zenith=(0.008, 0.014, 0.028), nadir=(0.04, 0.08, 0.14), strength=0.95, stars=True)
        add_sun_light(scene, "CapBridgeSun", (125.0, -64.0, 68.0), energy=6.2, color=(1.0, 0.97, 0.92), angle_deg=0.9)
        add_bastion_interior_lights(scene)
        cam = add_camera(scene, (5.45, -14.55, 18.58), (36.0, -5.20, 11.40), lens=18.0)
        cam.data.clip_start = 0.05
        cam.data.clip_end = 9000.0
        cap_bridge_img = render_to_u8(scene, tmp_png)
    finally:
        remove_staging_objects(planet_objs)

    # ---- SHOT 6B: Eye-Level Inside Bastion's Reactor Cathedral (Featuring Open Grated Sub-Floor Conduit Trench!) ----
    clear_lights_and_cameras(scene)
    configure_ship_cycles(scene, 820, 720, samples=96, exposure=0.42)
    set_high_orbit_world(scene, horizon=(0.04, 0.05, 0.07), zenith=(0.01, 0.015, 0.025), nadir=(0.01, 0.01, 0.015), strength=0.25, stars=False)
    add_bastion_interior_lights(scene)
    add_int_area(scene, "B_ReactCamFill", (-27.0, -1.8, 14.7), (-39.0, 1.5, 11.8), energy=1300.0, color=(0.94, 0.96, 0.98), size=4.5, size_y=3.0)
    cam = add_camera(scene, (-26.8, -1.65, 12.92), (-42.5, 0.35, 11.35), lens=17.5)
    cam.data.clip_start = 0.05
    cam.data.clip_end = 200.0
    cap_react_img = render_to_u8(scene, tmp_png)

    shot6 = compose_side_by_side(
        cap_bridge_img,
        cap_react_img,
        "A. STARBOARD CONNING BRIDGE // HOLO CIC + VIEW OVER BOW FLIGHT DECK",
        "B. REACTOR CATHEDRAL // OPEN GRATED CONDUIT TRENCH + JUMP CORE",
        "BASTION V5.5 // WALKABLE CAPITAL BRIDGE + REACTOR DRIVE CATHEDRAL",
        f"{report['length']:.1f}M L | {report['triangles']:,d} TRIS",
    )
    shot6_clean = compose_borderless_pair(cap_bridge_img, cap_react_img)
    sz6 = save_jpeg_under_limit(os.path.join(BASTION_OUT_DIR, "bastion_v5_3_capital_bridge_and_reactor_hall.jpg"), shot6)
    print(f"[preview_s1b] Bastion Shot 6 saved ({sz6 // 1024} KB)", flush=True)
    return shot4, shot5, shot6, shot6_clean


# ---------------------------------------------------------------------------
# Master Pipeline: Build & Export Both Ships + Render All 6 Shots + 6-Up Sheet
# ---------------------------------------------------------------------------
def main() -> None:
    t0 = time.time()
    os.makedirs(SHIPS_V5_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    # Build photorealistic matte-satin weathered Tessel Yards material library + mesh cache ONCE!
    mats = build_tessel_yards_materials(livery="standard", wear=0.14)
    kit_cache: dict[str, bpy.types.Mesh] = {}

    with tempfile.TemporaryDirectory(prefix="s1b_renders_") as td:
        tmp_png = os.path.join(td, "frame.png")

        # 1. Build, Export & Render HALCYON V5.5 Corvette (Curved-Upper / Tucked-Underbelly on Daylight Tarmac!)
        print("[preview_s1b] === PHASE 1: HALCYON V5.5 CORVETTE ===", flush=True)
        clear_objects(scene)
        _h_objs, h_rep = build_halcyon_v5_scene(scene, mats=mats, kit_cache=kit_cache, export_glb=True)
        h1, h2, h3, h3_clean = render_halcyon_shots(scene, tmp_png, h_rep)

        # 2. Build, Export & Render BASTION V5.5 Fleet Carrier (Overhanging Carapace + Deep Keel in Hard-Sun Orbit!)
        print("[preview_s1b] === PHASE 2: BASTION V5.5 FLEET CARRIER ===", flush=True)
        clear_objects(scene)
        _b_objs, b_rep = build_bastion_v5_scene(scene, mats=mats, kit_cache=kit_cache, export_glb=True)
        b1, b2, b3, b3_clean = render_bastion_shots(scene, tmp_png, b_rep)

        # 3. Assemble Crisp 3x2 Master Showcase Sheet
        sheet = build_master_6up_sheet(
            [
                ("1. HALCYON V5.5 // DAYLIGHT TARMAC 3/4 HERO", h1),
                ("2. HALCYON V5.5 // PROFILE + STERN QUAD DRIVES", h2),
                ("3. HALCYON V5.5 // BRIDGE + 2-STORY ENGINE ROOM", h3_clean),
                ("4. BASTION V5.5 // OVERHANGING CARRIER + DEEP KEEL", b1),
                ("5. BASTION V5.5 // 6-DRIVE STACK + HANGAR MOUTH", b2),
                ("6. BASTION V5.5 // STARBOARD BRIDGE + REACTOR TRENCH", b3_clean),
            ],
            h_rep,
            b_rep,
        )
        sheet_path = os.path.join(SHIPS_V5_DIR, "ships_s1b_master_sheet_6up.jpg")
        sz_sheet = save_jpeg_under_limit(sheet_path, sheet, max_bytes=455_000, max_w=1400, max_h=920)
        elapsed = time.time() - t0
        print(
            f"[preview_s1b] ALL COMPLETE in {elapsed:.1f}s | 6-up sheet ({sz_sheet // 1024} KB) -> {sheet_path}",
            flush=True,
        )


if __name__ == "__main__":
    main()

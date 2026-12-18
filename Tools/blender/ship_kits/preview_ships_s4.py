#!/usr/bin/env python3
"""Track S4 Master Build, Export & Daylight Concrete Tarmac Showcase Renderer (`Kestrel V5` + `Sovereign V5`).

Usage (run ONLY on LIVE AWS NVIDIA L4 GPU via Tools/cloud_gpu.py):
    python3 Tools/cloud_gpu.py blender Tools/blender/ship_kits/preview_ships_s4.py \
      --sync-out SourceAssets/generated/ships_v5/kestrel_v5 \
      --sync-out SourceAssets/generated/ships_v5/sovereign_v5 \
      --sync-out SourceAssets/generated/ships_v5/ships_s4_master_sheet_6up.jpg

Produces strictly inside SourceAssets/generated/ships_v5/:
  - kestrel_v5/kestrel_v5.glb + kestrel_v5_report.json
  - kestrel_v5/kestrel_v5_1_hero_3q_daylight.jpg
  - kestrel_v5/kestrel_v5_2_aft_nozzles_and_planform.jpg
  - kestrel_v5/kestrel_v5_3_stealth_cabin_and_cockpit.jpg
  - sovereign_v5/sovereign_v5.glb + sovereign_v5_report.json
  - sovereign_v5/sovereign_v5_1_hero_3q_daylight.jpg
  - sovereign_v5/sovereign_v5_2_aft_nacelles_and_profile.jpg
  - sovereign_v5/sovereign_v5_3_bridge_mess_and_engineering.jpg
  - ships_s4_master_sheet_6up.jpg

Every exterior hero view sits on dead-matte sun-baked poured-concrete & bolted-steel starport
tarmac (`Roughness 0.80-0.92`, `Coat Weight = 0.0`) under crisp 24-deg raking natural daylight
sunlight + pale atmospheric sky dome — ZERO mirror-gloss black studio floors, ZERO neon lines,
ZERO toy orange! All 7 JPEGs are strictly <= 1400x1000 and < 480 KB.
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
from mathutils import Euler, Vector  # noqa: E402

from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402
from ship_kits.build_kestrel_v5 import (  # noqa: E402
    GROUND_Z as KES_GROUND_Z,
    KESTREL_OUT_DIR,
    PORT_BOOM_Y,
    build_kestrel_v5_scene,
)
from ship_kits.build_sovereign_v5 import (  # noqa: E402
    BRIDGE_CY,
    GROUND_Z as SOV_GROUND_Z,
    LOWER_DECK_Z,
    SOVEREIGN_OUT_DIR,
    UPPER_DECK_Z,
    build_sovereign_v5_scene,
)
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
)

SHIPS_V5_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v5")


# ---------------------------------------------------------------------------
# Cycles OptiX Config & Natural Daylight Sky + Concrete Tarmac Staging
# ---------------------------------------------------------------------------

def configure_cycles(
    scene: bpy.types.Scene,
    width: int,
    height: int,
    samples: int = 96,
    exposure: float = 0.14,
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


def set_daylight_sky(
    scene: bpy.types.Scene,
    horizon=(0.84, 0.88, 0.92),
    mid_sky=(0.54, 0.67, 0.82),
    zenith=(0.28, 0.45, 0.68),
    ground=(0.36, 0.36, 0.34),
    strength: float = 2.65,
) -> None:
    """Pale luminous natural daylight planetary sky dome with soft high-altitude cirrus wisps."""
    world = bpy.data.worlds.get("S4_DaylightSky") or bpy.data.worlds.new("S4_DaylightSky")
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
    mr.inputs["From Min"].default_value = -0.10
    mr.inputs["From Max"].default_value = 0.62

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (*ground, 1.0)
    e1 = cr.elements.new(0.14)
    e1.color = (*horizon, 1.0)
    e2 = cr.elements.new(0.45)
    e2.color = (*mid_sky, 1.0)
    cr.elements[1].position = 0.90
    cr.elements[1].color = (*zenith, 1.0)

    # Subtle high-altitude pale cirrus wisps
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.2
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.56
    n_mr = nt.nodes.new("ShaderNodeMapRange")
    n_mr.clamp = True
    n_mr.inputs["From Min"].default_value = 0.48
    n_mr.inputs["From Max"].default_value = 0.80
    n_mr.inputs["To Min"].default_value = 0.0
    n_mr.inputs["To Max"].default_value = 0.24

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.inputs[7].default_value = (0.91, 0.92, 0.93, 1.0)

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(tc.outputs["Generated"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], n_mr.inputs["Value"])
    nt.links.new(n_mr.outputs["Result"], mix_c.inputs[0])
    nt.links.new(ramp.outputs["Color"], mix_c.inputs[6])
    nt.links.new(mix_c.outputs[2], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def set_interior_ambient_world(scene: bpy.types.Scene, strength: float = 0.28) -> None:
    world = bpy.data.worlds.get("S4_InteriorWorld") or bpy.data.worlds.new("S4_InteriorWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.04, 0.055, 0.075, 1.0)
    bg.inputs["Strength"].default_value = strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _make_concrete_tarmac_mat(name: str = "S4_ConcreteTarmac", slab_scale: float = 0.14) -> bpy.types.Material:
    """Dead-matte sun-baked poured starport concrete tarmac (Roughness 0.82-0.92, Coat Weight = 0.0!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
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

    # Poured concrete expansion-joint slabs (subtle weathered seams — ZERO thick black CG grid!)
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = slab_scale
    brick.inputs["Mortar Size"].default_value = 0.0036
    brick.inputs["Mortar Smooth"].default_value = 0.42
    brick.inputs["Brick Width"].default_value = 1.0
    brick.inputs["Row Height"].default_value = 1.0
    brick.inputs["Color1"].default_value = (0.315, 0.310, 0.298, 1.0)
    brick.inputs["Color2"].default_value = (0.275, 0.270, 0.260, 1.0)
    brick.inputs["Mortar"].default_value = (0.145, 0.142, 0.136, 1.0)
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])

    # Multi-scale oil/tire/exhaust weathering breakup + fine concrete aggregate
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.12
    n_macro.inputs["Detail"].default_value = 8.0
    n_macro.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 5.5
    n_fine.inputs["Detail"].default_value = 7.0
    n_fine.inputs["Roughness"].default_value = 0.74
    nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])

    stain_mr = nt.nodes.new("ShaderNodeMapRange")
    stain_mr.clamp = True
    stain_mr.inputs["From Min"].default_value = 0.45
    stain_mr.inputs["From Max"].default_value = 0.78
    stain_mr.inputs["To Min"].default_value = 0.0
    stain_mr.inputs["To Max"].default_value = 0.36
    nt.links.new(n_macro.outputs["Fac"], stain_mr.inputs["Value"])

    mix_stain = nt.nodes.new("ShaderNodeMix")
    mix_stain.data_type = "RGBA"
    mix_stain.inputs[7].default_value = (0.140, 0.136, 0.128, 1.0)
    nt.links.new(stain_mr.outputs["Result"], mix_stain.inputs[0])
    nt.links.new(brick.outputs["Color"], mix_stain.inputs[6])

    fine_mr = nt.nodes.new("ShaderNodeMapRange")
    fine_mr.clamp = True
    fine_mr.inputs["From Min"].default_value = 0.0
    fine_mr.inputs["From Max"].default_value = 1.0
    fine_mr.inputs["To Min"].default_value = 0.90
    fine_mr.inputs["To Max"].default_value = 1.08
    nt.links.new(n_fine.outputs["Fac"], fine_mr.inputs["Value"])

    fine_rgb = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(fine_mr.outputs["Result"], fine_rgb.inputs["Red"])
    nt.links.new(fine_mr.outputs["Result"], fine_rgb.inputs["Green"])
    nt.links.new(fine_mr.outputs["Result"], fine_rgb.inputs["Blue"])

    mix_fin = nt.nodes.new("ShaderNodeMix")
    mix_fin.data_type = "RGBA"
    mix_fin.blend_type = "MULTIPLY"
    mix_fin.inputs[0].default_value = 1.0
    nt.links.new(mix_stain.outputs[2], mix_fin.inputs[6])
    nt.links.new(fine_rgb.outputs["Color"], mix_fin.inputs[7])
    nt.links.new(mix_fin.outputs[2], bsdf.inputs["Base Color"])

    # Strictly dead-matte concrete roughness (0.81..0.92 — ZERO mirror gloss!)
    r_mr = nt.nodes.new("ShaderNodeMapRange")
    r_mr.clamp = True
    r_mr.inputs["From Min"].default_value = 0.0
    r_mr.inputs["From Max"].default_value = 0.36
    r_mr.inputs["To Min"].default_value = 0.92
    r_mr.inputs["To Max"].default_value = 0.81
    nt.links.new(stain_mr.outputs["Result"], r_mr.inputs["Value"])
    nt.links.new(r_mr.outputs["Result"], bsdf.inputs["Roughness"])

    mix_h = nt.nodes.new("ShaderNodeMix")
    mix_h.data_type = "FLOAT"
    mix_h.inputs[0].default_value = 0.35
    nt.links.new(brick.outputs["Fac"], mix_h.inputs[2])
    nt.links.new(n_fine.outputs["Fac"], mix_h.inputs[3])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.012
    nt.links.new(mix_h.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_bolted_steel_mat(name: str = "S4_BoltedSteelPad") -> bpy.types.Material:
    """Dead-matte weathered bolted-steel starport tie-down runner deck plates (Roughness 0.78-0.88)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.36
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.28
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.0

    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 0.52
    brick.inputs["Mortar Size"].default_value = 0.008
    brick.inputs["Color1"].default_value = (0.165, 0.170, 0.176, 1.0)
    brick.inputs["Color2"].default_value = (0.140, 0.145, 0.152, 1.0)
    brick.inputs["Mortar"].default_value = (0.075, 0.078, 0.082, 1.0)
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.4
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    r_mr = nt.nodes.new("ShaderNodeMapRange")
    r_mr.clamp = True
    r_mr.inputs["From Min"].default_value = 0.25
    r_mr.inputs["From Max"].default_value = 0.75
    r_mr.inputs["To Min"].default_value = 0.78
    r_mr.inputs["To Max"].default_value = 0.88
    nt.links.new(noise.outputs["Fac"], r_mr.inputs["Value"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.010
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])

    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(r_mr.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_faded_paint_mat(name: str, rgb: tuple[float, float, float]) -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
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


def spawn_daylight_tarmac_apron(
    scene: bpy.types.Scene,
    z_ground: float,
    pad_rx: float = 22.0,
    pad_ry: float = 19.0,
    slab_scale: float = 0.14,
) -> list[bpy.types.Object]:
    """Spawns a realistic dead-matte sun-baked concrete & bolted-steel starport apron (ZERO mirror/neon!)."""
    created: list[bpy.types.Object] = []
    tarmac_mat = _make_concrete_tarmac_mat(f"S4_Concrete_{int(slab_scale * 100)}", slab_scale=slab_scale)
    steel_mat = _make_bolted_steel_mat()
    line_ochre = _make_faded_paint_mat("S4_PaintOchre", (0.46, 0.40, 0.22))
    line_chalk = _make_faded_paint_mat("S4_PaintChalk", (0.56, 0.55, 0.52))
    wall_mat = _make_faded_paint_mat("S4_BlastWallConcrete", (0.28, 0.275, 0.265))

    # Expansive matte concrete flightline plane reaching cleanly to horizon
    bpy.ops.mesh.primitive_plane_add(size=780.0, location=(0.0, 0.0, z_ground))
    ground = bpy.context.active_object
    ground.name = "_S4_TarmacGround"
    ground.data.materials.append(tarmac_mat)
    created.append(ground)

    def _strip(nm: str, loc, sx: float, sy: float, mat, dz: float = 0.010):
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(loc[0], loc[1], z_ground + dz))
        ob = bpy.context.active_object
        ob.name = nm
        ob.scale = (sx, sy, 1.0)
        ob.data.materials.append(mat)
        created.append(ob)

    # Bolted-steel tie-down deck runner strips flanking landing gear footprint!
    for sy_r in (-pad_ry * 0.34, +pad_ry * 0.34):
        _strip(f"_S4_SteelTrack_{sy_r:+.1f}", (0.0, sy_r, 0.0), pad_rx * 1.65, 3.2, steel_mat, dz=0.008)

    # Faded painted starport landing box boundary stripes & subtle centerline guide ticks
    for sy in (-pad_ry, +pad_ry):
        _strip(f"_S4_BayLine_{sy:+.1f}", (0.0, sy, 0.0), pad_rx * 2.04, 0.36, line_ochre, dz=0.013)
        _strip(f"_S4_BaySub_{sy:+.1f}",  (0.0, sy + (1.1 if sy > 0 else -1.1), 0.0), pad_rx * 1.90, 0.14, line_chalk, dz=0.013)
    for sx in (-pad_rx, +pad_rx):
        _strip(f"_S4_EndLine_{sx:+.1f}", (sx, 0.0, 0.0), 0.36, pad_ry * 2.04, line_ochre, dz=0.013)
    for cx in (-pad_rx * 0.72, -pad_rx * 0.24, +pad_rx * 0.24, +pad_rx * 0.72):
        _strip(f"_S4_CenterTick_{cx:+.1f}", (cx, 0.0, 0.0), 3.6, 0.24, line_chalk, dz=0.013)

    # Subtle far-distant weathered concrete airfield blast-deflector perimeter wall for realistic horizon scale
    for angle_d in (0, 90, 180, 270):
        rad = math.radians(angle_d)
        dist = 250.0
        bpy.ops.mesh.primitive_cube_add(
            size=1.0,
            location=(math.cos(rad) * dist, math.sin(rad) * dist, z_ground + 1.3),
        )
        w = bpy.context.active_object
        w.name = f"_S4_PerimeterWall_{angle_d}"
        w.scale = (2.4, 504.0, 2.6) if angle_d in (0, 180) else (504.0, 2.4, 2.6)
        w.data.materials.append(wall_mat)
        created.append(w)

    return created


def remove_objs(objs: list[bpy.types.Object]) -> None:
    for ob in objs:
        try:
            me = ob.data if ob.type == "MESH" else None
            bpy.data.objects.remove(ob, do_unlink=True)
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Lights, Cameras & Clean Matte Editorial Compositing Helpers
# ---------------------------------------------------------------------------

def _mute_orbs(lgt: bpy.types.Object) -> bpy.types.Object:
    for attr in ("visible_glossy", "visible_transmission", "visible_camera"):
        if hasattr(lgt, attr):
            try:
                setattr(lgt, attr, False)
            except Exception:
                pass
    return lgt


def add_int_area(scene, name, pos, target, energy: float, color, size: float, size_y: float | None = None):
    return _mute_orbs(add_area_light(scene, name, pos, target, energy=energy, color=color, size=size, size_y=size_y))


def add_int_point(scene, name, pos, energy: float, color, radius: float = 0.30):
    return _mute_orbs(add_point_light(scene, name, pos, energy=energy, color=color, radius=radius))


def add_raking_daylight_sun(
    scene: bpy.types.Scene,
    name: str,
    azimuth_deg: float,
    elevation_deg: float = 24.0,
    energy: float = 6.2,
    color=(1.0, 0.965, 0.905),
    angle_deg: float = 0.85,
) -> bpy.types.Object:
    """Natural raking planetary daylight sun at exact elevation (default 24 deg!) for crisp tarmac shadows."""
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle_deg)
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    az = math.radians(azimuth_deg)
    el = math.radians(elevation_deg)
    d_from = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    lo.location = d_from * 60.0
    lo.rotation_euler = (-d_from).normalized().to_track_quat("-Z", "Y").to_euler()
    return lo


def add_ortho_top_camera(
    scene: bpy.types.Scene,
    center_xy: tuple[float, float],
    z_height: float = 55.0,
    ortho_scale: float = 38.0,
    roll_deg: float = -90.0,
) -> bpy.types.Object:
    """Crisp top-down orthographic planform camera (nose cleanly oriented UP when roll_deg = -90!)."""
    cam_d = bpy.data.cameras.new("S4_OrthoTopCam")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = ortho_scale
    cam_d.clip_start = 0.1
    cam_d.clip_end = 500.0
    cam = bpy.data.objects.new("S4_OrthoTopCam", cam_d)
    scene.collection.objects.link(cam)
    cam.location = Vector((center_xy[0], center_xy[1], z_height))
    cam.rotation_euler = Euler((0.0, 0.0, math.radians(roll_deg)), "XYZ")
    scene.camera = cam
    return cam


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


def compose_multi_panel(
    panels: list[tuple[np.ndarray, str]],
    header_title: str,
    header_stat: str,
    accent_rgb: tuple[int, int, int] = (72, 108, 134),
    out_w: int = 1380,
    out_h: int = 720,
) -> np.ndarray:
    """Composes 2 or 3 crisp interior/technical panels side-by-side (ZERO bright orange — muted aerospace slate!)."""
    pad = 8
    header_h = 44
    footer_h = 28
    n = len(panels)
    panel_w = (out_w - pad * (n + 1)) // n
    panel_h = out_h - header_h - footer_h - pad * 2

    canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    canvas[:, :] = (12, 14, 17)

    _fill_rect(canvas, 0, 0, out_w, header_h, (18, 21, 26))
    _fill_rect(canvas, 0, header_h - 3, out_w, header_h, accent_rgb)
    _draw_text(canvas, header_title, 16, 14, scale=2, col=(224, 226, 222))
    _draw_text(canvas, header_stat, out_w - len(header_stat) * 12 - 16, 14, scale=2, col=(162, 182, 194))

    y0 = header_h + pad
    for idx, (img, lbl) in enumerate(panels):
        x0 = pad + idx * (panel_w + pad)
        canvas[y0:y0 + panel_h, x0:x0 + panel_w] = fit_rgb_u8(img, panel_w, panel_h, bg=(10, 12, 15))
        ly = y0 + panel_h + 2
        _fill_rect(canvas, x0, ly, x0 + panel_w, ly + footer_h - 2, (18, 21, 26))
        _fill_rect(canvas, x0, ly, x0 + 5, ly + footer_h - 2, accent_rgb)
        _draw_text(canvas, lbl, x0 + 14, ly + 8, scale=1, col=(218, 222, 224))
    return canvas


def compose_borderless_row(imgs: list[np.ndarray], out_w: int = 1360, out_h: int = 800, weights: list[float] | None = None) -> np.ndarray:
    gap = 6
    n = len(imgs)
    if weights is None:
        weights = [1.0 / n] * n
    s = sum(weights)
    avail = out_w - gap * (n - 1)
    ws = [int(round(avail * w / s)) for w in weights]
    ws[-1] = avail - sum(ws[:-1])
    canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    canvas[:, :] = (16, 19, 24)
    x = 0
    for img, w in zip(imgs, ws):
        canvas[:, x:x + w] = fit_rgb_u8(img, w, out_h, bg=(12, 15, 19))
        x += w + gap
    return canvas


def compose_stacked_split(top_rgb: np.ndarray, bot_rgb: np.ndarray, out_w: int = 1360, out_h: int = 880, top_frac: float = 0.44) -> np.ndarray:
    gap = 6
    top_h = int(out_h * top_frac)
    bot_h = out_h - top_h - gap
    canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    canvas[:, :] = (16, 19, 24)
    canvas[:top_h, :] = fit_rgb_u8(top_rgb, out_w, top_h, bg=(12, 15, 19))
    canvas[top_h + gap:, :] = fit_rgb_u8(bot_rgb, out_w, bot_h, bg=(12, 15, 19))
    return canvas


def build_master_6up_sheet(
    shots: list[tuple[str, np.ndarray]],
    kes_rep: dict[str, Any],
    sov_rep: dict[str, Any],
    out_w: int = 1400,
    out_h: int = 900,
) -> np.ndarray:
    """Dead-serious matte aerospace 3x2 Master Showcase Sheet (ZERO toy orange!)."""
    pad = 8
    header_h = 50
    cap_h = 26
    cols, rows = 3, 2
    tile_w = (out_w - pad * (cols + 1)) // cols
    tile_h = (out_h - header_h - pad * (rows + 1)) // rows
    img_h = tile_h - cap_h

    canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    canvas[:, :] = (11, 13, 16)

    _fill_rect(canvas, 0, 0, out_w, header_h, (18, 21, 26))
    _fill_rect(canvas, 0, header_h - 3, out_w, header_h, (74, 108, 132))  # Muted steel-blue rule
    _draw_text(canvas, "SPACEGAME S4 // VARDA KESTREL V5 + AURELIAN SOVEREIGN V5", 16, 16, scale=2, col=(226, 228, 224))
    stat = f"KES {kes_rep['length']:.0f}M | SOV {sov_rep['length']:.0f}M | DAYLIGHT MATTE"
    _draw_text(canvas, stat, out_w - len(stat) * 12 - 16, 16, scale=2, col=(164, 184, 196))

    for idx, (label, rgb) in enumerate(shots[:6]):
        r, c = divmod(idx, cols)
        x0 = pad + c * (tile_w + pad)
        y0 = header_h + pad + r * (tile_h + pad)
        canvas[y0:y0 + img_h, x0:x0 + tile_w] = fit_rgb_u8(rgb, tile_w, img_h, bg=(10, 12, 15))
        _fill_rect(canvas, x0, y0 + img_h, x0 + tile_w, y0 + tile_h, (18, 21, 26))
        accent = (72, 114, 144) if r == 0 else (140, 116, 80)  # Steel-blue for Varda / Aged-bronze for Aurelian!
        _fill_rect(canvas, x0, y0 + img_h, x0 + 5, y0 + tile_h, accent)
        _draw_text(canvas, label, x0 + 12, y0 + img_h + 9, scale=1, col=(218, 222, 220))

    return canvas


# ---------------------------------------------------------------------------
# SHIP #5 RENDERS — KESTREL V5 (Varda Aerospace Asymmetric Stealth Gunship)
# ---------------------------------------------------------------------------

def add_kestrel_interior_lights(scene: bpy.types.Scene) -> None:
    """Grounded aerospace lighting inside Kestrel's Tandem Cockpit & Compact Stealth Ops Cabin."""
    # Tandem Stealth Cockpit (Port Boom Y = +3.80, X = +6.5 .. +11.6)
    add_int_point(scene, "K_PilotHUD",  (+10.85, PORT_BOOM_Y, +1.18), energy=36.0, color=(0.20, 0.92, 0.58), radius=0.20)
    add_int_point(scene, "K_PilotFill", (+10.05, PORT_BOOM_Y + 0.35, +1.68), energy=75.0, color=(0.90, 0.95, 1.0), radius=0.28)
    add_int_point(scene, "K_WSOGlow",   (+8.15,  PORT_BOOM_Y, +1.36), energy=48.0, color=(0.24, 0.80, 0.96), radius=0.22)
    add_int_point(scene, "K_WSOFill",   (+7.10,  PORT_BOOM_Y + 0.32, +1.85), energy=85.0, color=(0.92, 0.96, 1.0), radius=0.30)

    # Walkable Varda Stealth Ops Cabin (X = -6.2 .. +4.0, Y = -1.2 .. +1.2, Z = 0.0 .. +2.5)
    for lx in (-2.0, 0.0, +2.0):
        add_int_area(scene, f"K_SpineTop_{lx:+.0f}", (lx, 0.0, 2.28), (lx, 0.0, 0.0),
                     energy=95.0, color=(0.84, 0.94, 1.0), size=1.4, size_y=0.55)
    add_int_area(scene, "K_RackWash", (0.0, +0.35, 1.72), (0.0, -1.35, 0.92),
                 energy=165.0, color=(0.94, 0.97, 1.0), size=2.6, size_y=0.85)
    add_int_point(scene, "K_JumpseatWash", (0.0, +0.85, 1.56), energy=120.0, color=(0.84, 0.94, 1.0), radius=0.32)
    add_int_point(scene, "K_EngManifold",  (-4.95, 0.0, 1.38), energy=260.0, color=(0.18, 0.68, 1.0), radius=0.45)
    add_int_point(scene, "K_PowerWarm",    (-1.00, -0.82, 0.56), energy=55.0, color=(0.96, 0.74, 0.34), radius=0.28)
    add_int_point(scene, "K_FloorTrench",  (0.0, 0.0, -0.05), energy=38.0, color=(0.20, 0.84, 1.0), radius=0.24)


def render_kestrel_shots(
    scene: bpy.types.Scene,
    tmp_png: str,
    report: dict[str, Any],
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    os.makedirs(KESTREL_OUT_DIR, exist_ok=True)
    tarmac_objs = spawn_daylight_tarmac_apron(scene, z_ground=KES_GROUND_Z, pad_rx=22.0, pad_ry=20.0, slab_scale=0.16)

    try:
        # ---- KESTREL SHOT 1: Dramatic Daylight Tarmac 3/4 Hero (Asymmetric Twin-Boom & 2.2:1 Gull Wings!) ----
        clear_lights_and_cameras(scene)
        configure_cycles(scene, 1360, 800, samples=104, exposure=0.22)
        set_daylight_sky(scene, strength=2.65)
        # Crisp 24-deg cross-raking afternoon daylight sun -> razor shadows & gleaming brushed titanium chines!
        add_raking_daylight_sun(scene, "KestrelHeroSun", azimuth_deg=96.0, elevation_deg=24.0, energy=7.4)
        add_kestrel_interior_lights(scene)
        # Front-port-biased elevated 3/4 frames razor Tandem Cockpit Nacelle foreground-left + Stbd Weapons Boom,
        # towering Folding Radar Blade Fin & extended 18.2m Stbd Recon Wing sweeping cleanly across right!
        cam = add_camera(scene, (33.5, 22.0, 8.6), (0.4, -2.5, 1.15), lens=33.5)
        cam.data.clip_end = 1000.0
        shot1 = render_to_u8(scene, tmp_png)
        sz1 = save_jpeg_under_limit(os.path.join(KESTREL_OUT_DIR, "kestrel_v5_1_hero_3q_daylight.jpg"), shot1)
        print(f"[preview_s4] Kestrel Shot 1 saved ({sz1 // 1024} KB)", flush=True)

        # ---- KESTREL SHOT 2A: Dramatic Aft 3/4 Staggered 2D Vector Nozzles, Blast Trough & Radar Fin ----
        clear_lights_and_cameras(scene)
        configure_cycles(scene, 760, 820, samples=96, exposure=0.22)
        set_daylight_sky(scene, strength=2.65)
        add_raking_daylight_sun(scene, "KestrelAftSun", azimuth_deg=-96.0, elevation_deg=24.0, energy=7.2)
        # Subtle internal blue-cyan afterburner throat bounce inside the staggered 2D vector nozzles!
        add_point_light(scene, "NozPortGlow", (-15.35, +2.85, +0.86), energy=950.0, color=(0.20, 0.66, 1.0), radius=0.45)
        add_point_light(scene, "NozStbdGlow", (-13.55, -3.45, +0.96), energy=950.0, color=(0.20, 0.66, 1.0), radius=0.45)
        add_kestrel_interior_lights(scene)
        cam = add_camera(scene, (-32.5, -20.0, 6.6), (-2.2, -1.8, 1.25), lens=30.0)
        cam.data.clip_end = 1000.0
        aft_img = render_to_u8(scene, tmp_png)

        # ---- KESTREL SHOT 2B: Top-Down Orthographic Daylight Planform (Proves Bold Asymmetric Silhouette!) ----
        clear_lights_and_cameras(scene)
        configure_cycles(scene, 680, 820, samples=96, exposure=0.22)
        set_daylight_sky(scene, strength=2.65)
        add_raking_daylight_sun(scene, "KestrelPlanSun", azimuth_deg=58.0, elevation_deg=26.0, energy=7.2)
        add_kestrel_interior_lights(scene)
        # Nose points straight UP (+X -> +Y_screen) cleanly with Port Cockpit Boom on left & Long Stbd Wing on right!
        add_ortho_top_camera(scene, center_xy=(+0.8, -3.3), z_height=56.0, ortho_scale=40.5, roll_deg=-90.0)
        plan_img = render_to_u8(scene, tmp_png)

        shot2 = compose_borderless_row([aft_img, plan_img], out_w=1360, out_h=820, weights=[0.53, 0.47])
        sz2 = save_jpeg_under_limit(os.path.join(KESTREL_OUT_DIR, "kestrel_v5_2_aft_nozzles_and_planform.jpg"), shot2)
        print(f"[preview_s4] Kestrel Shot 2 saved ({sz2 // 1024} KB)", flush=True)

        # ---- KESTREL SHOT 3A: Tandem Fighter / WSO Stealth Cockpit POV (Crystal-Clear Single-Pane Canopy!) ----
        clear_lights_and_cameras(scene)
        configure_cycles(scene, 780, 700, samples=96, exposure=0.44)
        set_daylight_sky(scene, strength=2.10)
        add_raking_daylight_sun(scene, "KestrelCockpitSun", azimuth_deg=44.0, elevation_deg=24.0, energy=5.8)
        add_kestrel_interior_lights(scene)
        add_int_area(scene, "K_CockpitKey", (+7.65, PORT_BOOM_Y + 0.25, +2.05),
                     (+9.50, PORT_BOOM_Y, +1.00), energy=120.0, color=(0.94, 0.96, 1.0), size=0.85, size_y=0.55)
        # Clean over-shoulder tandem POV centered cleanly inside WSO bubble looking forward over WSO console + Pilot seat + HUD!
        cam = add_camera(scene, (+7.34, PORT_BOOM_Y + 0.14, +1.64), (+11.25, PORT_BOOM_Y - 0.08, +1.00), lens=16.0)
        cam.data.clip_start = 0.04
        cam.data.clip_end = 500.0
        cockpit_img = render_to_u8(scene, tmp_png)

        # ---- KESTREL SHOT 3B: Compact Walkable Varda Stealth Ops Cabin (S1 Modules + Floor Trench + S2 Engine!) ----
        clear_lights_and_cameras(scene)
        configure_cycles(scene, 780, 700, samples=96, exposure=0.52)
        set_interior_ambient_world(scene, strength=0.25)
        add_kestrel_interior_lights(scene)
        add_int_area(scene, "K_CabinCamFill", (+2.20, +0.15, +1.85), (-2.0, -0.35, +1.0),
                     energy=85.0, color=(0.88, 0.95, 1.0), size=1.4, size_y=0.9)
        cam = add_camera(scene, (+2.38, +0.26, +1.36), (-4.60, -0.18, +1.10), lens=20.0)
        cam.data.clip_start = 0.04
        cam.data.clip_end = 120.0
        cabin_img = render_to_u8(scene, tmp_png)

        shot3 = compose_multi_panel(
            [
                (cockpit_img, "A. TANDEM PILOT + WSO STEALTH COCKPIT // MFDS, HUD & GOLD CANOPY"),
                (cabin_img,   "B. WALKABLE VARDA STEALTH OPS CABIN // 6X S1 RACK + S2 ENGINE BAY"),
            ],
            "KESTREL V5 // VARDA AEROSPACE TANDEM COCKPIT & WALKABLE STEALTH CABIN",
            f"{report['length']:.1f}M L | {report['triangles']:,d} TRIS",
            accent_rgb=(68, 108, 136),
            out_w=1380,
            out_h=700,
        )
        shot3_clean = compose_borderless_row([cockpit_img, cabin_img], out_w=1280, out_h=640)
        sz3 = save_jpeg_under_limit(os.path.join(KESTREL_OUT_DIR, "kestrel_v5_3_stealth_cabin_and_cockpit.jpg"), shot3)
        print(f"[preview_s4] Kestrel Shot 3 saved ({sz3 // 1024} KB)", flush=True)
        return shot1, shot2, shot3, shot3_clean
    finally:
        remove_objs(tarmac_objs)


# ---------------------------------------------------------------------------
# SHIP #6 RENDERS — SOVEREIGN V5 (Aurelian Works Asymmetric Salvage Frigate)
# ---------------------------------------------------------------------------

def add_sovereign_interior_lights(scene: bpy.types.Scene) -> None:
    """Warm grounded cinema lighting inside Sovereign's Bridge, Mess Corridor & 2-Story Reactor Cathedral."""
    # 1. Offset Starboard Panoramic Command Bridge (X = +12..+22, Y = -5.60, Z = +3.30..+6.52)
    add_int_area(scene, "S_BridgeWarmKey", (+14.6, BRIDGE_CY - 1.2, UPPER_DECK_Z + 2.95),
                 (+17.2, BRIDGE_CY + 0.3, UPPER_DECK_Z + 1.0), energy=420.0, color=(1.0, 0.91, 0.78), size=2.8, size_y=1.8)
    add_int_area(scene, "S_BridgeHelmKey", (+18.6, BRIDGE_CY, UPPER_DECK_Z + 2.88),
                 (+19.6, BRIDGE_CY, UPPER_DECK_Z + 1.0), energy=280.0, color=(0.94, 0.97, 1.0), size=2.6, size_y=1.4)
    add_int_point(scene, "S_HoloCyan",   (+16.85, BRIDGE_CY, UPPER_DECK_Z + 1.48), energy=220.0, color=(0.14, 0.84, 1.0), radius=0.45)
    add_int_point(scene, "S_HoloGold",   (+16.85, BRIDGE_CY, UPPER_DECK_Z + 1.32), energy=95.0,  color=(1.0, 0.68, 0.22), radius=0.25)
    add_int_point(scene, "S_ThroneRim",  (+13.40, BRIDGE_CY - 1.9, UPPER_DECK_Z + 2.15), energy=220.0, color=(1.0, 0.90, 0.76), radius=0.40)

    # 2. Main Upper Corridor, Officers' Mess Lounge & Captain's Ready Room (X = -1..+9, Y = 0, Z = +3.30..+6.50)
    for lx in (+0.0, +4.0, +8.0):
        add_int_area(scene, f"S_CorrTop_{lx:+.0f}", (lx, 0.0, UPPER_DECK_Z + 2.96),
                     (lx, 0.0, UPPER_DECK_Z), energy=250.0, color=(1.0, 0.92, 0.80), size=2.4, size_y=1.1)
    add_int_area(scene, "S_MessWarm", (+4.0, +2.75, UPPER_DECK_Z + 2.82),
                 (+4.0, +2.90, UPPER_DECK_Z + 0.8), energy=360.0, color=(1.0, 0.90, 0.74), size=2.6, size_y=1.4)
    add_int_area(scene, "S_ReadyWarm", (+4.0, -2.75, UPPER_DECK_Z + 2.82),
                 (+4.0, -2.90, UPPER_DECK_Z + 0.8), energy=280.0, color=(1.0, 0.90, 0.76), size=2.4, size_y=1.3)
    add_int_point(scene, "S_CorrGrateGlow", (+3.2, 0.0, UPPER_DECK_Z - 0.06), energy=55.0, color=(0.98, 0.66, 0.24), radius=0.30)
    add_int_point(scene, "S_LifeSuppGlow",  (+0.45, -1.55, UPPER_DECK_Z + 1.45), energy=120.0, color=(0.24, 0.92, 0.62), radius=0.36)

    # 3. 2-Story Parabolic Reactor Cathedral & Engineering Bay (X = -14..-2.5, Y = -4.8..+4.8, Z = 0.0..+6.55)
    add_int_area(scene, "S_ReactTop1", (-6.2, -0.4, +5.95), (-8.5, +0.2, +1.5),
                 energy=1450.0, color=(0.94, 0.96, 1.0), size=4.6, size_y=3.2)
    add_int_area(scene, "S_ReactTop2", (-11.2, +0.2, +5.95), (-10.6, +0.3, +2.2),
                 energy=1150.0, color=(1.0, 0.92, 0.80), size=4.2, size_y=3.0)
    add_int_area(scene, "S_PortBaysWash", (-7.8, +1.0, +4.20), (-8.0, +4.2, +1.4),
                 energy=760.0, color=(1.0, 0.93, 0.82), size=4.0, size_y=2.0)
    add_int_point(scene, "S_ReactorGoldLo", (-9.4, +0.35, +1.95), energy=520.0, color=(1.0, 0.58, 0.16), radius=0.65)
    add_int_point(scene, "S_ReactorGoldHi", (-9.4, +0.35, +4.45), energy=480.0, color=(1.0, 0.60, 0.18), radius=0.65)
    add_int_point(scene, "S_JumpViolet",    (-10.2, -2.55, +2.15), energy=340.0, color=(0.36, 0.54, 1.0), radius=0.52)
    add_int_point(scene, "S_ShieldCyan",    (-5.2, +3.35, +1.45), energy=160.0, color=(0.14, 0.84, 1.0), radius=0.38)
    add_int_point(scene, "S_RampCargoWarm", (-14.2, 0.0, +2.25), energy=460.0, color=(1.0, 0.90, 0.74), radius=0.60)


def render_sovereign_shots(
    scene: bpy.types.Scene,
    tmp_png: str,
    report: dict[str, Any],
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    os.makedirs(SOVEREIGN_OUT_DIR, exist_ok=True)
    tarmac_objs = spawn_daylight_tarmac_apron(scene, z_ground=SOV_GROUND_Z, pad_rx=32.0, pad_ry=22.0, slab_scale=0.10)

    try:
        # ---- SOVEREIGN SHOT 1: Dramatic Daylight Tarmac 3/4 Hero (Curved Saucer, Tucked Salvage Keel & Offset Bridge!) ----
        clear_lights_and_cameras(scene)
        configure_cycles(scene, 1360, 800, samples=104, exposure=0.20)
        set_daylight_sky(scene, strength=2.65)
        # Crisp 24-deg cross-raking daylight sun -> monumental architectural shadow under curved saucer over salvage keel!
        add_raking_daylight_sun(scene, "SovereignHeroSun", azimuth_deg=-16.0, elevation_deg=24.0, energy=7.2)
        add_sovereign_interior_lights(scene)
        # Front-starboard 3/4 showcases Offset Starboard Panoramic Bridge Wing + Twin Articulated Salvage Arms +
        # Sweeping Chalk-Bone Curved Upper Carapace + Slimmer Tucked Mechanical Keel + Outrigger Ion Nacelles!
        cam = add_camera(scene, (44.5, -33.5, 10.6), (1.2, -1.2, 2.55), lens=34.5)
        cam.data.clip_end = 1000.0
        shot1 = render_to_u8(scene, tmp_png)
        sz1 = save_jpeg_under_limit(os.path.join(SOVEREIGN_OUT_DIR, "sovereign_v5_1_hero_3q_daylight.jpg"), shot1)
        print(f"[preview_s4] Sovereign Shot 1 saved ({sz1 // 1024} KB)", flush=True)

        # ---- SOVEREIGN SHOT 2A: Pure Full-Length Side Profile on Daylight Tarmac (Proves Curved Overhang + Keel!) ----
        clear_lights_and_cameras(scene)
        configure_cycles(scene, 1360, 410, samples=96, exposure=0.20)
        set_daylight_sky(scene, strength=2.65)
        add_raking_daylight_sun(scene, "SovereignProfileSun", azimuth_deg=-42.0, elevation_deg=24.0, energy=7.0)
        add_sovereign_interior_lights(scene)
        cam = add_camera(scene, (0.0, -98.0, 2.9), (0.0, 0.0, 2.85), lens=53.0)
        cam.data.clip_end = 1000.0
        profile_img = render_to_u8(scene, tmp_png)

        # ---- SOVEREIGN SHOT 2B: Dramatic Aft Low-3/4 Twin Parabolic Outrigger Nacelles + Lowered Salvage Ramp! ----
        clear_lights_and_cameras(scene)
        configure_cycles(scene, 1360, 500, samples=96, exposure=0.20)
        set_daylight_sky(scene, strength=2.65)
        add_raking_daylight_sun(scene, "SovereignAftSun", azimuth_deg=-118.0, elevation_deg=24.0, energy=7.0)
        for ey in (-11.65, +11.65):
            add_point_light(scene, f"SovIonGlow_{ey:+.0f}", (-24.4, ey, +5.20), energy=2600.0, color=(0.20, 0.66, 1.0), radius=1.2)
        add_sovereign_interior_lights(scene)
        cam = add_camera(scene, (-50.5, -31.5, 8.6), (-3.5, 0.0, 2.95), lens=32.5)
        cam.data.clip_end = 1000.0
        stern_img = render_to_u8(scene, tmp_png)

        shot2 = compose_stacked_split(profile_img, stern_img, out_w=1360, out_h=880, top_frac=0.44)
        sz2 = save_jpeg_under_limit(os.path.join(SOVEREIGN_OUT_DIR, "sovereign_v5_2_aft_nacelles_and_profile.jpg"), shot2)
        print(f"[preview_s4] Sovereign Shot 2 saved ({sz2 // 1024} KB)", flush=True)

        # ---- SOVEREIGN SHOT 3A: Eye-Level Inside Offset Starboard Panoramic Command Bridge (100% Unobstructed!) ----
        clear_lights_and_cameras(scene)
        configure_cycles(scene, 640, 680, samples=96, exposure=0.44)
        set_daylight_sky(scene, strength=2.10)
        add_raking_daylight_sun(scene, "SovBridgeSun", azimuth_deg=-26.0, elevation_deg=24.0, energy=5.8)
        add_sovereign_interior_lights(scene)
        # Positioned cleanly inside open aft-port Bridge space looking forward-starboard across Throne, Holo Table, Helm & Windows!
        cam = add_camera(scene, (+13.15, BRIDGE_CY + 2.35, UPPER_DECK_Z + 1.94),
                         (+19.8, BRIDGE_CY - 0.60, UPPER_DECK_Z + 1.28), lens=17.5)
        cam.data.clip_start = 0.05
        cam.data.clip_end = 800.0
        bridge_img = render_to_u8(scene, tmp_png)

        # ---- SOVEREIGN SHOT 3B: Eye-Level Aurelian Naval Corridor + Officers' Mess Lounge ----
        clear_lights_and_cameras(scene)
        configure_cycles(scene, 640, 680, samples=96, exposure=0.46)
        set_interior_ambient_world(scene, strength=0.30)
        add_sovereign_interior_lights(scene)
        cam = add_camera(scene, (-1.15, -0.82, UPPER_DECK_Z + 1.58),
                         (+6.20, +0.92, UPPER_DECK_Z + 1.36), lens=18.5)
        cam.data.clip_start = 0.05
        cam.data.clip_end = 150.0
        mess_img = render_to_u8(scene, tmp_png)

        # ---- SOVEREIGN SHOT 3C: Eye-Level 2-Story Parabolic Reactor Cathedral & Engineering Bay ----
        clear_lights_and_cameras(scene)
        configure_cycles(scene, 640, 680, samples=96, exposure=0.46)
        set_interior_ambient_world(scene, strength=0.25)
        add_sovereign_interior_lights(scene)
        add_int_area(scene, "S_EngCamFill", (-3.8, +0.8, +3.6), (-10.2, -0.4, +1.8),
                     energy=520.0, color=(0.94, 0.96, 1.0), size=2.8, size_y=1.8)
        cam = add_camera(scene, (-3.80, +0.90, +2.25), (-10.8, -0.75, +2.38), lens=17.0)
        cam.data.clip_start = 0.05
        cam.data.clip_end = 150.0
        eng_img = render_to_u8(scene, tmp_png)

        shot3 = compose_multi_panel(
            [
                (bridge_img, "A. OFFSET PANORAMIC BRIDGE // HOLO CIC + THRONE"),
                (mess_img,   "B. NAVAL CORRIDOR + OFFICERS' MESS LOUNGE"),
                (eng_img,    "C. 2-STORY REACTOR CATHEDRAL + JUMP SPOOL"),
            ],
            "SOVEREIGN V5 // AURELIAN WORKS WALKABLE MULTI-DECK FRIGATE INTERIOR",
            f"{report['length']:.1f}M L | {report['triangles']:,d} TRIS",
            accent_rgb=(136, 114, 78),
            out_w=1380,
            out_h=700,
        )
        shot3_clean = compose_borderless_row([bridge_img, mess_img, eng_img], out_w=1320, out_h=660)
        sz3 = save_jpeg_under_limit(os.path.join(SOVEREIGN_OUT_DIR, "sovereign_v5_3_bridge_mess_and_engineering.jpg"), shot3)
        print(f"[preview_s4] Sovereign Shot 3 saved ({sz3 // 1024} KB)", flush=True)
        return shot1, shot2, shot3, shot3_clean
    finally:
        remove_objs(tarmac_objs)


# ---------------------------------------------------------------------------
# Master Track S4 Pipeline: Build Both Ships + Render All 7 Verified JPEGs!
# ---------------------------------------------------------------------------

def main() -> int:
    t0 = time.time()
    os.makedirs(SHIPS_V5_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    with tempfile.TemporaryDirectory(prefix="s4_renders_") as td:
        tmp_png = os.path.join(td, "frame.png")

        # 1. Build, Export & Render KESTREL V5 (Varda Aerospace Asymmetric Stealth Gunship)
        print("[preview_s4] === PHASE 1: KESTREL V5 (VARDA AEROSPACE) ===", flush=True)
        clear_objects(scene)
        _k_objs, k_rep = build_kestrel_v5_scene(scene, export_glb=True)
        k1, k2, k3, k3_clean = render_kestrel_shots(scene, tmp_png, k_rep)

        # 2. Build, Export & Render SOVEREIGN V5 (Aurelian Works Asymmetric Salvage Frigate)
        print("[preview_s4] === PHASE 2: SOVEREIGN V5 (AURELIAN WORKS) ===", flush=True)
        clear_objects(scene)
        _s_objs, s_rep = build_sovereign_v5_scene(scene, export_glb=True)
        s1, s2, s3, s3_clean = render_sovereign_shots(scene, tmp_png, s_rep)

        # 3. Assemble Crisp 3x2 Master Showcase Sheet (1400x900, < 480 KB)
        sheet = build_master_6up_sheet(
            [
                ("1. KESTREL V5 // ASYMMETRIC TWIN-BOOM HERO", k1),
                ("2. KESTREL V5 // 2D NOZZLES + TOP PLANFORM", k2),
                ("3. KESTREL V5 // TANDEM COCKPIT + STEALTH CABIN", k3_clean),
                ("4. SOVEREIGN V5 // CURVED CARAPACE + SALVAGE KEEL", s1),
                ("5. SOVEREIGN V5 // PROFILE + PARABOLIC NACELLES", s2),
                ("6. SOVEREIGN V5 // BRIDGE, MESS + REACTOR BAY", s3_clean),
            ],
            k_rep,
            s_rep,
            out_w=1400,
            out_h=900,
        )
        sheet_path = os.path.join(SHIPS_V5_DIR, "ships_s4_master_sheet_6up.jpg")
        sz_sheet = save_jpeg_under_limit(sheet_path, sheet, max_bytes=455_000, max_w=1400, max_h=900)
        elapsed = time.time() - t0
        print(
            f"[preview_s4] ALL COMPLETE in {elapsed:.1f}s | 6-up sheet ({sz_sheet // 1024} KB) -> {sheet_path}",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

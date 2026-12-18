"""Builds, exports, and renders the AAA High-Poly Orbital Station, Drydock & Navigable Spaceport Deck v2 Kit (`orbital_v2`).

Usage (ALWAYS run on 96-core AWS worker via Tools/cloud_blender.py — NEVER local Mac Blender!):
    python3 Tools/cloud_blender.py blender Tools/blender/loc_kit/preview_orbital_v2.py \
      --sync-out SourceAssets/generated/loc_kit/orbital_v2

Outputs into SourceAssets/generated/loc_kit/orbital_v2/:
  - 30 visual GLBs (<name>.glb) + 30 collision GLBs (<name>_c.glb)
  - orbital_v2_components.json (sockets, bounds, tri counts, materials, portal clearances)
  - orbital_v2_stations_manifest.json (instance counts & tri counts for all 3 orbital archetypes)
  - 6 crisp 1600x900 Cycles renders (samples=64 + OpenImageDenoise):
      1. orb_1_component_catalogue.jpg
      2. orb_2_highport_concord_hero.jpg
      3. orb_3_drydock_and_pad_closeup.jpg
      4. orb_4_panoramic_concourse_interior.jpg
      5. orb_5_engineering_reactor_interior.jpg
      6. orb_6_archetype_variants_compare.jpg
"""

from __future__ import annotations

import json
import math
import os
import sys
import tempfile
import time
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from loc_kit import orbital_v2_components as oc  # noqa: E402
from loc_kit import orbital_v2_composer as comp  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import clear_scene  # noqa: E402

OUT_DIR = oc.ORB_OUT_DIR

# Crisp 5x7 bitmap font for contact-sheet headers & comparison banners
FONT_5X7: dict[str, list[str]] = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    "|": ["00100", "00100", "00100", "00100", "00100", "00100", "00100"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    ",": ["00000", "00000", "00000", "00000", "00100", "00100", "01000"],
}

CAT_COLORS: dict[str, tuple[int, int, int]] = {
    "1_orbital_exterior":    (62,  188, 242),
    "2_navigable_interiors": (244, 178, 64),
    "3_orbital_props":       (110, 218, 134),
}


def draw_text(img: np.ndarray, text: str, x0: int, y0: int, scale: int = 1, color=(238, 244, 252)) -> None:
    h, w, _ = img.shape
    cx = x0
    col = np.array(color, dtype=np.uint8)
    for ch in text.upper():
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    px0, py0 = cx + gx * scale, y0 + gy * scale
                    px1, py1 = px0 + scale, py0 + scale
                    if px1 > 0 and py1 > 0 and px0 < w and py0 < h:
                        img[max(0, py0):min(h, py1), max(0, px0):min(w, px1)] = col
        cx += 6 * scale


def save_rgb_jpeg(path_jpg: str, rgb_u8: np.ndarray, quality: int = 93) -> None:
    os.makedirs(os.path.dirname(path_jpg), exist_ok=True)
    try:
        from PIL import Image
        Image.fromarray(rgb_u8, mode="RGB").save(path_jpg, format="JPEG", quality=quality, subsampling=0)
        return
    except Exception:
        pass
    h, w, _ = rgb_u8.shape
    srgb = rgb_u8[::-1, :, :].astype(np.float32) / 255.0
    lin = np.where(srgb <= 0.04045, srgb / 12.92, np.power((srgb + 0.055) / 1.055, 2.4))
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = lin
    img = bpy.data.images.new("_tmp_orb_jpg", width=w, height=h, alpha=False)
    img.pixels.foreach_set(rgba.reshape(-1))
    sc = bpy.context.scene
    old_vt, old_exp = sc.view_settings.view_transform, sc.view_settings.exposure
    old_fmt, old_q = sc.render.image_settings.file_format, sc.render.image_settings.quality
    try:
        sc.view_settings.view_transform = "Standard"
        try:
            sc.view_settings.look = "None"
        except Exception:
            pass
        sc.view_settings.exposure = 0.0
        sc.render.image_settings.file_format = "JPEG"
        sc.render.image_settings.quality = quality
        img.save_render(path_jpg, scene=sc)
    finally:
        sc.view_settings.view_transform = old_vt
        sc.view_settings.exposure = old_exp
        sc.render.image_settings.file_format = old_fmt
        sc.render.image_settings.quality = old_q
        bpy.data.images.remove(img)


def read_image_u8(filepath: str) -> np.ndarray:
    img = bpy.data.images.load(filepath, check_existing=False)
    w, h = img.size[0], img.size[1]
    pix = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(pix)
    bpy.data.images.remove(img)
    arr = pix.reshape(h, w, 4)[::-1, :, :3]
    return np.clip(np.round(arr * 255.0), 0, 255).astype(np.uint8)


# ---------------------------------------------------------------------------
# Camera, Lighting & Deep-Space Starfield World Helpers
# ---------------------------------------------------------------------------
def clear_scene_keep_cache(scene: bpy.types.Scene) -> None:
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
    samples: int = 64,
    exposure: float = 0.0,
) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.018
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 93
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 28.0) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("OrbCam")
    cam_data.lens = lens
    cam_data.clip_start = 0.08
    cam_data.clip_end = 8000.0
    cam_obj = bpy.data.objects.new("OrbCam", cam_data)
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
    rot_deg=(0, 0, 0),
    size: float = 1.0,
    spot_deg: float = 75.0,
    spot_blend: float = 0.35,
    angle_deg: float = 0.8,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, type=ltype)
    ldata.energy = energy
    ldata.color = color
    if ltype == "AREA":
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
    lobj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    collection.objects.link(lobj)
    return lobj


def aim_light(obj: bpy.types.Object, target) -> None:
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def set_studio_world(scene: bpy.types.Scene) -> None:
    world = bpy.data.worlds.new("OrbStudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.90
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.04, 0.05, 0.07, 1.0)
    e1 = ramp.color_ramp.elements.new(0.50)
    e1.color = (0.08, 0.11, 0.16, 1.0)
    ramp.color_ramp.elements[1].position = 0.90
    ramp.color_ramp.elements[1].color = (0.14, 0.18, 0.25, 1.0)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.35
    mr.inputs["From Max"].default_value = 0.75
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def set_deep_space_world(
    scene: bpy.types.Scene,
    earthshine_col: tuple[float, float, float] = (0.08, 0.16, 0.28),
    earthshine_strength: float = 0.36,
) -> None:
    """Crisp deep-space procedural starfield (camera ray) + subtle planetary earthshine fill (indirect ray)."""
    world = bpy.data.worlds.new("OrbSpaceWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (920, 0)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (680, 0)
    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (400, 260)

    # Indirect earthshine fill (gentle planetary bounce so shadowed aerospace metal reads richly!)
    bg_fill = nt.nodes.new("ShaderNodeBackground")
    bg_fill.location = (400, -140)
    bg_fill.inputs["Color"].default_value = (*earthshine_col, 1.0)
    bg_fill.inputs["Strength"].default_value = earthshine_strength

    # Camera ray deep space starfield + subtle cosmic dust band
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 120)

    # Fine bright pinpoint stars (high-density Voronoi)
    v_fine = nt.nodes.new("ShaderNodeTexVoronoi")
    v_fine.location = (-560, 260)
    v_fine.inputs["Scale"].default_value = 210.0
    nt.links.new(tc.outputs["Generated"], v_fine.inputs["Vector"])

    r_fine = nt.nodes.new("ShaderNodeValToRGB")
    r_fine.location = (-300, 260)
    r_fine.color_ramp.elements[0].position = 0.0
    r_fine.color_ramp.elements[0].color = (1.0, 0.96, 0.90, 1.0)
    r_fine.color_ramp.elements[1].position = 0.068
    r_fine.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(v_fine.outputs["Distance"], r_fine.inputs["Fac"])

    # Larger blue-white hero stars (medium-density Voronoi)
    v_big = nt.nodes.new("ShaderNodeTexVoronoi")
    v_big.location = (-560, 20)
    v_big.inputs["Scale"].default_value = 72.0
    nt.links.new(tc.outputs["Generated"], v_big.inputs["Vector"])

    r_big = nt.nodes.new("ShaderNodeValToRGB")
    r_big.location = (-300, 20)
    r_big.color_ramp.elements[0].position = 0.0
    r_big.color_ramp.elements[0].color = (0.78, 0.90, 1.0, 1.0)
    r_big.color_ramp.elements[1].position = 0.042
    r_big.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(v_big.outputs["Distance"], r_big.inputs["Fac"])

    # Faint galactic dust nebula tint in deep space void
    n_neb = nt.nodes.new("ShaderNodeTexNoise")
    n_neb.location = (-560, -220)
    n_neb.inputs["Scale"].default_value = 3.2
    n_neb.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Generated"], n_neb.inputs["Vector"])

    r_neb = nt.nodes.new("ShaderNodeValToRGB")
    r_neb.location = (-300, -220)
    r_neb.color_ramp.elements[0].position = 0.35
    r_neb.color_ramp.elements[0].color = (0.002, 0.003, 0.007, 1.0)
    r_neb.color_ramp.elements[1].position = 0.78
    r_neb.color_ramp.elements[1].color = (0.012, 0.022, 0.046, 1.0)
    nt.links.new(n_neb.outputs["Fac"], r_neb.inputs["Fac"])

    # Combine stars + nebula
    add1 = nt.nodes.new("ShaderNodeMix")
    add1.data_type = "RGBA"
    add1.blend_type = "ADD"
    add1.inputs[0].default_value = 1.0
    add1.location = (20, 160)
    nt.links.new(r_fine.outputs["Color"], add1.inputs[6])
    nt.links.new(r_big.outputs["Color"], add1.inputs[7])

    add2 = nt.nodes.new("ShaderNodeMix")
    add2.data_type = "RGBA"
    add2.blend_type = "ADD"
    add2.inputs[0].default_value = 1.0
    add2.location = (200, 100)
    nt.links.new(add1.outputs[2], add2.inputs[6])
    nt.links.new(r_neb.outputs["Color"], add2.inputs[7])

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.location = (400, 100)
    bg_cam.inputs["Strength"].default_value = 2.6
    nt.links.new(add2.outputs[2], bg_cam.inputs["Color"])

    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_fill.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])


def setup_space_lighting(scene: bpy.types.Scene, col: bpy.types.Collection, archetype: str = "concord") -> None:
    """Dramatic deep-space orbital sunlight, crisp rim-lighting, planet bounce, and practical drydock/pad floods."""
    if archetype == "concord":
        # Deeper cosmic contrast with subtle sapphire earthshine fill so sunlit bevels & rims POP!
        set_deep_space_world(scene, earthshine_col=(0.05, 0.12, 0.26), earthshine_strength=0.22)
        # Razor-sharp raking orbital key sunlight carving ceramic rings, drydock trusses & crinkled gold MLI foil!
        sun = add_light(col, "OrbitalSun", "SUN", (0, 0, 50), energy=7.2, color=(1.0, 0.95, 0.88), angle_deg=0.55)
        aim_light(sun, (+28.0, -32.0, -22.0))
        # Luminous sapphire planetshine bounce kissing the ventral underside of both 46m Habitat Rings & Drydock!
        p_bounce = add_light(col, "PlanetShineBounce", "AREA", (24.0, -48.0, -36.0), energy=165000.0, color=(0.20, 0.58, 1.0), size=56.0)
        aim_light(p_bounce, (12.0, 0.0, 14.0))
        # Practical Illuminated Ship-Repair Drydock Work Floodlights along all 6 arches!
        for idx, dx in enumerate((22.0, 27.6, 33.2, 38.8, 44.4, 50.0)):
            sp = add_light(col, f"DrydockFlood_{idx}", "SPOT", (dx, 0.0, 7.8), energy=11500.0, color=(1.0, 0.86, 0.66), size=0.55, spot_deg=92.0, spot_blend=0.45)
            aim_light(sp, (dx, 0.0, -1.6))
        # Hangar atmospheric cyan rim spill + bright grazing Vacuum Landing Pad floodlights!
        add_light(col, "EastHangarCyan", "POINT", (19.5, 0.0, 2.2), energy=6800.0, color=(0.16, 0.86, 1.0), size=1.4)
        add_light(col, "NWHangarCyan", "POINT", (-13.0, 13.0, 6.2), energy=6400.0, color=(0.16, 0.86, 1.0), size=1.4)
        sp_pad1 = add_light(col, "PadFlood_NW", "SPOT", (-14.5, 25.0, 10.5), energy=14000.0, color=(1.0, 0.92, 0.80), size=0.65, spot_deg=98.0, spot_blend=0.48)
        aim_light(sp_pad1, (-21.0, 21.0, 3.8))
        sp_pad2 = add_light(col, "PadFlood_SE", "SPOT", (30.5, -9.2, 7.4), energy=18500.0, color=(1.0, 0.88, 0.70), size=0.65, spot_deg=100.0, spot_blend=0.45)
        aim_light(sp_pad2, (30.5, -16.5, -2.0))
        add_light(col, "PadRim_SE", "AREA", (23.0, -23.0, 3.8), energy=4200.0, color=(0.40, 0.78, 1.0), size=4.5)

    elif archetype == "frontier":
        set_deep_space_world(scene, earthshine_col=(0.14, 0.06, 0.025), earthshine_strength=0.24)
        sun = add_light(col, "FrontierSun", "SUN", (0, 0, 50), energy=6.8, color=(1.0, 0.82, 0.60), angle_deg=0.9)
        aim_light(sun, (+28.0, +24.0, -24.0))
        p_bounce = add_light(col, "FrontierPlanetBounce", "AREA", (26.0, 48.0, -34.0), energy=130000.0, color=(1.0, 0.44, 0.14), size=50.0)
        aim_light(p_bounce, (0.0, 0.0, 4.0))
        for idx, dx in enumerate((13.0, 18.5, 24.0, 29.5)):
            add_light(col, f"FrontDockAmber_{idx}", "POINT", (dx, 0.0, 4.6), energy=7500.0, color=(1.0, 0.52, 0.10), size=0.9)
        sp_fp = add_light(col, "FrontPadFlood", "SPOT", (-9.0, -7.5, 7.5), energy=14500.0, color=(1.0, 0.70, 0.28), size=0.6, spot_deg=95.0, spot_blend=0.48)
        aim_light(sp_fp, (-13.0, -13.5, 0.5))

    else:
        set_deep_space_world(scene, earthshine_col=(0.04, 0.14, 0.24), earthshine_strength=0.22)
        sun = add_light(col, "ResearchSun", "SUN", (0, 0, 50), energy=7.2, color=(0.94, 0.98, 1.0), angle_deg=0.6)
        aim_light(sun, (+26.0, +28.0, -20.0))
        p_bounce = add_light(col, "ResearchPlanetBounce", "AREA", (24.0, 46.0, -34.0), energy=145000.0, color=(0.16, 0.84, 1.0), size=48.0)
        aim_light(p_bounce, (0.0, 0.0, 8.0))
        add_light(col, "ResCoreTeal", "POINT", (0.0, 0.0, 7.6), energy=9500.0, color=(0.14, 0.98, 0.88), size=1.2)
        sp_rp = add_light(col, "ResPadFlood", "SPOT", (0.0, -10.5, 6.2), energy=12500.0, color=(0.90, 0.97, 1.0), size=0.6, spot_deg=96.0, spot_blend=0.48)
        aim_light(sp_rp, (0.0, -16.8, -0.8))


def add_station_interior_lights(col: bpy.types.Collection) -> None:
    """Moody, sculpted architectural Cycles lighting (NEVER flat evenly lit rooms!)."""
    warm = (1.00, 0.86, 0.66)
    cyan = (0.14, 0.86, 1.00)
    amber = (1.00, 0.54, 0.12)

    # --- ROOM A: MOODY PANORAMIC OBSERVATION CONCOURSE (X in [-10, +2], Y in [-10, -2], Z in [0..7.2]) ---
    # Subtle warm architectural cove ceiling wash (deliberately moody so planetshine, holo-table & UI screens pop!)
    for ix, cx in enumerate((-8.0, -4.0, 0.0)):
        add_light(col, f"ConcCoveN_{ix}", "AREA", (cx, -3.8, 6.72), energy=145.0, color=warm, size=1.8)
        add_light(col, f"ConcCoveS_{ix}", "AREA", (cx, -8.2, 6.72), energy=75.0, color=warm, size=1.6)
    # Hero 3D Holographic Star-Chart Table focused cyan glow carving shadows across deck & lounge!
    add_light(col, "HoloStarCoreGlow", "POINT", (-2.6, -6.4, 1.54), energy=420.0, color=cyan, size=0.32)
    add_light(col, "HoloStarBaseGlow", "POINT", (-2.6, -6.4, 0.28), energy=120.0, color=cyan, size=0.35)
    # Cool sapphire planetshine raking across the brushed deck & matte-fabric seating from the space viewports!
    p_win = add_light(col, "ViewportPlanetRake", "AREA", (-4.0, -9.4, 3.6), energy=920.0, color=(0.24, 0.62, 1.0), size=8.5)
    aim_light(p_win, (-3.2, -3.5, 0.8))
    # Focused warm architectural pool over Flight-Ops console & intimate lounge side lamps!
    sp_ops = add_light(col, "FlightOpsPool", "SPOT", (-2.8, -3.9, 3.6), energy=520.0, color=warm, size=0.25, spot_deg=68.0, spot_blend=0.50)
    aim_light(sp_ops, (-2.6, -3.25, 0.95))
    add_light(col, "LoungeWarmW", "POINT", (-6.2, -7.6, 1.25), energy=140.0, color=warm, size=0.28)
    add_light(col, "LoungeWarmE", "POINT", (+0.3, -7.8, 1.25), energy=140.0, color=warm, size=0.28)

    # --- ROOM B: DOCKING AIRLOCK CORRIDOR (X in [+2, +6], Y in [-6, -2], Z in [0..3.6]) ---
    add_light(col, "CorridorWarmGlow", "AREA", (4.0, -4.0, 3.18), energy=360.0, color=amber, size=1.2)

    # --- ROOM C: MOODY TWO-DECK ENGINEERING & FUSION REACTOR HALL (X in [+6, +18], Y in [-10, -2], Z in [0..7.2]) ---
    # HERO ELECTRIC-CYAN PLASMA CORE RADIANCE (deep sculpted teal-cyan illumination!)
    add_light(col, "ReactorPlasmaLo", "POINT", (13.6, -5.8, 1.85), energy=1950.0, color=cyan, size=0.58)
    add_light(col, "ReactorPlasmaMid", "POINT", (13.6, -5.8, 3.65), energy=2250.0, color=cyan, size=0.65)
    add_light(col, "ReactorPlasmaHi", "POINT", (13.6, -5.8, 5.45), energy=1800.0, color=cyan, size=0.58)
    # Focused Warm-Amber Industrial Contrast Spotlights on EVA Suit Locker, Catwalk Stairs & Manifolds!
    sp_eva = add_light(col, "EVASuitSpot", "SPOT", (10.2, -4.8, 3.25), energy=1750.0, color=warm, size=0.28, spot_deg=78.0, spot_blend=0.45)
    aim_light(sp_eva, (10.2, -2.55, 1.32))
    sp_stair = add_light(col, "CatwalkStairAmber", "SPOT", (10.4, -7.5, 5.10), energy=1750.0, color=amber, size=0.35, spot_deg=82.0, spot_blend=0.48)
    aim_light(sp_stair, (12.0, -8.85, 1.80))
    add_light(col, "EngUpperAmberN", "AREA", (12.0, -3.5, 6.65), energy=420.0, color=amber, size=2.0)
    add_light(col, "EngUpperAmberE", "AREA", (16.0, -6.0, 6.65), energy=520.0, color=amber, size=2.0)
    add_light(col, "ManifoldAccent", "POINT", (16.6, -6.0, 2.00), energy=480.0, color=amber, size=0.38)


# ---------------------------------------------------------------------------
# Render 1: 1600x900 Labeled 6x5 Studio Component Catalogue (All 30 Parts!)
# ---------------------------------------------------------------------------
def render_component_catalogue(
    cache: comp.OrbitalComponentCache,
    out_path: str,
    samples: int = 24,
) -> None:
    print("[preview_orbital_v2] Rendering Render 1: 30-part High-Poly Component Catalogue...", flush=True)
    t0 = time.time()
    cols, rows = 6, 5
    sheet_w, sheet_h = 1600, 900
    header_h = 54
    pad = 6
    cell_w = (sheet_w - pad * (cols + 1)) // cols
    cell_h = (sheet_h - header_h - pad * (rows + 1)) // rows
    label_h = 26
    thumb_w = cell_w
    thumb_h = cell_h - label_h

    canvas = np.full((sheet_h, sheet_w, 3), (14, 17, 22), dtype=np.uint8)
    canvas[:header_h, :] = (10, 13, 19)
    canvas[header_h - 2:header_h, :] = (62, 188, 242)
    total_tris = sum(cache.tris.values())
    draw_text(canvas, "ORBITAL_V2 KIT - 30 HIGH-POLY NANITE TIER-1 COMPONENTS (4.0M X 3.6M GRID)", 16, 12, scale=2, color=(242, 246, 252))
    draw_text(canvas, f"TOTAL: {total_tris:,} TRIS  |  HAB RING + DRYDOCK + ZERO-H PAD + EPIC-GUIDE INTERIORS + FUSION CORE", 16, 36, scale=1, color=(166, 194, 218))

    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    configure_render(sc, width=thumb_w, height=thumb_h, samples=samples, exposure=0.16)
    set_studio_world(sc)

    lcol = bpy.data.collections.new("StudioLights")
    sc.collection.children.link(lcol)
    k1 = add_light(lcol, "Key", "AREA", (12, -14, 14), energy=3800.0, color=(1.0, 0.96, 0.90), size=6.0)
    k2 = add_light(lcol, "Fill", "AREA", (-14, -8, 9), energy=1700.0, color=(0.72, 0.88, 1.0), size=7.0)
    k3 = add_light(lcol, "Rim", "AREA", (0, 14, 11), energy=2200.0, color=(1.0, 0.82, 0.56), size=5.0)

    part_names = list(oc.ORB_COMPONENTS.keys())
    with tempfile.TemporaryDirectory() as tmpdir:
        for idx, pname in enumerate(part_names):
            r = idx // cols
            c = idx % cols
            obj_col = bpy.data.collections.new(f"Cat_{pname}")
            sc.collection.children.link(obj_col)
            obj = cache.place(obj_col, pname, (0.0, 0.0, 0.0), archetype="concord")

            meta = cache.meta[pname]
            bmin = Vector(meta["bounds_min"])
            bmax = Vector(meta["bounds_max"])
            center = (bmin + bmax) * 0.5
            extent = bmax - bmin
            radius = max(0.65, extent.length * 0.54)

            if pname == "orb_docking_pad_12m":
                cam_dir = Vector((0.55, -0.92, 1.18)).normalized()
            elif pname == "orb_int_cove_ceiling_4m":
                cam_dir = Vector((0.76, -1.05, -0.48)).normalized()
            elif pname in ("orb_int_deck_grate_4m", "orb_int_holo_starchart_table", "orb_radiator_wing_12m"):
                cam_dir = Vector((0.72, -1.02, 0.86)).normalized()
            elif pname in ("orb_int_corridor_wall_4m", "orb_int_viewport_wall_4m"):
                # Interior side faces +Y -> view from (+0.78, +1.18, +0.42) so recessed detail faces camera!
                cam_dir = Vector((0.78, +1.18, 0.42)).normalized()
            elif pname == "orb_int_lounge_seating_4m":
                cam_dir = Vector((0.68, -1.18, 0.55)).normalized()
            else:
                cam_dir = Vector((0.82, -1.18, 0.52)).normalized()

            dist = radius * (2.25 if pname in ("orb_comms_sensor_spire", "orb_int_fusion_reactor_core", "orb_radiator_wing_12m") else 2.02)
            eye = center + cam_dir * dist
            cam_obj = set_camera(sc, eye, center, lens=36.0)

            # Orient studio key light from camera hemisphere so front face is always crisply lit!
            key_side = Vector((1.6, 2.0 if cam_dir.y > 0 else -2.0, 2.1)).normalized()
            fill_side = Vector((-2.0, 1.2 if cam_dir.y > 0 else -1.2, 1.2)).normalized()
            rim_side = Vector((0.0, -2.0 if cam_dir.y > 0 else 2.0, 1.8)).normalized()
            k1.location = center + key_side * (radius * 2.6)
            aim_light(k1, center)
            k1.data.energy = 115.0 * (radius ** 2)
            k2.location = center + fill_side * (radius * 2.6)
            aim_light(k2, center)
            k2.data.energy = 58.0 * (radius ** 2)
            k3.location = center + rim_side * (radius * 2.6)
            aim_light(k3, center)
            k3.data.energy = 74.0 * (radius ** 2)

            tmp_png = os.path.join(tmpdir, f"thumb_{idx:02d}.png")
            sc.render.image_settings.file_format = "PNG"
            sc.render.filepath = tmp_png
            bpy.ops.render.render(write_still=True)
            thumb = read_image_u8(tmp_png)

            x0 = pad + c * (cell_w + pad)
            y0 = header_h + pad + r * (cell_h + pad)
            canvas[y0:y0 + thumb_h, x0:x0 + thumb_w] = thumb
            canvas[y0 + thumb_h:y0 + cell_h, x0:x0 + cell_w] = (20, 24, 31)
            cat_col = CAT_COLORS.get(meta["category"], (62, 188, 242))
            canvas[y0 + thumb_h:y0 + thumb_h + 3, x0:x0 + cell_w] = cat_col

            short_name = pname.replace("orb_", "")
            tris_k = f"{meta['tris'] / 1000.0:.1f}K" if meta["tris"] >= 1000 else str(meta["tris"])
            draw_text(canvas, short_name[:22], x0 + 5, y0 + thumb_h + 6, scale=1, color=(236, 242, 250))
            draw_text(canvas, f"{tris_k} TRIS", x0 + cell_w - 64, y0 + thumb_h + 15, scale=1, color=cat_col)

            bpy.data.objects.remove(obj)
            bpy.data.collections.remove(obj_col)
            bpy.data.objects.remove(cam_obj)

    save_rgb_jpeg(out_path, canvas)
    print(f"[preview_orbital_v2] Saved {out_path} in {time.time() - t0:.1f}s", flush=True)


# ---------------------------------------------------------------------------
# Renders 2, 3, 4, 5: Highport Concord Exterior, Drydock Close-Up & Interiors
# ---------------------------------------------------------------------------
def render_highport_concord_suite(
    cache: comp.OrbitalComponentCache,
    out_dir: str,
    samples: int = 64,
    shots: set[int] | None = None,
) -> dict[str, Any]:
    """Builds Highport Concord ONCE and renders selected shots from {2, 3, 4, 5}!"""
    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    _, stats = comp.compose_orbital_station(sc, cache, "highport_concord", include_planet=True)
    if shots is not None and not ({2, 3, 4, 5} & shots):
        return stats

    ext_lights = bpy.data.collections.new("ExtLights_Concord")
    sc.collection.children.link(ext_lights)
    setup_space_lighting(sc, ext_lights, "concord")

    int_lights = bpy.data.collections.new("IntLights_Concord")
    sc.collection.children.link(int_lights)
    add_station_interior_lights(int_lights)

    # --- RENDER 2: Monumental Deep-Space Hero Vista of Highport Concord Above Sunlit Curved Planet Limb! ---
    if shots is None or 2 in shots:
        print("[preview_orbital_v2] Rendering Render 2: Highport Concord Deep-Space Hero Vista...", flush=True)
        t0 = time.time()
        configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.18)
        cam2 = set_camera(sc, eye=(-62.0, +60.0, +28.0), target=(+12.0, -1.0, +14.2), lens=24.0)
        sc.render.filepath = os.path.join(out_dir, "orb_2_highport_concord_hero.jpg")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam2)
        print(f"[preview_orbital_v2] Saved orb_2_highport_concord_hero.jpg in {time.time() - t0:.1f}s", flush=True)

    # --- RENDER 3: Close-Up Hero Shot of Orbital Drydock Gantry & Vacuum Landing Pad (PAD 01, ZERO 'H'!) ---
    if shots is None or 3 in shots:
        print("[preview_orbital_v2] Rendering Render 3: Orbital Drydock Gantry & Vacuum Landing Pad Close-Up...", flush=True)
        t0 = time.time()
        configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.04)
        # Positioned cleanly west of ServicePad approach hoop so zero foreground beam blocks the lens!
        cam3 = set_camera(sc, eye=(+17.2, -24.8, +6.8), target=(+33.0, -5.8, +1.8), lens=23.5)
        sc.render.filepath = os.path.join(out_dir, "orb_3_drydock_and_pad_closeup.jpg")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam3)
        print(f"[preview_orbital_v2] Saved orb_3_drydock_and_pad_closeup.jpg in {time.time() - t0:.1f}s", flush=True)

    # --- RENDER 4: Moody Eye-Level Inside Navigable Panoramic Observation Concourse Overlooking Planet! ---
    if shots is None or 4 in shots:
        print("[preview_orbital_v2] Rendering Render 4: Panoramic Observation Concourse Interior...", flush=True)
        t0 = time.time()
        configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.22)
        cam4 = set_camera(sc, eye=(-8.15, -4.30, 1.82), target=(-0.95, -9.15, 1.72), lens=19.2)
        sc.render.filepath = os.path.join(out_dir, "orb_4_panoramic_concourse_interior.jpg")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam4)
        print(f"[preview_orbital_v2] Saved orb_4_panoramic_concourse_interior.jpg in {time.time() - t0:.1f}s", flush=True)

    # --- RENDER 5: Moody Inside Navigable Two-Deck Engineering & Fusion Reactor Core Hall! ---
    if shots is None or 5 in shots:
        print("[preview_orbital_v2] Rendering Render 5: Two-Deck Engineering & Fusion Reactor Hall...", flush=True)
        t0 = time.time()
        configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.08)
        cam5 = set_camera(sc, eye=(+6.55, -6.55, 1.88), target=(+13.65, -5.55, 2.68), lens=18.5)
        sc.render.filepath = os.path.join(out_dir, "orb_5_engineering_reactor_interior.jpg")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam5)
        print(f"[preview_orbital_v2] Saved orb_5_engineering_reactor_interior.jpg in {time.time() - t0:.1f}s", flush=True)

    return stats


# ---------------------------------------------------------------------------
# Render 6: 1600x900 Side-by-Side Comparison (Frontier Refinery vs Research Relay)
# ---------------------------------------------------------------------------
def render_archetype_variants_compare(
    cache: comp.OrbitalComponentCache,
    out_dir: str,
    samples: int = 64,
) -> tuple[dict[str, Any], dict[str, Any]]:
    print("[preview_orbital_v2] Rendering Render 6: Frontier Refinery vs Research Relay Comparison...", flush=True)
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmpdir:
        # Left Panel: Frontier Scrap & Refinery Orbital Depot (Wealth 0.25, Rusted Ochre Industrial)
        sc = bpy.context.scene
        clear_scene_keep_cache(sc)
        _, stats_fr = comp.compose_orbital_station(sc, cache, "frontier_refinery", include_planet=True)
        lcol_fr = bpy.data.collections.new("Lights_Frontier")
        sc.collection.children.link(lcol_fr)
        setup_space_lighting(sc, lcol_fr, "frontier")
        configure_render(sc, width=800, height=900, samples=samples, exposure=-0.12)
        sc.render.image_settings.file_format = "PNG"
        set_camera(sc, eye=(-44.0, -54.0, +23.0), target=(+4.0, -1.0, +4.0), lens=22.0)
        p_fr = os.path.join(tmpdir, "frontier.png")
        sc.render.filepath = p_fr
        bpy.ops.render.render(write_still=True)
        img_fr = read_image_u8(p_fr)

        # Right Panel: Deep-Space Research & Relay Outpost (Wealth 0.70, Sleek Scientific Spire)
        sc = bpy.context.scene
        clear_scene_keep_cache(sc)
        _, stats_re = comp.compose_orbital_station(sc, cache, "research_relay", include_planet=True)
        lcol_re = bpy.data.collections.new("Lights_Research")
        sc.collection.children.link(lcol_re)
        setup_space_lighting(sc, lcol_re, "research")
        configure_render(sc, width=800, height=900, samples=samples, exposure=-0.12)
        sc.render.image_settings.file_format = "PNG"
        set_camera(sc, eye=(-36.0, -52.0, +14.5), target=(0.0, -4.0, +6.5), lens=22.0)
        p_re = os.path.join(tmpdir, "research.png")
        sc.render.filepath = p_re
        bpy.ops.render.render(write_still=True)
        img_re = read_image_u8(p_re)

    comp_img = np.zeros((900, 1600, 3), dtype=np.uint8)
    comp_img[:, :800] = img_fr
    comp_img[:, 800:] = img_re
    comp_img[:, 798:802] = (62, 188, 242)
    comp_img[:46, :798] = (24, 16, 12)
    comp_img[:46, 802:] = (12, 18, 26)
    comp_img[44:46, :798] = (238, 134, 42)
    comp_img[44:46, 802:] = (44, 218, 224)
    draw_text(comp_img, "FRONTIER SCRAP & REFINERY ORBITAL DEPOT", 14, 10, scale=2, color=(250, 236, 216))
    draw_text(comp_img, "WEALTH 0.25 | RUSTED OCHRE STEEL | EXACT SAME 30 MODULES | INDUSTRIAL AMBER", 14, 30, scale=1, color=(238, 168, 96))
    draw_text(comp_img, "DEEP-SPACE RESEARCH & RELAY OUTPOST", 816, 10, scale=2, color=(232, 246, 252))
    draw_text(comp_img, "WEALTH 0.70 | SLEEK SCIENTIFIC SPIRE | EXACT SAME 30 MODULES | TEAL & ORANGE", 816, 30, scale=1, color=(112, 224, 232))

    p6 = os.path.join(out_dir, "orb_6_archetype_variants_compare.jpg")
    save_rgb_jpeg(p6, comp_img)
    print(f"[preview_orbital_v2] Saved {p6} in {time.time() - t0:.1f}s", flush=True)
    return stats_fr, stats_re


# ---------------------------------------------------------------------------
# Main Pipeline Entrypoint
# ---------------------------------------------------------------------------
def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    argv = sys.argv
    extra = argv[argv.index("--") + 1:] if "--" in argv else []
    only_renders = "--only-renders" in extra
    only_exports = "--only-exports" in extra
    shots: set[int] | None = None
    if "--shots" in extra:
        s_idx = extra.index("--shots")
        if s_idx + 1 < len(extra):
            shots = {int(x) for x in extra[s_idx + 1].split(",") if x.strip().isdigit()}

    t_all = time.time()
    print("=" * 80, flush=True)
    print("SpaceGame — AAA High-Poly Orbital Station, Drydock & Spaceport Deck v2 (`orbital_v2`)", flush=True)
    print("=" * 80, flush=True)

    # 1. Export all 30 visual GLBs + 30 collision GLBs + orbital_v2_components.json
    if not only_renders:
        oc.export_all_components(out_dir=OUT_DIR, archetype="concord")
    if only_exports:
        return

    # 2. Build shared in-memory OrbitalComponentCache once for all 6 Cycles renders
    clear_scene()
    cache = comp.OrbitalComponentCache(base_archetype="concord")
    for pname in oc.ORB_COMPONENTS.keys():
        cache.get_mesh(pname)

    # 3. Render selected (or all 6) high-res 1600x900 Cycles showcases (samples=64 + OIDN!)
    if shots is None or 1 in shots:
        render_component_catalogue(cache, os.path.join(OUT_DIR, "orb_1_component_catalogue.jpg"), samples=24)
    stats_concord = render_highport_concord_suite(cache, OUT_DIR, samples=64, shots=shots)
    if shots is None or 6 in shots:
        stats_frontier, stats_research = render_archetype_variants_compare(cache, OUT_DIR, samples=64)
    else:
        sc = bpy.context.scene
        clear_scene_keep_cache(sc)
        _, stats_frontier = comp.compose_orbital_station(sc, cache, "frontier_refinery", include_planet=False)
        clear_scene_keep_cache(sc)
        _, stats_research = comp.compose_orbital_station(sc, cache, "research_relay", include_planet=False)

    # 4. Write orbital_v2_stations_manifest.json summarizing all 3 composed orbital archetypes
    manifest = {
        "kit": "orbital_v2",
        "elapsed_s": round(time.time() - t_all, 2),
        "stations": {
            "highport_concord": stats_concord,
            "frontier_refinery": stats_frontier,
            "research_relay": stats_research,
        },
        "renders": [
            "orb_1_component_catalogue.jpg",
            "orb_2_highport_concord_hero.jpg",
            "orb_3_drydock_and_pad_closeup.jpg",
            "orb_4_panoramic_concourse_interior.jpg",
            "orb_5_engineering_reactor_interior.jpg",
            "orb_6_archetype_variants_compare.jpg",
        ],
    }
    mpath = os.path.join(OUT_DIR, "orbital_v2_stations_manifest.json")
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[preview_orbital_v2] ALL DONE in {manifest['elapsed_s']:.1f}s -> {OUT_DIR}", flush=True)


if __name__ == "__main__":
    main()

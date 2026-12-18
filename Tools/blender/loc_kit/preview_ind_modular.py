"""Builds, exports, and renders the Industrial Modular Component System & Multi-Biome Outposts.

Usage (ALWAYS run on AWS Cloud Blender worker — NEVER local Mac Blender!):
    python3 Tools/cloud_blender.py blender Tools/blender/loc_kit/preview_ind_modular.py \
      --sync-in SourceAssets/generated/location_textures \
      --sync-out SourceAssets/generated/loc_kit/ind_modular

Outputs into SourceAssets/generated/loc_kit/ind_modular/:
  - 27 visual GLBs (<name>.glb) + 27 collision GLBs (<name>_c.glb)
  - ind_components.json (sockets, bounds, tri counts, materials)
  - outposts_manifest.json (instance counts & tri counts for all 3 planetary locations)
  - 5 crisp 1280x720 Cycles beauty JPEGs:
      1. indmod_1_component_catalogue.jpg
      2. indmod_2_cinder_kiln_refinery.jpg
      3. indmod_3_hale_frosthold_base.jpg
      4. indmod_4_arden_fallow_depot.jpg
      5. indmod_5_detail_closeup.jpg
"""

from __future__ import annotations

import json
import math
import os
import random
import sys
import time
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

from loc_kit import ind_components as ic  # noqa: E402
from loc_kit import ind_composer as comp_mod  # noqa: E402
from loc_kit.geom import clear_scene  # noqa: E402

OUT_DIR = ic.IND_MOD_OUT_DIR

# Crisp 5x7 bitmap font (zero external font dependencies)
FONT_5X7 = {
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
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    "|": ["00100", "00100", "00100", "00100", "00100", "00100", "00100"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "=": ["00000", "00000", "11111", "00000", "11111", "00000", "00000"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
}


def draw_text(img_u8: np.ndarray, text: str, x0: int, y0: int, scale: int = 1, color=(238, 242, 248)):
    h, w, _ = img_u8.shape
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
                        img_u8[max(0, py0):min(h, py1), max(0, px0):min(w, px1)] = col
        cx += 6 * scale


def save_rgb_u8_as_jpeg(path_jpg: str, rgb_u8: np.ndarray, quality: int = 92) -> None:
    """Cross-platform JPEG writer (uses PIL if available, else Blender bpy.data.images w/ exact sRGB)."""
    os.makedirs(os.path.dirname(path_jpg), exist_ok=True)
    try:
        from PIL import Image
        Image.fromarray(rgb_u8, mode="RGB").save(path_jpg, format="JPEG", quality=quality, subsampling=0)
        return
    except Exception:
        pass

    h, w, _ = rgb_u8.shape
    # Blender stores image pixels bottom-up as float RGBA; save via Standard view transform
    srgb = rgb_u8[::-1, :, :].astype(np.float32) / 255.0
    lin = np.where(srgb <= 0.04045, srgb / 12.92, np.power((srgb + 0.055) / 1.055, 2.4))
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = lin

    img = bpy.data.images.new("_tmp_sheet_save", width=w, height=h, alpha=False)
    img.pixels.foreach_set(rgba.reshape(-1))
    sc = bpy.context.scene
    old_vt = sc.view_settings.view_transform
    old_look = sc.view_settings.look
    old_exp = sc.view_settings.exposure
    old_fmt = sc.render.image_settings.file_format
    old_q = sc.render.image_settings.quality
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
        try:
            sc.view_settings.look = old_look
        except Exception:
            pass
        sc.view_settings.exposure = old_exp
        sc.render.image_settings.file_format = old_fmt
        sc.render.image_settings.quality = old_q
        bpy.data.images.remove(img)


def read_png_as_u8(filepath: str) -> np.ndarray:
    img = bpy.data.images.load(filepath, check_existing=False)
    w, h = img.size[0], img.size[1]
    pix = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(pix)
    bpy.data.images.remove(img)
    arr = pix.reshape(h, w, 4)[::-1, :, :3]
    return np.clip(np.round(arr * 255.0), 0, 255).astype(np.uint8)


# ---------------------------------------------------------------------------
# Cycles Configuration & Camera / Lighting Helpers
# ---------------------------------------------------------------------------
def configure_cycles(scene: bpy.types.Scene, width: int = 1280, height: int = 720, samples: int = 40) -> None:
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 6
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = 0.0


def clear_scene_objects(scene: bpy.types.Scene) -> None:
    for obj in list(scene.collection.objects):
        scene.collection.objects.unlink(obj)
        if obj.users == 0:
            bpy.data.objects.remove(obj)


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 32.0) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.08
    cam_data.clip_end = 3000.0
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    cam_obj.location = Vector(eye)
    cam_obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


def add_point_light(scene: bpy.types.Scene, name: str, pos, rgb, energy: float, radius: float = 1.2):
    ldata = bpy.data.lights.new(name, "POINT")
    ldata.color = rgb
    ldata.energy = energy
    ldata.shadow_soft_size = radius
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = Vector(pos)
    scene.collection.objects.link(lobj)
    return lobj


def add_area_light(scene: bpy.types.Scene, name: str, loc, target, energy: float, color, size: float):
    ldata = bpy.data.lights.new(name, "AREA")
    ldata.energy = energy
    ldata.color = color
    ldata.size = size
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = Vector(loc)
    lobj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(lobj)
    return lobj


def setup_planet_sky(
    scene: bpy.types.Scene,
    biome: str,
) -> None:
    """Sets up distinct planetary atmosphere, Nishita/gradient sky dome & directional sun."""
    world = bpy.data.worlds.new(f"World_{biome}")
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")

    if biome == "cinder_kiln":
        # Smoky volcanic dusk amber-red atmosphere + low harsh volcanic sun!
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.42, 0.14, 0.05, 1.0)
        e1 = ramp.color_ramp.elements.new(0.16)
        e1.color = (0.22, 0.11, 0.08, 1.0)
        ramp.color_ramp.elements[2].position = 0.55
        ramp.color_ramp.elements[2].color = (0.045, 0.048, 0.062, 1.0)
        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.85
        sun_elev, sun_azim, sun_energy, sun_col = 18.0, -42.0, 4.6, (1.0, 0.68, 0.42)
        scene.view_settings.exposure = 0.10
    elif biome == "hale_frosthold":
        # Crisp polar glacier daylight Nishita sky + high-contrast cold Arctic sun!
        try:
            sky = nt.nodes.new("ShaderNodeTexSky")
            sky.sky_type = "NISHITA"
            sky.sun_disc = False
            sky.sun_elevation = math.radians(24.0)
            sky.sun_rotation = math.radians(145.0)
            sky.air_density = 0.75
            sky.dust_density = 0.20
            sky.ozone_density = 2.60
            nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
            bg.inputs["Strength"].default_value = 0.55
        except Exception:
            bg.inputs["Color"].default_value = (0.35, 0.54, 0.82, 1.0)
            bg.inputs["Strength"].default_value = 1.0
        sun_elev, sun_azim, sun_energy, sun_col = 25.0, -32.0, 5.2, (0.94, 0.97, 1.0)
        scene.view_settings.exposure = -0.15
    else:
        # Temperate Arden golden late-afternoon Nishita sunlight!
        try:
            sky = nt.nodes.new("ShaderNodeTexSky")
            sky.sky_type = "NISHITA"
            sky.sun_disc = False
            sky.sun_elevation = math.radians(22.0)
            sky.sun_rotation = math.radians(142.0)
            sky.air_density = 1.25
            sky.dust_density = 1.40
            sky.ozone_density = 1.30
            nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
            bg.inputs["Strength"].default_value = 0.50
        except Exception:
            bg.inputs["Color"].default_value = (0.42, 0.55, 0.72, 1.0)
            bg.inputs["Strength"].default_value = 1.0
        sun_elev, sun_azim, sun_energy, sun_col = 22.0, -38.0, 5.6, (1.0, 0.91, 0.78)
        scene.view_settings.exposure = 0.0

    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    scene.world = world

    sun_data = bpy.data.lights.new(f"Sun_{biome}", "SUN")
    sun_data.energy = sun_energy
    sun_data.angle = math.radians(1.2)
    sun_data.color = sun_col
    sun_obj = bpy.data.objects.new(f"Sun_{biome}", sun_data)
    sun_obj.rotation_euler = (math.radians(90.0 - sun_elev), math.radians(6.0), math.radians(sun_azim))
    scene.collection.objects.link(sun_obj)


# ---------------------------------------------------------------------------
# Planetary Biome Terrain + Sculpted Outcrops / Lava Fissures / Snowdrifts
# ---------------------------------------------------------------------------
def _make_planet_terrain_material(biome: str) -> bpy.types.Material:
    mat = bpy.data.materials.new(f"TerrainMat_{biome}")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Specular IOR Level"].default_value = 0.26

    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.042
    n_macro.inputs["Detail"].default_value = 12.0
    n_macro.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 0.22 if biome != "cinder_kiln" else 0.16
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 1.40
    n_micro.inputs["Detail"].default_value = 12.0
    n_micro.inputs["Roughness"].default_value = 0.76
    nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    if biome == "cinder_kiln":
        # Dark volcanic basalt, ash scree, scorched iron slag
        ramp.color_ramp.elements[0].position = 0.20
        ramp.color_ramp.elements[0].color = (0.022, 0.021, 0.023, 1.0)
        e1 = ramp.color_ramp.elements.new(0.55)
        e1.color = (0.048, 0.042, 0.040, 1.0)
        ramp.color_ramp.elements[2].position = 0.85
        ramp.color_ramp.elements[2].color = (0.075, 0.052, 0.040, 1.0)
        slope_col = (0.032, 0.030, 0.034, 1.0)
        rough_range = (0.82, 0.97)
        # Organic noise-distorted volcanic magma rifts (masked into narrow natural fissures, NOT a geometric grid!)
        sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

        n_warp = nt.nodes.new("ShaderNodeTexNoise")
        n_warp.inputs["Scale"].default_value = 0.085
        n_warp.inputs["Detail"].default_value = 8.0
        n_warp.inputs["Roughness"].default_value = 0.72
        nt.links.new(tc.outputs["Object"], n_warp.inputs["Vector"])

        mix_warp = nt.nodes.new("ShaderNodeMix")
        mix_warp.data_type = "VECTOR"
        mix_warp.inputs["Factor"].default_value = 0.35
        nt.links.new(tc.outputs["Object"], mix_warp.inputs[4])
        nt.links.new(n_warp.outputs["Color"], mix_warp.inputs[5])

        vor_lava = nt.nodes.new("ShaderNodeTexVoronoi")
        vor_lava.feature = "DISTANCE_TO_EDGE"
        vor_lava.inputs["Scale"].default_value = 0.065
        nt.links.new(mix_warp.outputs[1], vor_lava.inputs["Vector"])

        lava_crack = nt.nodes.new("ShaderNodeMapRange")
        lava_crack.clamp = True
        lava_crack.inputs["From Min"].default_value = 0.0
        lava_crack.inputs["From Max"].default_value = 0.016
        lava_crack.inputs["To Min"].default_value = 1.0
        lava_crack.inputs["To Max"].default_value = 0.0
        nt.links.new(vor_lava.outputs["Distance"], lava_crack.inputs["Value"])

        # Macro patch mask so magma fissures appear organically in pockets, not everywhere
        n_patch = nt.nodes.new("ShaderNodeTexNoise")
        n_patch.inputs["Scale"].default_value = 0.028
        n_patch.inputs["Detail"].default_value = 5.0
        nt.links.new(tc.outputs["Object"], n_patch.inputs["Vector"])
        patch_mask = nt.nodes.new("ShaderNodeMapRange")
        patch_mask.clamp = True
        patch_mask.inputs["From Min"].default_value = 0.46
        patch_mask.inputs["From Max"].default_value = 0.64
        patch_mask.inputs["To Min"].default_value = 0.0
        patch_mask.inputs["To Max"].default_value = 1.0
        nt.links.new(n_patch.outputs["Fac"], patch_mask.inputs["Value"])

        z_low = nt.nodes.new("ShaderNodeMapRange")
        z_low.clamp = True
        z_low.inputs["From Min"].default_value = -2.8
        z_low.inputs["From Max"].default_value = -0.9
        z_low.inputs["To Min"].default_value = 1.0
        z_low.inputs["To Max"].default_value = 0.0
        nt.links.new(sep_p.outputs["Z"], z_low.inputs["Value"])

        l_mul0 = nt.nodes.new("ShaderNodeMath")
        l_mul0.operation = "MULTIPLY"
        nt.links.new(lava_crack.outputs["Result"], l_mul0.inputs[0])
        nt.links.new(patch_mask.outputs["Result"], l_mul0.inputs[1])

        l_mul = nt.nodes.new("ShaderNodeMath")
        l_mul.operation = "MULTIPLY"
        nt.links.new(l_mul0.outputs["Value"], l_mul.inputs[0])
        nt.links.new(z_low.outputs["Result"], l_mul.inputs[1])

        l_str = nt.nodes.new("ShaderNodeMath")
        l_str.operation = "MULTIPLY"
        l_str.inputs[1].default_value = 16.0
        nt.links.new(l_mul.outputs["Value"], l_str.inputs[0])
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.18, 0.012, 1.0)
        nt.links.new(l_str.outputs["Value"], bsdf.inputs["Emission Strength"])
    elif biome == "hale_frosthold":
        # Crisp bright snowpack + pale glacier-blue ice on wind-scoured ridges!
        ramp.color_ramp.elements[0].position = 0.25
        ramp.color_ramp.elements[0].color = (0.76, 0.85, 0.94, 1.0)
        e1 = ramp.color_ramp.elements.new(0.55)
        e1.color = (0.88, 0.93, 0.98, 1.0)
        ramp.color_ramp.elements[2].position = 0.85
        ramp.color_ramp.elements[2].color = (0.95, 0.98, 1.00, 1.0)
        slope_col = (0.38, 0.56, 0.74, 1.0)  # exposed blue glacial ice on steep slopes!
        rough_range = (0.58, 0.86)
    else:
        # Lush temperate Arden highland moss-green grass, heather & weathered gravel!
        ramp.color_ramp.elements[0].position = 0.20
        ramp.color_ramp.elements[0].color = (0.055, 0.095, 0.038, 1.0)
        e1 = ramp.color_ramp.elements.new(0.48)
        e1.color = (0.092, 0.135, 0.056, 1.0)
        e2 = ramp.color_ramp.elements.new(0.74)
        e2.color = (0.145, 0.135, 0.088, 1.0)
        ramp.color_ramp.elements[3].position = 0.90
        ramp.color_ramp.elements[3].color = (0.110, 0.115, 0.098, 1.0)
        slope_col = (0.12, 0.125, 0.122, 1.0)
        rough_range = (0.78, 0.96)

    nt.links.new(n_macro.outputs["Fac"], ramp.inputs["Fac"])

    slope_ramp = nt.nodes.new("ShaderNodeValToRGB")
    slope_ramp.color_ramp.elements[0].position = 0.78
    slope_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    slope_ramp.color_ramp.elements[1].position = 0.94
    slope_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(sep_n.outputs["Z"], slope_ramp.inputs["Fac"])

    mix_s = nt.nodes.new("ShaderNodeMix")
    mix_s.data_type = "RGBA"
    mix_s.inputs[7].default_value = slope_col
    nt.links.new(slope_ramp.outputs["Color"], mix_s.inputs["Factor"])
    nt.links.new(ramp.outputs["Color"], mix_s.inputs[6])

    mix_g = nt.nodes.new("ShaderNodeMix")
    mix_g.data_type = "RGBA"
    mix_g.blend_type = "MULTIPLY"
    mix_g.inputs["Factor"].default_value = 0.28 if biome == "hale_frosthold" else 0.42
    nt.links.new(mix_s.outputs[2], mix_g.inputs[6])
    nt.links.new(n_micro.outputs["Color"], mix_g.inputs[7])
    nt.links.new(mix_g.outputs[2], bsdf.inputs["Base Color"])

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = rough_range[0]
    rmap.inputs["To Max"].default_value = rough_range[1]
    nt.links.new(n_micro.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

    bump0 = nt.nodes.new("ShaderNodeBump")
    bump0.inputs["Strength"].default_value = 0.50 if biome != "hale_frosthold" else 0.34
    bump0.inputs["Distance"].default_value = 0.45
    nt.links.new(vor.outputs["Distance"], bump0.inputs["Height"])

    bump1 = nt.nodes.new("ShaderNodeBump")
    bump1.inputs["Strength"].default_value = 0.48
    bump1.inputs["Distance"].default_value = 0.14
    nt.links.new(n_micro.outputs["Fac"], bump1.inputs["Height"])
    nt.links.new(bump0.outputs["Normal"], bump1.inputs["Normal"])
    nt.links.new(bump1.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_outcrop_material(biome: str) -> bpy.types.Material:
    mat = bpy.data.materials.new(f"OutcropMat_{biome}")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 1.6
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    if biome == "cinder_kiln":
        bsdf.inputs["Base Color"].default_value = (0.042, 0.040, 0.044, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.88
    elif biome == "hale_frosthold":
        # Translucent-feeling faceted glacial blue-white ice ridge!
        bsdf.inputs["Base Color"].default_value = (0.56, 0.76, 0.92, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.28
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.45
    else:
        bsdf.inputs["Base Color"].default_value = (0.14, 0.145, 0.132, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.86

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.52
    bump.inputs["Distance"].default_value = 0.14
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_planet_terrain(scene: bpy.types.Scene, biome: str) -> None:
    """Generates sculpted planetary terrain, craggy outcrops/ice ridges & snowdrifts per biome."""
    bm = bmesh.new()
    size = 540.0
    segs = 148
    bmesh.ops.create_grid(bm, x_segments=segs, y_segments=segs, size=size * 0.5)

    # Custom carved flat compound pad bounds per location so retaining skirts seat cleanly!
    pad_bounds = {
        "cinder_kiln":    (-50.0, 34.0, -26.0, 22.0),
        "hale_frosthold": (-26.0, 28.0, -34.0, 22.0),
        "arden_fallow":   (-34.0, 34.0, -34.0, 32.0),
    }
    x0, x1, y0, y1 = pad_bounds[biome]

    def terrain_z(x: float, y: float) -> float:
        dx = max(0.0, max(x0 - x, x - x1))
        dy = max(0.0, max(y0 - y, y - y1))
        dist = math.hypot(dx, dy)
        blend = min(1.0, max(0.0, (dist - 2.0) / 34.0))
        blend = blend * blend * (3.0 - 2.0 * blend)

        if biome == "cinder_kiln":
            # Dramatic dark volcanic ridges rising cleanly in distance while revealing smoky sky horizon!
            h = (
                7.5 * math.sin(x * 0.018 + 0.4) * math.cos(y * 0.016 - 0.3)
                + 4.5 * (1.0 - abs(math.sin(x * 0.042 - y * 0.036)))
                + min(26.0, max(0.0, (y - 38.0) * 0.22))
                + min(18.0, max(0.0, (x - 48.0) * 0.16))
                - min(5.0, max(0.0, (-30.0 - y) * 0.09))
                - 1.9
            )
            under = -1.45 + 0.22 * math.sin(x * 0.06)
        elif biome == "hale_frosthold":
            # Sweeping glacier basin with scenic alpine snow ridge leaving deep arctic sky visible!
            h = (
                6.5 * math.cos(x * 0.015) * math.sin(y * 0.014 + 0.5)
                + 3.6 * (1.0 - abs(math.cos(x * 0.032 + y * 0.028)))
                + min(22.0, max(0.0, (y - 34.0) * 0.18))
                + min(14.0, max(0.0, (abs(x) - 44.0) * 0.12))
                - 1.1
            )
            under = -0.95 + 0.22 * math.cos(x * 0.08 + y * 0.06)
        else:
            # Rolling lush temperate Arden highlands with scenic valley horizon & golden sky!
            h = (
                5.8 * math.sin(x * 0.014 + 0.8) * math.cos(y * 0.013 + 0.2)
                + 2.4 * math.cos(x * 0.034 - y * 0.026)
                + min(18.0, max(0.0, (y - 46.0) * 0.14))
                - 1.2
            )
            under = -1.10 + 0.20 * math.sin(x * 0.05)

        return under * (1.0 - blend) + h * blend

    for v in bm.verts:
        v.co.z = terrain_z(v.co.x, v.co.y)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"Terrain_{biome}")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    mesh.materials.append(_make_planet_terrain_material(biome))
    scene.collection.objects.link(bpy.data.objects.new(f"Terrain_{biome}", mesh))

    # Sculpted stratified craggy geological outcrops / crystalline ice ridges deeply grounded into terrain!
    rng = random.Random({"cinder_kiln": 101, "hale_frosthold": 202, "arden_fallow": 303}[biome])
    rock_bm = bmesh.new()
    clusters = [
        (x1 + 11.0, -14.0, 5.2, 4), (x1 + 14.0, 12.0, 5.8, 4), (x0 - 13.0, 14.0, 5.4, 4),
        (x0 - 15.0, -10.0, 4.5, 3), (-16.0, y1 + 14.0, 6.2, 4), (18.0, y1 + 15.0, 6.4, 4),
        (0.0, y1 + 18.0, 5.8, 3),
    ]
    for cx, cy, base_r, count in clusters:
        for bi in range(count):
            rx = cx + (0.0 if bi == 0 else rng.uniform(-base_r * 1.2, base_r * 1.2))
            ry = cy + (0.0 if bi == 0 else rng.uniform(-base_r * 1.2, base_r * 1.2))
            rr = base_r * (1.0 if bi == 0 else rng.uniform(0.38, 0.72))
            rz = terrain_z(rx, ry) - rr * 0.56  # deeply seated so outcrops NEVER appear floating!
            sx = rng.uniform(1.25, 1.85)
            sy = rng.uniform(0.95, 1.45)
            sz = rng.uniform(0.75, 1.35) if biome == "hale_frosthold" else rng.uniform(0.45, 0.82)
            yaw = rng.uniform(0.0, math.tau)
            res = bmesh.ops.create_icosphere(rock_bm, subdivisions=2, radius=rr)
            phase = rng.uniform(0.0, 10.0)
            rot_m = Matrix.Rotation(yaw, 4, "Z")
            for v in res["verts"]:
                p = v.co
                # Sharp stratified angular geological facets
                disp = (
                    0.24 * math.sin(p.x * 1.1 + phase) * math.cos(p.y * 1.0 - phase)
                    + 0.14 * abs(math.cos(p.z * 2.2 + p.x * 0.8))
                    - 0.10 * abs(math.sin(p.y * 1.6))
                )
                v.co = p * (1.0 + disp)
                v.co.x *= sx
                v.co.y *= sy
                v.co.z *= sz
                v.co = (rot_m @ v.co) + Vector((rx, ry, rz))

    bmesh.ops.recalc_face_normals(rock_bm, faces=rock_bm.faces)
    rmesh = bpy.data.meshes.new(f"Outcrops_{biome}")
    rock_bm.to_mesh(rmesh)
    rock_bm.free()
    # Flat-faceted crystalline rock/ice crags read crisply and never look like smooth grey blobs!
    for p in rmesh.polygons:
        p.use_smooth = False
    rmesh.materials.append(_make_outcrop_material(biome))
    scene.collection.objects.link(bpy.data.objects.new(f"Outcrops_{biome}", rmesh))

    # Wind-sculpted sastrugi snowdrift banks hugging foundation skirts on Hale Frosthold!
    if biome == "hale_frosthold":
        snow_bm = bmesh.new()
        drifts = [
            (-19.5, -12.0, 6.2, 3.2, 1.5), (19.5, -10.0, 5.8, 3.2, 1.4),
            (-18.0,  18.8, 8.2, 3.8, 1.8), (18.0,  18.8, 7.6, 3.6, 1.7),
            ( 0.0,   19.2, 10.0, 4.0, 1.9),
        ]
        for dx, dy, rx, ry, rz in drifts:
            res = bmesh.ops.create_icosphere(snow_bm, subdivisions=3, radius=1.0)
            for v in res["verts"]:
                px, py, pz = v.co.x, v.co.y, v.co.z
                # Organic wind-carved sastrugi ridges (zero smooth egg look!)
                w = 1.0 + 0.18 * math.sin(px * 4.5 + py * 2.2) + 0.10 * math.cos(py * 6.0 - px * 3.0)
                v.co.x = px * rx * w + dx
                v.co.y = py * ry * w + dy
                v.co.z = (pz * rz * (0.85 + 0.25 * math.sin(px * 3.2))) - 0.85
        bmesh.ops.recalc_face_normals(snow_bm, faces=snow_bm.faces)
        smesh = bpy.data.meshes.new("Snowdrifts_Hale")
        snow_bm.to_mesh(smesh)
        snow_bm.free()
        for p in smesh.polygons:
            p.use_smooth = True
        smat = bpy.data.materials.new("SnowdriftMat")
        sbsdf = smat.node_tree.nodes.get("Principled BSDF")
        if sbsdf:
            sbsdf.inputs["Base Color"].default_value = (0.92, 0.96, 1.0, 1.0)
            sbsdf.inputs["Roughness"].default_value = 0.84
        smesh.materials.append(smat)
        scene.collection.objects.link(bpy.data.objects.new("Snowdrifts_Hale", smesh))


# ---------------------------------------------------------------------------
# SHOT 1: Labeled 1280x720 Studio Component Catalogue (All 27 Tier-1 Parts!)
# ---------------------------------------------------------------------------
def render_component_catalogue(out_path: str) -> None:
    t0 = time.time()
    part_names = list(ic.IND_COMPONENTS.keys())
    cols, rows = 7, 4
    pad = 6
    header_h = 34
    tile_w, tile_h = 176, 140
    caption_h = 24
    # Exact 1280 x 720 sheet!
    sheet_w = cols * tile_w + (cols + 1) * pad
    sheet_h = header_h + rows * (tile_h + caption_h) + (rows + 1) * pad
    assert sheet_w == 1280 and sheet_h == 720, f"Got {sheet_w}x{sheet_h}"

    sheet = np.full((sheet_h, sheet_w, 3), 18, dtype=np.uint8)
    sheet[0:header_h, :] = np.array([24, 29, 38], dtype=np.uint8)
    draw_text(
        sheet,
        f"TIER-1 INDUSTRIAL MODULAR COMPONENT LIBRARY ({len(part_names)} PARTS + 28 ATOMIC = {len(part_names) + 28} TOTAL)",
        12, 10, scale=2, color=(236, 242, 250),
    )

    cat_colors = {
        "Extraction & Derrick":     (255, 165, 80),
        "Tank, Silo & Piping":      (105, 210, 255),
        "Compound Decks & Freight": (150, 232, 145),
        "Interior Ops & Props":     (212, 168, 255),
    }

    tmp_png = os.path.join(OUT_DIR, "_tmp_ic_tile.png")
    print(f"[preview] Rendering {len(part_names)} studio PBR catalogue tiles ({tile_w}x{tile_h}) -> 1280x720 ...", flush=True)

    for idx, name in enumerate(part_names):
        clear_scene()
        scene = bpy.context.scene
        configure_cycles(scene, width=tile_w, height=tile_h, samples=20)
        scene.render.image_settings.file_format = "PNG"
        scene.view_settings.exposure = 0.25

        # Cool dark studio world
        world = bpy.data.worlds.new("CatWorld")
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs["Color"].default_value = (0.045, 0.055, 0.072, 1.0)
            bg.inputs["Strength"].default_value = 0.85
        scene.world = world

        obj, col_obj, _ = ic.build_component(name, load_textures=True)
        if col_obj is not None:
            col_obj.hide_render = True
            col_obj.hide_viewport = True

        bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        bmin = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
        bmax = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
        center = 0.5 * (bmin + bmax)
        dims = bmax - bmin
        radius = max(dims.length * 0.5, 0.45)

        # Grounded matte studio disc sized dynamically to component footprint
        bm = bmesh.new()
        bmesh.ops.create_circle(bm, cap_ends=True, radius=max(radius * 4.5, 6.0), segments=36)
        fmesh = bpy.data.meshes.new("TileFloor")
        bm.to_mesh(fmesh)
        bm.free()
        fmat = bpy.data.materials.new("TileFloorMat")
        fmat.use_nodes = True
        fbsdf = fmat.node_tree.nodes.get("Principled BSDF")
        if fbsdf:
            fbsdf.inputs["Base Color"].default_value = (0.048, 0.055, 0.066, 1.0)
            fbsdf.inputs["Roughness"].default_value = 0.78
        fmesh.materials.append(fmat)
        floor_obj = bpy.data.objects.new("TileFloor", fmesh)
        floor_obj.location = (center.x, center.y, bmin.z - 0.005)
        scene.collection.objects.link(floor_obj)

        # Scaled 3-point studio lighting (energy scales with radius^2 so small chairs & 12m slabs match!)
        e_scale = max((radius / 2.2) ** 2, 0.25)
        add_area_light(scene, "Key",  center + Vector((radius * 2.4, radius * 2.6, radius * 2.8)), center, 1600.0 * e_scale, (1.0, 0.95, 0.88), radius * 1.8)
        add_area_light(scene, "Fill", center + Vector((-radius * 2.8, radius * 1.8, radius * 1.8)), center, 680.0 * e_scale, (0.74, 0.86, 1.0), radius * 2.2)
        add_area_light(scene, "Rim",  center + Vector((-radius * 1.8, -radius * 2.8, radius * 2.4)), center, 1150.0 * e_scale, (0.86, 0.94, 1.0), radius * 1.5)

        # Optimal framing per silhouette (generous headroom so tall masts/chairs never clip!)
        if name in ("ic_deck_slab_12m", "ic_deck_trench_12m", "ic_starport_pad_12m"):
            az_deg, el_deg, dmult = 36.0, 42.0, 2.58
        elif name in ("ic_exhaust_flare_stack", "ic_floodlight_mast", "ic_column_segment_6m"):
            az_deg, el_deg, dmult = 32.0, 16.0, 3.28
        elif name in ("ic_int_ergo_chair", "ic_int_server_rack"):
            az_deg, el_deg, dmult = 34.0, 20.0, 2.85
        elif name in ("ic_pipe_bridge_12m", "ic_gantry_crane_bay", "ic_iso_container_6m"):
            az_deg, el_deg, dmult = 38.0, 22.0, 2.68
        else:
            az_deg, el_deg, dmult = 34.0, 22.0, 2.60

        az, el = math.radians(az_deg), math.radians(el_deg)
        vdir = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))).normalized()
        set_camera(scene, center + vdir * (radius * dmult), center, lens=45.0)

        scene.render.filepath = tmp_png
        bpy.ops.render.render(write_still=True)

        tile_img = read_png_as_u8(tmp_png)
        tris = len(obj.data.loop_triangles)
        spec = ic.IND_COMPONENTS[name]

        r = idx // cols
        c = idx % cols
        x0 = pad + c * (tile_w + pad)
        y0 = header_h + pad + r * (tile_h + caption_h + pad)
        sheet[y0:y0 + tile_h, x0:x0 + tile_w] = tile_img
        sheet[y0 + tile_h:y0 + tile_h + caption_h, x0:x0 + tile_w] = np.array([26, 31, 40], dtype=np.uint8)
        cc = cat_colors.get(spec["category"], (210, 220, 230))
        short_cat = spec["category"].split(" ")[0].upper()
        draw_text(sheet, f"{idx + 1:02d} {short_cat} {tris}T", x0 + 4, y0 + tile_h + 3, scale=1, color=cc)
        short_name = name[3:] if name.startswith("ic_") else name
        draw_text(sheet, short_name[:28], x0 + 4, y0 + tile_h + 13, scale=1, color=(238, 244, 250))

    # Slot #28 (bottom-right): Clean Modular Architecture Legend Card!
    lx0 = pad + 6 * (tile_w + pad)
    ly0 = header_h + pad + 3 * (tile_h + caption_h + pad)
    sheet[ly0:ly0 + tile_h + caption_h, lx0:lx0 + tile_w] = np.array([24, 30, 42], dtype=np.uint8)
    draw_text(sheet, "MODULAR KIT SUMMARY", lx0 + 8, ly0 + 12, scale=1, color=(120, 215, 255))
    draw_text(sheet, "27 INDUSTRIAL PARTS", lx0 + 8, ly0 + 30, scale=1, color=(240, 244, 250))
    draw_text(sheet, "+ 28 ATOMIC ARCH",    lx0 + 8, ly0 + 44, scale=1, color=(240, 244, 250))
    draw_text(sheet, "= 55 TOTAL PARTS",    lx0 + 8, ly0 + 58, scale=1, color=(255, 200, 95))
    draw_text(sheet, "3 BIOME THEMES:",     lx0 + 8, ly0 + 82, scale=1, color=(160, 235, 165))
    draw_text(sheet, "- CINDER KILN",       lx0 + 8, ly0 + 96, scale=1, color=(255, 130, 80))
    draw_text(sheet, "- HALE FROSTHOLD",    lx0 + 8, ly0 + 110, scale=1, color=(130, 220, 255))
    draw_text(sheet, "- ARDEN FALLOW",      lx0 + 8, ly0 + 124, scale=1, color=(160, 225, 130))
    draw_text(sheet, "2K PBR + WEAR + COL", lx0 + 8, ly0 + 146, scale=1, color=(200, 208, 220))

    if os.path.exists(tmp_png):
        os.remove(tmp_png)

    save_rgb_u8_as_jpeg(out_path, sheet, quality=92)
    kb = os.path.getsize(out_path) / 1024.0
    print(f"[preview] Rendered {os.path.basename(out_path)} ({kb:.0f} KB) in {time.time() - t0:.1f}s", flush=True)


# ---------------------------------------------------------------------------
# SHOT 5: Tight Hero Micro-Detail Close-Up Showcase!
# ---------------------------------------------------------------------------
def render_detail_closeup(scene: bpy.types.Scene, cache: comp_mod.ComponentCache, out_path: str) -> dict[str, Any]:
    clear_scene_objects(scene)
    configure_cycles(scene, width=1280, height=720, samples=52)
    setup_planet_sky(scene, "arden_fallow")
    build_planet_terrain(scene, "arden_fallow")
    scene.view_settings.exposure = -0.05

    comp = comp_mod.OutpostComposer(scene, cache, theme_id="arden_fallow")

    # Grounded grated utility trench deck showing recessed subterranean pipes, flanges & open valve!
    comp.place("ic_deck_trench_12m", (0.0, 0.0, 0.0), yaw_deg=0.0)
    comp.place("ic_deck_slab_12m",   (0.0, 12.0, 0.0), yaw_deg=0.0)
    comp.place("ic_deck_slab_12m",   (12.0, 0.0, 0.0), yaw_deg=0.0)
    comp.place("ic_deck_slab_12m",   (-12.0, 0.0, 0.0), yaw_deg=0.0)

    # HERO LEFT FOREGROUND: Booster Pump Manifold Skid (uncropped — twin tanks, 3 red valves, 3 brass gauges, motor!)
    comp.place("ic_pump_manifold_skid", (-3.1, -2.2, 0.0), yaw_deg=26.0)
    comp.place("ic_int_storage_pallet", (-6.0, -0.8, 0.0), yaw_deg=18.0)

    # HERO RIGHT MIDGROUND (cleanly separated from holomap!): Derrick A-Frame Hydraulic Leg + Crucible Core Pit!
    comp.place("ic_derrick_base_aframe", (7.4, 3.2, 0.0), yaw_deg=-24.0)
    comp.place("ic_crucible_core_pit",   (7.4, 3.2, 0.0), yaw_deg=-24.0)
    comp.place("ic_column_segment_6m",   (7.4, 3.2, 1.78), yaw_deg=-24.0)
    comp.place("ic_truss_tower_6m",      (7.4, 3.2, 4.80), yaw_deg=-24.0)

    # HERO CENTER-LEFT ROOFED OPEN-FRONT OPS BAY (showcasing Pillar 2A walls + ceiling + all interior Tier-1 props!)
    comp.place("wall_industrial_ribbed", (-4.2, 6.2, 0.0), yaw_deg=180.0)
    comp.place("wall_window_bay",        (-0.2, 6.2, 0.0), yaw_deg=180.0)
    comp.place("wall_corner_buttress",   (-6.2, 6.2, 0.0), yaw_deg=0.0)
    comp.place("wall_corner_buttress",   ( 1.8, 6.2, 0.0), yaw_deg=0.0)
    comp.place("flair_pipe_manifold",    (-4.2, 6.04, 1.05), yaw_deg=180.0)
    comp.place("int_concourse_floor",    (-4.2, 4.2, 0.04), yaw_deg=0.0, interior=True)
    comp.place("int_concourse_floor",    (-0.2, 4.2, 0.04), yaw_deg=0.0, interior=True)
    comp.place("int_ceiling_truss",      (-4.2, 4.2, 0.0), yaw_deg=0.0, interior=True)
    comp.place("int_ceiling_truss",      (-0.2, 4.2, 0.0), yaw_deg=0.0, interior=True)
    comp.place("roof_parapet_coping",    (-4.2, 2.2, 3.6), yaw_deg=180.0)
    comp.place("roof_parapet_coping",    (-0.2, 2.2, 3.6), yaw_deg=180.0)

    # All 5 interior operations components unobstructed inside sunlit open bay!
    comp.place("ic_int_workbench_tools", (-4.4, 5.1, 0.05), yaw_deg=0.0, interior=True)
    comp.place("ic_int_server_rack",     (-5.9, 4.1, 0.05), yaw_deg=-90.0, interior=True)
    comp.place("ic_int_command_desk",    (-1.4, 4.5, 0.05), yaw_deg=-12.0, interior=True)
    comp.place("ic_int_ergo_chair",      (-1.5, 3.4, 0.05), yaw_deg=160.0, interior=True)
    comp.place("ic_int_holomap_table",   ( 1.2, 2.4, 0.05), yaw_deg=0.0, interior=True)

    # Background depth: cargo container + silo silhouette behind open bay!
    comp.place("ic_iso_container_6m",    (-9.2, 3.6, 0.0), yaw_deg=70.0, cargo_variant="ochre")
    comp.place_silo_tower((1.5, 15.5, 0.0), yaw_deg=0.0, barrel_stacks=2, hopper_bottom=False)

    # Balanced lighting (ZERO blown-out highlights, crisp rim on valves/pistons/bolts!)
    add_point_light(scene, "CloseCrucible", (6.8, 2.0, 2.0), (1.0, 0.45, 0.08), energy=3200.0, radius=1.2)
    add_point_light(scene, "CloseHolo",     (1.2, 2.4, 1.7), (0.10, 0.88, 1.0), energy=420.0, radius=0.6)
    add_point_light(scene, "CloseBayWarm",  (-2.4, 4.2, 3.0), (1.0, 0.90, 0.72), energy=900.0, radius=1.2)
    add_area_light(scene, "CloseFill",      (-2.5, -8.5, 4.2), (0.5, 2.0, 1.4), 780.0, (0.86, 0.93, 1.0), 4.2)

    # Unobstructed dramatic 34mm hero close-up!
    set_camera(scene, eye=(-1.2, -9.2, 2.75), target=(0.8, 2.4, 1.45), lens=34.0)
    t0 = time.time()
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    kb = os.path.getsize(out_path) / 1024.0
    print(f"[preview] Rendered {os.path.basename(out_path)} ({kb:.0f} KB) in {time.time() - t0:.1f}s", flush=True)
    return comp.summary()


# ---------------------------------------------------------------------------
# Main Pipeline
# ---------------------------------------------------------------------------
def render_outpost(
    scene: bpy.types.Scene,
    cache: comp_mod.ComponentCache,
    biome: str,
    compose_fn,
    eye: tuple[float, float, float],
    target: tuple[float, float, float],
    lens: float,
    filename: str,
    samples: int = 44,
) -> dict[str, Any]:
    clear_scene_objects(scene)
    configure_cycles(scene, width=1280, height=720, samples=samples)
    setup_planet_sky(scene, biome)
    build_planet_terrain(scene, biome)

    t_comp = time.time()
    comp = compose_fn(scene, cache)
    comp_dt = time.time() - t_comp

    # Wire up composer accent point lights (molten crucibles, cryo-cyan cores, warm ops interiors)
    for i, lt in enumerate(comp.lights):
        add_point_light(scene, f"CompLight_{i}", lt["pos"], lt["rgb"], lt["energy"], lt.get("radius", 1.5))

    set_camera(scene, eye=eye, target=target, lens=lens)
    out_path = os.path.join(OUT_DIR, filename)
    t0 = time.time()
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    kb = os.path.getsize(out_path) / 1024.0
    summary = comp.summary()
    summary["compose_seconds"] = round(comp_dt, 3)
    print(
        f"[preview] Rendered {filename} ({kb:.0f} KB) in {time.time() - t0:.1f}s | "
        f"composed in {comp_dt:.2f}s: {summary['total_instances']} instances "
        f"({summary['unique_ind_components']} ind + {summary['unique_atomic_parts']} atomic = {summary['unique_total_parts']} unique parts, "
        f"{summary['total_instanced_triangles']:,} instanced tris)",
        flush=True,
    )
    return summary


def main() -> None:
    t_start = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)

    # 1. Export all 27 individual Tier-1 industrial components (.glb + _c.glb + ind_components.json)
    catalogue = ic.export_all_components(out_dir=OUT_DIR, load_textures=False)

    # 2. Shot 1: Labeled 1280x720 Studio Catalogue of ALL 27 Tier-1 industrial components!
    render_component_catalogue(os.path.join(OUT_DIR, "indmod_1_component_catalogue.jpg"))

    # 3. Build shared ComponentCache ONCE (with 2K PBR textures!) for all 3 planetary outposts + close-up
    clear_scene()
    scene = bpy.context.scene
    cache = comp_mod.ComponentCache(load_textures=True)

    manifest: dict[str, Any] = {
        "industrial_component_count": catalogue["part_count"],
        "paired_atomic_part_count": catalogue["paired_atomic_count"],
        "total_modular_surface_parts": catalogue["total_modular_surface_parts"],
        "total_library_triangles": catalogue["total_library_triangles"],
        "locations": {},
    }

    # 4. Shot 2: The Kiln (Volcanic Cinder) — 3-Derrick Heavy Smelter Refinery!
    manifest["locations"]["cinder_kiln"] = render_outpost(
        scene, cache, "cinder_kiln", comp_mod.compose_cinder_kiln,
        eye=(-68.0, -64.0, 22.0), target=(-4.0, 3.0, 11.5), lens=29.0,
        filename="indmod_2_cinder_kiln_refinery.jpg", samples=44,
    )

    # 5. Shot 3: Frosthold (Glacial Ice Moon Hale) — Compact Fortified Snowy Cryo Base!
    manifest["locations"]["hale_frosthold"] = render_outpost(
        scene, cache, "hale_frosthold", comp_mod.compose_hale_frosthold,
        eye=(-42.0, -58.0, 18.5), target=(0.0, -1.0, 7.5), lens=31.0,
        filename="indmod_3_hale_frosthold_base.jpg", samples=44,
    )

    # 6. Shot 4: Fallow (Temperate Arden) — Sprawling Frontier Cargo & Dispatch Depot!
    manifest["locations"]["arden_fallow"] = render_outpost(
        scene, cache, "arden_fallow", comp_mod.compose_arden_fallow,
        eye=(-56.0, -64.0, 21.0), target=(0.0, 1.0, 7.2), lens=29.0,
        filename="indmod_4_arden_fallow_depot.jpg", samples=44,
    )

    # 7. Shot 5: Tight Hero Micro-Detail Close-Up Showcase!
    manifest["detail_closeup"] = render_detail_closeup(
        scene, cache, os.path.join(OUT_DIR, "indmod_5_detail_closeup.jpg"),
    )

    man_path = os.path.join(OUT_DIR, "outposts_manifest.json")
    with open(man_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print(
        f"[preview] ALL DONE in {time.time() - t_start:.1f}s | "
        f"{catalogue['part_count']} Tier-1 GLBs + collision GLBs + 5 verified 1280x720 Cycles JPEGs -> {OUT_DIR}",
        flush=True,
    )


if __name__ == "__main__":
    main()

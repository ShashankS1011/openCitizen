"""Builds, exports, and renders the AAA High-Poly Ancient / Alien Ruins & Navigable Buried Vaults Kit (`ancient_ruins`).

Usage (ALWAYS run on 96-core AWS worker via Tools/cloud_blender.py — NEVER local Mac Blender!):
    python3 Tools/cloud_blender.py blender Tools/blender/loc_kit/preview_ruins.py \
      --sync-out SourceAssets/generated/loc_kit/ruins_modular

Optional flags after `--`:
    --skip-export       Skip GLB export if already generated (for fast render iteration)
    --only 2,4,5        Only render specific shot numbers (1..6)
    --samples 64        Override Cycles sample count (default 64)

Outputs into SourceAssets/generated/loc_kit/ruins_modular/:
  - 28 visual GLBs (<name>.glb) + 28 collision GLBs (<name>_c.glb)
  - ruins_components.json (sockets, bounds, tri counts, materials, portal clearances)
  - ruins_sites_manifest.json (instance counts & tri counts for all 3 planetary ruin sites)
  - 6 high-res 1600x900 Cycles renders:
      1. rn_1_component_catalogue.jpg
      2. rn_2_kharis_sun_vault_hero.jpg
      3. rn_3_causeway_portal_eyelevel.jpg
      4. rn_4_navigable_vault_corridor.jpg
      5. rn_5_grand_relic_sanctum.jpg
      6. rn_6_biome_variants_compare.jpg
"""

from __future__ import annotations

import argparse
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
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import ruins_components as rc  # noqa: E402
from loc_kit import ruins_composer as comp  # noqa: E402
from loc_kit.geom import clear_scene  # noqa: E402

OUT_DIR = rc.RUINS_OUT_DIR

# Crisp 5x7 bitmap font for contact-sheet titles & biome banners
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
    "1_monumental_exterior": (232, 162, 62),
    "2_vault_interiors":     (54,  206, 224),
    "3_rubble_expedition":   (194, 134, 88),
}


def draw_text(img: np.ndarray, text: str, x0: int, y0: int, scale: int = 1, color=(240, 242, 246)) -> None:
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
    img = bpy.data.images.new("_tmp_rn_jpg", width=w, height=h, alpha=False)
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
# Camera, Lighting & World Setup Helpers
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
    scene.cycles.adaptive_threshold = 0.022
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 2.5
    scene.cycles.volume_max_steps = 48
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 93
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 28.0) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("RuinsCam")
    cam_data.lens = lens
    cam_data.clip_start = 0.08
    cam_data.clip_end = 2500.0
    cam_obj = bpy.data.objects.new("RuinsCam", cam_data)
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
    angle_deg: float = 1.4,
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


def set_gradient_world(
    scene: bpy.types.Scene,
    horizon_col: tuple[float, float, float],
    zenith_col: tuple[float, float, float],
    ground_col: tuple[float, float, float],
    strength: float = 0.85,
) -> None:
    world = bpy.data.worlds.new("RuinsWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*ground_col, 1.0)
    e1 = ramp.color_ramp.elements.new(0.49)
    e1.color = (*horizon_col, 1.0)
    ramp.color_ramp.elements[1].position = 0.84
    ramp.color_ramp.elements[1].color = (*zenith_col, 1.0)

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = -0.35
    map_r.inputs["From Max"].default_value = 0.72
    map_r.inputs["To Min"].default_value = 0.0
    map_r.inputs["To Max"].default_value = 1.0

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def setup_exterior_lighting(scene: bpy.types.Scene, col: bpy.types.Collection, biome: str) -> None:
    """Planet-native golden-hour desert, misty emerald forest, or polar glacial twilight lighting."""
    if biome == "kharis":
        # Epic Golden-Hour Kharis Desert: deep amber-burnt-orange sunset horizon, rich dusk sapphire zenith, raking low sun!
        set_gradient_world(
            scene,
            horizon_col=(0.95, 0.44, 0.16),
            zenith_col=(0.05, 0.14, 0.36),
            ground_col=(0.36, 0.18, 0.08),
            strength=0.48,
        )
        sun = add_light(col, "KharisSun", "SUN", (0, 0, 40), energy=4.6, color=(1.0, 0.72, 0.36), angle_deg=1.1)
        aim_light(sun, (32.0, 14.0, 5.2))
        # Crisp white archaeological expedition floodlights contrasting with golden sandstone!
        sp_l = add_light(col, "ExpFloodSpotL", "SPOT", (-3.5, -13.2, 2.3), energy=3400.0, color=(0.92, 0.97, 1.0), size=0.22, spot_deg=72.0, spot_blend=0.45)
        aim_light(sp_l, (0.0, -7.0, 1.2))
        sp_r = add_light(col, "ExpFloodSpotR", "SPOT", (+4.7, -14.6, 2.3), energy=3000.0, color=(0.92, 0.97, 1.0), size=0.22, spot_deg=68.0, spot_blend=0.45)
        aim_light(sp_r, (+4.8, -11.5, 1.6))
        sp_t = add_light(col, "ExpFloodSpotT", "SPOT", (-2.5, -2.2, 4.1), energy=4200.0, color=(0.92, 0.97, 1.0), size=0.25, spot_deg=76.0, spot_blend=0.45)
        aim_light(sp_t, (0.0, 2.0, 3.8))
        # Subtle warm amber sanctuary braziers & saturated cyan portal interior mystery glow!
        add_light(col, "PortalBrazierL", "POINT", (-3.8, -0.6, 3.85), energy=950.0, color=(1.0, 0.56, 0.14), size=0.28)
        add_light(col, "PortalBrazierR", "POINT", (+3.8, -0.6, 3.85), energy=950.0, color=(1.0, 0.56, 0.14), size=0.28)
        add_light(col, "PortalInnerCyan", "POINT", (0.0, 3.8, 3.5), energy=1500.0, color=(0.06, 0.84, 1.0), size=0.55)
        add_light(col, "TentLamp", "POINT", (-7.6, -17.2, 2.45), energy=850.0, color=(1.0, 0.92, 0.78), size=0.22)

    elif biome == "arden":
        # Misty Moss-Bound Forest Sanctuary: atmospheric misty emerald-blue dusk + dramatic warm floodlights!
        set_gradient_world(
            scene,
            horizon_col=(0.28, 0.48, 0.42),
            zenith_col=(0.04, 0.13, 0.16),
            ground_col=(0.09, 0.18, 0.11),
            strength=0.76,
        )
        sun = add_light(col, "ArdenSun", "SUN", (0, 0, 40), energy=3.4, color=(0.92, 0.98, 0.84), angle_deg=2.8)
        aim_light(sun, (26.0, 14.0, 7.5))
        # Warm amber/white archaeological floodlights carving through the damp misty ruins!
        sp_1 = add_light(col, "ArdenFloodL", "SPOT", (-3.7, -12.4, 2.3), energy=7600.0, color=(1.0, 0.84, 0.56), size=0.25, spot_deg=80.0, spot_blend=0.45)
        aim_light(sp_1, (0.0, 2.0, 4.2))
        sp_2 = add_light(col, "ArdenFloodR", "SPOT", (+4.1, -13.3, 2.3), energy=6400.0, color=(1.0, 0.88, 0.64), size=0.25, spot_deg=78.0, spot_blend=0.45)
        aim_light(sp_2, (-2.5, -2.0, 3.2))
        add_light(col, "ArdenBrazierL", "POINT", (-3.4, -0.8, 3.85), energy=1400.0, color=(1.0, 0.62, 0.18), size=0.30)
        add_light(col, "ArdenBrazierR", "POINT", (+3.4, -0.8, 3.85), energy=1400.0, color=(1.0, 0.62, 0.18), size=0.30)
        add_light(col, "ArdenRelicGlow", "POINT", (0.0, 5.2, 3.4), energy=2600.0, color=(0.12, 0.98, 0.64), size=0.45)
        add_light(col, "ArdenTentLamp", "POINT", (-7.2, -16.4, 2.45), energy=1100.0, color=(1.0, 0.86, 0.62), size=0.24)

    elif biome == "vesper":
        # Vesper Glacial Buried Monolith: cold alpine polar blue-violet twilight + luminous ice-cyan veins!
        set_gradient_world(
            scene,
            horizon_col=(0.34, 0.48, 0.72),
            zenith_col=(0.02, 0.05, 0.16),
            ground_col=(0.14, 0.20, 0.32),
            strength=0.66,
        )
        sun = add_light(col, "VesperSun", "SUN", (0, 0, 40), energy=3.2, color=(0.82, 0.90, 1.0), angle_deg=2.2)
        aim_light(sun, (-24.0, 16.0, 8.0))
        # Luminous pale cyan relic aura pouring out from the snow-entombed monolith portal & rings!
        add_light(col, "VesperPortalCyan", "POINT", (0.0, 4.6, 4.2), energy=4200.0, color=(0.20, 0.86, 1.0), size=0.60)
        add_light(col, "VesperRingCyan", "POINT", (+9.0, 0.0, 3.8), energy=2200.0, color=(0.22, 0.84, 1.0), size=0.65)
        add_light(col, "VesperRelayL", "POINT", (-3.8, -1.2, 3.4), energy=850.0, color=(0.22, 0.86, 1.0), size=0.28)
        add_light(col, "VesperRelayR", "POINT", (+3.8, -1.2, 3.4), energy=850.0, color=(0.22, 0.86, 1.0), size=0.28)
        # Warm contrasting winterized expedition camp floodlights!
        sp_v1 = add_light(col, "VesperFloodR", "SPOT", (+3.7, -12.4, 2.3), energy=5600.0, color=(1.0, 0.84, 0.56), size=0.25, spot_deg=78.0, spot_blend=0.45)
        aim_light(sp_v1, (0.0, 2.0, 3.8))
        sp_v2 = add_light(col, "VesperFloodL", "SPOT", (-3.9, -13.0, 2.3), energy=4800.0, color=(0.94, 0.97, 1.0), size=0.25, spot_deg=74.0, spot_blend=0.45)
        aim_light(sp_v2, (+2.5, -5.0, 1.8))
        add_light(col, "VesperTentLamp", "POINT", (+7.2, -16.4, 2.45), energy=900.0, color=(1.0, 0.78, 0.44), size=0.24)


def add_localized_volume_box(
    collection: bpy.types.Collection,
    name: str,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    density: float = 0.018,
    color: tuple[float, float, float] = (1.0, 0.90, 0.76),
    anisotropy: float = 0.68,
) -> bpy.types.Object:
    """Adds a fast localized single-scatter Volume Scatter box for real physical sun-shaft god-rays & atmospheric mist."""
    mat = bpy.data.materials.new(f"Vol_{name}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vs = nt.nodes.new("ShaderNodeVolumeScatter")
    vs.inputs["Color"].default_value = (*color, 1.0)
    vs.inputs["Density"].default_value = density
    vs.inputs["Anisotropy"].default_value = anisotropy
    nt.links.new(vs.outputs["Volume"], out.inputs["Volume"])

    import bmesh
    bm = bmesh.new()
    m = Matrix.Translation(Vector(center)) @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    return obj


def add_vault_interior_lights(col: bpy.types.Collection, biome: str = "kharis") -> None:
    """Dramatic chiaroscuro Cycles lighting + real volumetric god-rays for the corridor & Grand Relic Sanctum!"""
    cyan = (0.05, 0.82, 1.00)
    amber = (1.00, 0.56, 0.14)
    holo = (0.08, 0.90, 1.00)

    # Localized single-scatter volumetric dust boxes (zero slowdown with volume_bounces=0!)
    # 1) Corridor sun-shaft dust column right under the breached vaulted ceiling!
    add_localized_volume_box(col, "CorridorDustVol", (0.0, 16.4, 0.35), (3.4, 6.2, 4.4), density=0.024, color=(1.0, 0.86, 0.62), anisotropy=0.72)
    # 2) Grand Relic Sanctum atmospheric cathedral mist catching the skylight beam & cyan relic aura!
    add_localized_volume_box(col, "SanctumMistVol", (0.0, 28.2, 1.4), (10.5, 10.5, 6.4), density=0.012, color=(0.76, 0.92, 1.0), anisotropy=0.62)

    # 1. RAZOR-SHARP GOLDEN DESERT SUN-SHAFT slashing diagonally through the Corridor Ceiling Breach (Y = 16.0)!
    sp_sun = add_light(
        col, "CorridorSunShaft", "SPOT",
        loc=(1.55, 14.8, 5.8), energy=115000.0, color=(1.0, 0.72, 0.32),
        size=0.08, spot_deg=24.0, spot_blend=0.14,
    )
    aim_light(sp_sun, (-0.38, 16.35, -1.80))
    add_light(col, "SunPatchBounce", "AREA", (-0.32, 16.3, -1.62), energy=160.0, color=(1.0, 0.66, 0.28), rot_deg=(180, 0, 0), size=1.4)

    # 2. Practical Corridor Expedition Work-Light & Warm Amber Sanctuary Braziers (controlled moody contrast!)
    sp_exp = add_light(
        col, "CorridorExpFlood", "SPOT",
        loc=(-1.22, 14.1, 0.48), energy=780.0, color=(0.90, 0.96, 1.0),
        size=0.14, spot_deg=64.0, spot_blend=0.45,
    )
    aim_light(sp_exp, (+1.1, 17.6, -0.7))
    add_light(col, "CorridorBrazier1", "POINT", (+1.32, 13.4, 0.18), energy=180.0, color=amber, size=0.18)
    add_light(col, "CorridorBrazier2", "POINT", (-1.32, 19.2, 0.18), energy=200.0, color=amber, size=0.18)

    # 3. GRAND 12m x 12m x 7.2m RELIC SANCTUM CHAMBER (centered at (0.0, 28.0, -1.8..+5.4))!
    #    Rich moody dark cathedral shadows punctuated by VIVID saturated cyan core & warm amber braziers!
    add_light(col, "RelicCoreMain", "POINT", (0.0, 28.0, 0.95), energy=880.0, color=holo, size=0.35)
    add_light(col, "RelicCoreUp", "POINT", (0.0, 28.0, 2.45), energy=380.0, color=cyan, size=0.45)
    add_light(col, "RelicDaisRim", "POINT", (0.0, 28.0, -0.75), energy=240.0, color=cyan, size=0.35)
    # Focused golden skylight beam slashing visibly through the Sanctum volumetric mist onto the astrolabe rings!
    sp_sanc = add_light(
        col, "SanctumSkylightBeam", "SPOT",
        loc=(1.7, 26.8, 9.2), energy=22000.0, color=(1.0, 0.78, 0.42),
        size=0.18, spot_deg=18.0, spot_blend=0.22,
    )
    aim_light(sp_sanc, (-0.15, 28.1, 0.85))

    # 4 Warm Amber Sanctuary Brazier Pylons carving dramatic orange-gold vs cyan-teal cathedral contrast!
    for i, (bx, by) in enumerate(((-2.65, 25.15), (+2.65, 25.15), (-2.65, 30.85), (+2.65, 30.85))):
        add_light(col, f"SanctumBrazier_{i}", "POINT", (bx, by, 0.25), energy=400.0, color=amber, size=0.22)
    add_light(col, "AlcoveW", "POINT", (-4.7, 28.0, 0.45), energy=150.0, color=cyan, size=0.35)
    add_light(col, "AlcoveE", "POINT", (+4.7, 28.0, 0.45), energy=150.0, color=cyan, size=0.35)
    add_light(col, "ApseSteleGlow", "POINT", (0.0, 32.1, 0.85), energy=250.0, color=amber, size=0.32)
    add_light(col, "VaultCrownFill", "AREA", (0.0, 28.0, 4.55), energy=120.0, color=(0.12, 0.60, 0.94), size=2.8)


# ---------------------------------------------------------------------------
# Render 1: 1600x900 Labeled Studio Component Catalogue (All 28 High-Poly Parts!)
# ---------------------------------------------------------------------------
def render_component_catalogue(
    cache: comp.RuinsComponentCache,
    out_path: str,
    samples: int = 24,
) -> None:
    print("[preview_ruins] Rendering Render 1: 28-part High-Poly Component Catalogue...", flush=True)
    t0 = time.time()
    cols, rows = 7, 4  # Exact 28-cell grid with ZERO empty slots!
    sheet_w, sheet_h = 1600, 900
    header_h = 54
    pad = 6
    cell_w = (sheet_w - pad * (cols + 1)) // cols
    cell_h = (sheet_h - header_h - pad * (rows + 1)) // rows
    label_h = 28
    thumb_w = cell_w
    thumb_h = cell_h - label_h

    canvas = np.full((sheet_h, sheet_w, 3), (18, 17, 20), dtype=np.uint8)
    canvas[:header_h, :] = (12, 13, 16)
    canvas[header_h - 2:header_h, :] = (232, 162, 62)
    total_tris = sum(cache.tris.values())
    draw_text(canvas, "ANCIENT_RUINS KIT - 28 HIGH-POLY NANITE TIER-1 COMPONENTS (4.0M X 3.6M GRID)", 16, 12, scale=2, color=(246, 242, 236))
    draw_text(canvas, f"TOTAL: {total_tris:,} TRIS  |  SCULPTED CYCLOPEAN STONE + OBSIDIAN/BRONZE PRECURSOR + NAVIGABLE VAULTS + EXPEDITION CAMP", 16, 36, scale=1, color=(196, 186, 172))

    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    configure_render(sc, width=thumb_w, height=thumb_h, samples=samples, exposure=0.22)
    set_gradient_world(sc, (0.10, 0.11, 0.14), (0.14, 0.16, 0.21), (0.05, 0.05, 0.07), strength=0.92)

    lcol = bpy.data.collections.new("StudioLights")
    sc.collection.children.link(lcol)
    k1 = add_light(lcol, "Key", "AREA", (12, -14, 14), energy=3800.0, color=(1.0, 0.92, 0.80), size=6.0)
    k2 = add_light(lcol, "Fill", "AREA", (-14, -8, 9), energy=1700.0, color=(0.72, 0.86, 1.0), size=7.0)
    k3 = add_light(lcol, "Rim", "AREA", (0, 14, 11), energy=2400.0, color=(1.0, 0.76, 0.48), size=5.0)

    part_names = list(rc.RUINS_COMPONENTS.keys())
    with tempfile.TemporaryDirectory() as tmpdir:
        for idx, pname in enumerate(part_names):
            r = idx // cols
            c = idx % cols
            obj_col = bpy.data.collections.new(f"Cat_{pname}")
            sc.collection.children.link(obj_col)
            obj = cache.place(obj_col, pname, (0.0, 0.0, 0.0), biome="kharis")

            meta = cache.meta[pname]
            bmin = Vector(meta["bounds_min"])
            bmax = Vector(meta["bounds_max"])
            # Frame cleanly around the visible upper monument for deep -4m burial skirt parts
            if bmin.z < -2.2 and pname not in ("rn_plinth_terrace_8m",):
                bmin = Vector((bmin.x, bmin.y, -0.45))
            center = (bmin + bmax) * 0.5
            ext = bmax - bmin
            radius = max(0.55, ext.length * 0.50)

            # Hero viewing angle tailored per component geometry
            if pname in ("rn_int_vault_ceiling_4m", "rn_int_vault_breach_4m"):
                view_dir = Vector((0.68, -0.82, -0.42)).normalized()  # Look slightly upward into vaulted coffers/breach!
            elif pname in ("rn_int_floor_glyph_4m", "rn_plinth_terrace_8m", "rn_stone_basin_channel"):
                view_dir = Vector((0.62, -0.86, 0.68)).normalized()
            elif pname == "rn_broken_ring_arch":
                view_dir = Vector((0.36, -0.96, 0.24)).normalized()
            elif pname == "rn_obelisk_spire_tall":
                view_dir = Vector((0.66, -0.82, 0.22)).normalized()
            else:
                view_dir = Vector((0.64, -0.86, 0.42)).normalized()

            dist = radius * (2.78 if pname in ("rn_expedition_floodlight", "rn_expedition_scanner_tripod", "rn_obelisk_spire_tall") else 2.50)
            eye = center + view_dir * dist
            set_camera(sc, eye, center, lens=40.0)
            aim_light(k1, center)
            aim_light(k2, center)
            aim_light(k3, center)

            tmp_jpg = os.path.join(tmpdir, f"c_{idx:02d}.jpg")
            sc.render.filepath = tmp_jpg
            bpy.ops.render.render(write_still=True)
            thumb = read_image_u8(tmp_jpg)

            x0 = pad + c * (cell_w + pad)
            y0 = header_h + pad + r * (cell_h + pad)
            canvas[y0:y0 + thumb_h, x0:x0 + thumb_w] = thumb
            canvas[y0 + thumb_h:y0 + cell_h, x0:x0 + cell_w] = (14, 15, 19)
            cat_col = CAT_COLORS.get(meta["category"], (220, 160, 70))
            canvas[y0 + thumb_h:y0 + thumb_h + 2, x0:x0 + cell_w] = cat_col

            short_name = pname.replace("rn_", "")
            if len(short_name) > 22:
                short_name = short_name[:22]
            draw_text(canvas, short_name, x0 + 5, y0 + thumb_h + 5, scale=1, color=(238, 240, 244))
            draw_text(canvas, f"{meta['tris']:,} TRIS", x0 + 5, y0 + thumb_h + 16, scale=1, color=cat_col)

            bpy.data.objects.remove(obj, do_unlink=True)
            sc.collection.children.unlink(obj_col)
            bpy.data.collections.remove(obj_col)

    save_rgb_jpeg(out_path, canvas, quality=93)
    print(f"[preview_ruins] Saved Render 1 -> {out_path} ({time.time() - t0:.1f}s)", flush=True)


# ---------------------------------------------------------------------------
# Renders 2, 3, 4, 5: Kharis Sunken Sun-Vault (Hero Exterior + Eye-Level + Navigable Vaults!)
# ---------------------------------------------------------------------------
def render_kharis_shots(
    cache: comp.RuinsComponentCache,
    out_dir: str,
    samples: int = 64,
    only: set[int] | None = None,
) -> dict[str, Any]:
    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    site_col, summary = comp.compose_ruins_site(sc, "kharis_sun_vault", cache)
    lcol = bpy.data.collections.new("KharisLights")
    sc.collection.children.link(lcol)
    setup_exterior_lighting(sc, lcol, "kharis")
    add_vault_interior_lights(lcol, "kharis")

    # Render 2: Epic Golden-Hour Hero Vista of Kharis Sunken Sun-Vault (Colossal Megastructure Scale vs Tiny Human Camp!)
    if only is None or 2 in only:
        print("[preview_ruins] Rendering Render 2: Kharis Sunken Sun-Vault Hero Vista...", flush=True)
        t0 = time.time()
        # Subtle warm golden desert atmospheric dust haze across the distant canyon & mega-rings!
        haze_obj = add_localized_volume_box(lcol, "KharisDesertHaze", (0.0, 14.0, 16.0), (96.0, 96.0, 44.0), density=0.0028, color=(1.0, 0.72, 0.42), anisotropy=0.62)
        configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.08)
        set_camera(sc, eye=(-21.5, -37.5, 9.2), target=(0.8, 1.5, 8.8), lens=23.5)
        p2 = os.path.join(out_dir, "rn_2_kharis_sun_vault_hero.jpg")
        sc.render.filepath = p2
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(haze_obj, do_unlink=True)
        print(f"[preview_ruins] Saved Render 2 -> {p2} ({time.time() - t0:.1f}s)", flush=True)

    # Render 3: Eye-Level Player Approach up Causeway toward Sanctuary Portal & LIDAR Scanner!
    if only is None or 3 in only:
        print("[preview_ruins] Rendering Render 3: Eye-Level Causeway & Sanctuary Portal...", flush=True)
        t0 = time.time()
        configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.05)
        set_camera(sc, eye=(-1.85, -17.9, 1.85), target=(0.55, 2.0, 4.10), lens=24.0)
        p3 = os.path.join(out_dir, "rn_3_causeway_portal_eyelevel.jpg")
        sc.render.filepath = p3
        bpy.ops.render.render(write_still=True)
        print(f"[preview_ruins] Saved Render 3 -> {p3} ({time.time() - t0:.1f}s)", flush=True)

    # Render 4: Navigable Subterranean Carved Temple Corridor w/ Golden Desert Sun Shaft!
    if only is None or 4 in only:
        print("[preview_ruins] Rendering Render 4: Navigable Vault Corridor w/ Sun-Shaft Breach...", flush=True)
        t0 = time.time()
        configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.22)
        set_camera(sc, eye=(-0.35, 10.65, -0.05), target=(0.12, 23.5, -0.35), lens=22.0)
        p4 = os.path.join(out_dir, "rn_4_navigable_vault_corridor.jpg")
        sc.render.filepath = p4
        bpy.ops.render.render(write_still=True)
        print(f"[preview_ruins] Saved Render 4 -> {p4} ({time.time() - t0:.1f}s)", flush=True)

    # Render 5: Grand 12m x 12m x 7.2m Double-Height Relic Sanctum Chamber!
    if only is None or 5 in only:
        print("[preview_ruins] Rendering Render 5: Grand Subterranean Relic Sanctum...", flush=True)
        t0 = time.time()
        configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.34)
        set_camera(sc, eye=(-2.55, 22.45, 0.55), target=(0.10, 28.40, 1.45), lens=18.0)
        p5 = os.path.join(out_dir, "rn_5_grand_relic_sanctum.jpg")
        sc.render.filepath = p5
        bpy.ops.render.render(write_still=True)
        print(f"[preview_ruins] Saved Render 5 -> {p5} ({time.time() - t0:.1f}s)", flush=True)

    return summary


# ---------------------------------------------------------------------------
# Render 6: Side-by-Side Biome Variants (Arden Moss-Bound L vs Vesper Glacial R)
# ---------------------------------------------------------------------------
def render_biome_variants_compare(
    cache: comp.RuinsComponentCache,
    out_path: str,
    samples: int = 64,
) -> list[dict[str, Any]]:
    print("[preview_ruins] Rendering Render 6: Biome Variants Comparison (Arden L vs Vesper R)...", flush=True)
    t0 = time.time()
    sheet_w, sheet_h = 1600, 900
    header_h = 54
    footer_h = 44
    divider = 8
    panel_w = (sheet_w - divider) // 2
    panel_h = sheet_h - header_h - footer_h

    canvas = np.full((sheet_h, sheet_w, 3), (14, 16, 20), dtype=np.uint8)
    canvas[:header_h, :] = (10, 12, 16)
    canvas[header_h - 2:header_h, :] = (54, 206, 224)
    draw_text(canvas, "ANCIENT_RUINS MULTI-BIOME MATERIAL SYSTEM - EXACT SAME 28 HIGH-POLY MESHES", 16, 12, scale=2, color=(244, 246, 250))
    draw_text(canvas, "OBJECT-LEVEL LAYERED PBR OVERRIDES: TEMPERATE MOSS OVERGROWTH (ARDEN)  VS  ARCTIC GLACIAL BASALT & SNOWDRIFTS (VESPER)", 16, 36, scale=1, color=(174, 192, 206))

    summaries: list[dict[str, Any]] = []
    sc = bpy.context.scene
    with tempfile.TemporaryDirectory() as tmpdir:
        panels = [
            (
                "arden_moss_sanctuary",
                "arden",
                (-20.5, -34.5, 9.2),
                (0.5, 1.0, 8.2),
                0.38,
                (0.0042, (0.48, 0.84, 0.72)),
                "ARDEN MOSS-BOUND FOREST SANCTUARY  |  TEMPERATE OVERGROWN  |  WEALTH 0.10",
                (76, 212, 148),
            ),
            (
                "vesper_glacial_monolith",
                "vesper",
                (+20.5, -34.5, 9.2),
                (-0.5, 1.0, 8.2),
                0.24,
                (0.0032, (0.62, 0.80, 1.00)),
                "VESPER GLACIAL BURIED MONOLITH  |  ARCTIC SNOW & BASALT  |  WEALTH 0.15",
                (110, 214, 248),
            ),
        ]
        for pi, (site_id, biome, eye, target, exp, haze_cfg, banner, accent) in enumerate(panels):
            clear_scene_keep_cache(sc)
            _, summary = comp.compose_ruins_site(sc, site_id, cache)
            summaries.append(summary)
            lcol = bpy.data.collections.new(f"Lights_{biome}")
            sc.collection.children.link(lcol)
            setup_exterior_lighting(sc, lcol, biome)
            add_localized_volume_box(lcol, f"Haze_{biome}", (0.0, 8.0, 14.0), (88.0, 88.0, 38.0), density=haze_cfg[0], color=haze_cfg[1], anisotropy=0.58)

            configure_render(sc, width=panel_w, height=panel_h, samples=samples, exposure=exp)
            set_camera(sc, eye=eye, target=target, lens=23.5)
            tmp_jpg = os.path.join(tmpdir, f"biome_{pi}.jpg")
            sc.render.filepath = tmp_jpg
            bpy.ops.render.render(write_still=True)
            img_u8 = read_image_u8(tmp_jpg)

            x0 = 0 if pi == 0 else panel_w + divider
            canvas[header_h:header_h + panel_h, x0:x0 + panel_w] = img_u8
            # Footer biome label bar
            fy0 = header_h + panel_h
            canvas[fy0:sheet_h, x0:x0 + panel_w] = (14, 17, 22)
            canvas[fy0:fy0 + 3, x0:x0 + panel_w] = accent
            draw_text(canvas, banner, x0 + 14, fy0 + 15, scale=1, color=(238, 242, 248))
            draw_text(
                canvas,
                f"{summary['instances']} INSTANCES  |  {summary['instanced_tris']:,} INSTANCED TRIS",
                x0 + 14, fy0 + 28, scale=1, color=accent,
            )

    save_rgb_jpeg(out_path, canvas, quality=93)
    print(f"[preview_ruins] Saved Render 6 -> {out_path} ({time.time() - t0:.1f}s)", flush=True)
    return summaries


# ---------------------------------------------------------------------------
# Main Orchestrator
# ---------------------------------------------------------------------------
def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build & render ancient_ruins modular kit")
    parser.add_argument("--skip-export", action="store_true", help="Skip exporting 28 GLBs + collision GLBs")
    parser.add_argument("--only", type=str, default="", help="Comma-separated shot numbers to render (e.g. 2,4,5)")
    parser.add_argument("--samples", type=int, default=64, help="Cycles sample count (default 64)")
    args = parser.parse_args(argv)

    only: set[int] | None = None
    if args.only.strip():
        only = {int(s.strip()) for s in args.only.split(",") if s.strip()}

    os.makedirs(OUT_DIR, exist_ok=True)
    t_all = time.time()

    # Step 1: Export all 28 high-poly visual GLBs + 28 collision GLBs + ruins_components.json
    if not args.skip_export:
        print("[preview_ruins] Step 1: Exporting 28 high-poly visual + collision GLBs...", flush=True)
        rc.export_all_components(out_dir=OUT_DIR, biome="kharis")

    # Step 2: Populate mesh cache once for all renders
    print("[preview_ruins] Step 2: Building shared 28-component high-poly mesh cache...", flush=True)
    clear_scene()
    cache = comp.RuinsComponentCache(base_biome="kharis")
    for pname in rc.RUINS_COMPONENTS:
        cache.get_mesh(pname)
    total_unique_tris = sum(cache.tris.values())
    print(f"[preview_ruins] Cache ready: {len(cache.meshes)} meshes, {total_unique_tris:,} unique tris.", flush=True)

    # Step 3: Render 1 — 28-part Labeled Studio Component Catalogue
    if only is None or 1 in only:
        render_component_catalogue(
            cache,
            os.path.join(OUT_DIR, "rn_1_component_catalogue.jpg"),
            samples=min(28, args.samples),
        )

    # Step 4: Renders 2, 3, 4, 5 — Kharis Sunken Sun-Vault (Exterior + Causeway + Sunlit Corridor + Grand Sanctum)
    sites_manifest: list[dict[str, Any]] = []
    if only is None or any(k in only for k in (2, 3, 4, 5)):
        kharis_sum = render_kharis_shots(cache, OUT_DIR, samples=args.samples, only=only)
        sites_manifest.append(kharis_sum)

    # Step 5: Render 6 — Side-by-Side Biome Variants (Arden Moss-Bound L vs Vesper Glacial R)
    if only is None or 6 in only:
        biome_sums = render_biome_variants_compare(
            cache,
            os.path.join(OUT_DIR, "rn_6_biome_variants_compare.jpg"),
            samples=args.samples,
        )
        sites_manifest.extend(biome_sums)

    if sites_manifest:
        mpath = os.path.join(OUT_DIR, "ruins_sites_manifest.json")
        with open(mpath, "w", encoding="utf-8") as f:
            json.dump({"kit": "ancient_ruins", "sites": sites_manifest}, f, indent=2)
        print(f"[preview_ruins] Wrote site manifest -> {mpath}", flush=True)

    print(f"[preview_ruins] ALL DONE in {time.time() - t_all:.1f}s -> {OUT_DIR}", flush=True)


if __name__ == "__main__":
    main()

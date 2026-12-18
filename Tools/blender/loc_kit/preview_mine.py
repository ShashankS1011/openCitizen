"""Builds, exports, and renders the AAA High-Poly Subterranean Mine & Cliff-Embedded Outpost Kit.

Usage (ALWAYS run on AWS NVIDIA GPU worker via Tools/cloud_gpu.py — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_mine.py \
      --sync-in SourceAssets/pbr_library \
      --sync-out SourceAssets/generated/loc_kit/mine_modular

Outputs into SourceAssets/generated/loc_kit/mine_modular/:
  - 30 visual GLBs (<name>.glb) + 30 collision GLBs (<name>_c.glb)
  - mine_components.json (sockets, bounds, tri counts, materials)
  - mines_manifest.json (instance counts & tri counts for all 3 planetary cliff-embedded mines)
  - 6 crisp 1600x900 Cycles OptiX GPU renders:
      1. mine_1_component_catalogue.jpg
      2. mine_2_cinder_cliff_exterior.jpg
      3. mine_3_tunnel_walkthrough.jpg
      4. mine_4_cavern_hall_interior.jpg
      5. mine_5_control_room_and_vein.jpg
      6. mine_6_biome_variants_compare.jpg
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

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from loc_kit import mine_components as mc  # noqa: E402
from loc_kit import mine_composer as comp  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import clear_scene  # noqa: E402

OUT_DIR = mc.MINE_OUT_DIR

# Crisp 5x7 bitmap font for contact-sheet titles & panel banners (zero external font deps)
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
    "1_exterior_cliff":      (224, 128, 42),
    "2_subterranean_tunnels": (235, 182, 48),
    "3_cavern_hall_control": (72,  188, 224),
    "4_mine_props":          (138, 198, 92),
}


def draw_text(img: np.ndarray, text: str, x0: int, y0: int, scale: int = 1, color=(238, 242, 248)) -> None:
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
    img = bpy.data.images.new("_tmp_mine_jpg", width=w, height=h, alpha=False)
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
    """Clears all objects & child collections from scene while preserving cached meshes & PBR textures."""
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


def configure_render(scene: bpy.types.Scene, width: int = 1600, height: int = 900, samples: int = 96, exposure: float = 0.0) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 93
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 28.0) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("MineCam")
    cam_data.lens = lens
    cam_data.clip_start = 0.08
    cam_data.clip_end = 2000.0
    cam_obj = bpy.data.objects.new("MineCam", cam_data)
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
    angle_deg: float = 1.5,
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
    # Prevent invisible studio/fill area light cards from showing up as white blobs through glass windows!
    if ltype in ("AREA", "POINT"):
        lobj.visible_camera = False
        lobj.visible_transmission = False
        lobj.visible_glossy = False
    collection.objects.link(lobj)
    return lobj


def aim_light(obj: bpy.types.Object, target) -> None:
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def set_gradient_world(
    scene: bpy.types.Scene,
    horizon_col: tuple[float, float, float],
    zenith_col: tuple[float, float, float],
    ground_col: tuple[float, float, float],
    strength: float = 1.0,
) -> None:
    world = bpy.data.worlds.new("MineWorld")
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
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (*zenith_col, 1.0)

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = -0.35
    map_r.inputs["From Max"].default_value = 0.75
    map_r.inputs["To Min"].default_value = 0.0
    map_r.inputs["To Max"].default_value = 1.0

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_subterranean_lights(col: bpy.types.Collection, biome: str = "cinder") -> None:
    """Adds practical industrial Cycles lights matching every tunnel sconce, cavern floodlight & console."""
    b = mc.MINE_BIOMES[biome]
    amber = b["amber_color"]
    warm = b["warm_color"]
    cyan = b["cyan_color"]
    vein = b["ore_vein_color"]

    # 1. Portal threshold & Main Haulage Tunnel caged amber sodium work-lights (Y = 0..20)
    for idx, y in enumerate((0.0, 4.0, 8.0, 12.0, 16.0, 20.0)):
        add_light(col, f"TunAmber_{idx}", "POINT", (-0.95, y, 3.05), energy=520.0, color=amber, size=0.22)
        # Subtle upward warm bounce so rock vault & curved steel I-beam arches read with dramatic relief!
        add_light(col, f"TunFill_{idx}", "POINT", (0.25, y, 1.85), energy=140.0, color=warm, size=0.55)

    # 2. East Active Mineral Ore Vein Branch (X = +4..+9.5, Y = 12.0)
    add_light(col, "EastTun_0", "POINT", (4.0, 12.6, 3.0), energy=360.0, color=amber, size=0.25)
    add_light(col, "EastTun_1", "POINT", (7.6, 12.5, 2.9), energy=260.0, color=amber, size=0.25)
    # Portable floodlight beam aimed directly onto the crystalline glowing ore vein face!
    sp_vein = add_light(col, "VeinFlood", "SPOT", (7.55, 11.15, 1.55), energy=950.0, color=warm, size=0.16, spot_deg=68.0, spot_blend=0.45)
    aim_light(sp_vein, (9.35, 12.05, 1.75))
    # Practical emissive ore vein bounce light casting rich mineral glow onto the tripod rock-drill!
    add_light(col, "VeinOreGlow", "POINT", (9.05, 12.0, 1.85), energy=480.0, color=vein, size=0.55)

    # 3. Underground Cavern Mining Hall (Y = 24..36, X = -4..+8, Z = 0..8.5)
    for idx, cy in enumerate((24.0, 28.0, 32.0, 36.0)):
        # Overhead floodlight cluster area lamps suspended beneath each cavern rib arch (moody drama!)
        add_light(col, f"CavCeiling_{idx}", "AREA", (0.0, cy, 6.75), energy=820.0, color=warm, rot_deg=(0, 0, 0), size=1.45)
    # Dramatic raking amber/warm tripod floodlights aimed at the Jaw Ore Crusher & Overhead Bridge Crane!
    sp_cr1 = add_light(col, "CrusherSpot1", "SPOT", (2.25, 31.8, 2.15), energy=2600.0, color=amber, size=0.22, spot_deg=68.0, spot_blend=0.40)
    aim_light(sp_cr1, (-0.85, 33.0, 1.85))
    sp_cr2 = add_light(col, "CrusherSpot2", "SPOT", (-2.65, 35.4, 2.15), energy=1900.0, color=warm, size=0.22, spot_deg=72.0, spot_blend=0.45)
    aim_light(sp_cr2, (0.4, 31.8, 3.2))
    # Subtle upward dramatic industrial accent under the overhead bridge crane
    add_light(col, "CraneUpGlow", "POINT", (0.0, 31.2, 4.95), energy=380.0, color=amber, size=0.55)

    # West Refuge Alcove Bay & East Lower Locker/Stair Gallery
    add_light(col, "AlcoveLamp", "POINT", (-5.3, 24.0, 2.95), energy=320.0, color=amber, size=0.25)
    add_light(col, "StairLamp", "POINT", (4.8, 25.5, 3.15), energy=420.0, color=amber, size=0.32)
    add_light(col, "LockerBayLamp", "POINT", (5.8, 33.2, 3.10), energy=380.0, color=warm, size=0.40)
    add_light(col, "CatwalkLamp", "POINT", (3.35, 32.0, 5.15), energy=300.0, color=amber, size=0.30)

    # 4. Elevated Mine Control Room Interior (X = +6.15, Y = 30.5 & 34.5, Z = 3.6..6.8)
    for idx, ry in enumerate((30.5, 34.5)):
        add_light(col, f"CtrlCeil_{idx}", "AREA", (6.55, ry, 6.62), energy=165.0, color=warm, size=1.1)
        add_light(col, f"CtrlHolo_{idx}", "POINT", (5.50, ry, 4.95), energy=95.0, color=cyan, size=0.26)


def setup_exterior_lighting(scene: bpy.types.Scene, col: bpy.types.Collection, biome: str) -> None:
    """Sets planet-native sky, sun, chasm bounce & portal interior spill for each exterior biome."""
    if biome == "cinder":
        set_gradient_world(
            scene,
            horizon_col=(0.42, 0.16, 0.08),
            zenith_col=(0.06, 0.07, 0.10),
            ground_col=(0.24, 0.07, 0.02),
            strength=0.95,
        )
        # Dramatic low volcanic key sun raking across fractured cliff face & cantilevered trusses!
        sun = add_light(col, "CinderSun", "SUN", (0, 0, 30), energy=4.6, color=(1.0, 0.72, 0.48), angle_deg=2.2)
        aim_light(sun, (22.0, 18.0, 6.0))
        # Blazing magma chasm uplight reflecting off the underside of the cantilevered landing pad trusses!
        add_light(col, "LavaUplight1", "AREA", (0.0, -11.5, -6.8), energy=9500.0, color=(1.0, 0.24, 0.02), rot_deg=(180, 0, 0), size=12.0)
        add_light(col, "LavaUplight2", "AREA", (-11.0, -10.0, -6.8), energy=3800.0, color=(1.0, 0.20, 0.02), rot_deg=(180, 0, 0), size=9.0)
        # Warm interior portal glow spilling out onto the landing pad apron!
        add_light(col, "PortalSpill", "AREA", (0.0, -0.4, 2.8), energy=2200.0, color=(1.0, 0.56, 0.14), rot_deg=(80, 0, 0), size=2.4)
        add_light(col, "PadWorkL", "POINT", (-4.4, -3.2, 2.2), energy=650.0, color=(1.0, 0.78, 0.48), size=0.35)
        add_light(col, "PadWorkR", "POINT", (4.5, -3.4, 2.2), energy=650.0, color=(1.0, 0.78, 0.48), size=0.35)
        add_light(col, "HopperLamp", "POINT", (11.5, -3.8, 3.6), energy=900.0, color=(1.0, 0.60, 0.18), size=0.45)

    elif biome == "kharis":
        set_gradient_world(
            scene,
            horizon_col=(0.86, 0.62, 0.42),
            zenith_col=(0.24, 0.42, 0.68),
            ground_col=(0.48, 0.26, 0.14),
            strength=1.15,
        )
        # Crisp bright desert canyon sunlight sculpting the red sandstone strata!
        sun = add_light(col, "KharisSun", "SUN", (0, 0, 30), energy=6.2, color=(1.0, 0.88, 0.70), angle_deg=1.4)
        aim_light(sun, (20.0, 14.0, 10.0))
        # Subtle warm sandstone canyon bounce + shadowed cool-amber portal spill
        add_light(col, "CanyonBounce", "AREA", (0.0, -14.0, -5.5), energy=5500.0, color=(0.95, 0.52, 0.28), rot_deg=(180, 0, 0), size=16.0)
        add_light(col, "KharisPortalGlow", "AREA", (-2.0, -0.2, 2.8), energy=1400.0, color=(1.0, 0.64, 0.22), rot_deg=(80, 0, 0), size=2.2)
        add_light(col, "KharisTun1", "POINT", (-2.0, 4.0, 3.0), energy=550.0, color=(1.0, 0.62, 0.18), size=0.28)
        add_light(col, "KharisTun2", "POINT", (-2.0, 8.0, 3.0), energy=480.0, color=(1.0, 0.62, 0.18), size=0.28)

    elif biome == "hale":
        set_gradient_world(
            scene,
            horizon_col=(0.46, 0.62, 0.82),
            zenith_col=(0.08, 0.16, 0.32),
            ground_col=(0.32, 0.44, 0.58),
            strength=1.05,
        )
        # Low cool-blue polar sun grazing the frosted glacial cliff & snow-dusted trusses!
        sun = add_light(col, "HaleSun", "SUN", (0, 0, 30), energy=4.4, color=(0.82, 0.92, 1.0), angle_deg=2.0)
        aim_light(sun, (-18.0, 16.0, 8.0))
        # Crisp glacier ice bounce from below
        add_light(col, "GlacierBounce", "AREA", (0.0, -13.0, -5.8), energy=4800.0, color=(0.68, 0.86, 1.0), rot_deg=(180, 0, 0), size=16.0)
        # Dramatic WARM AMBER interior bunker glow spilling boldly out of the ice-cave tunnel entrance!
        add_light(col, "HalePortalWarm", "AREA", (0.0, -0.3, 2.8), energy=3600.0, color=(1.0, 0.54, 0.12), rot_deg=(78, 0, 0), size=2.6)
        add_light(col, "HaleTun1", "POINT", (0.0, 4.0, 3.0), energy=950.0, color=(1.0, 0.58, 0.14), size=0.30)
        add_light(col, "HaleTun2", "POINT", (0.0, 8.0, 3.0), energy=850.0, color=(1.0, 0.58, 0.14), size=0.30)
        add_light(col, "HaleCtrlGlow", "POINT", (-10.2, -1.8, 5.4), energy=520.0, color=(1.0, 0.62, 0.16), size=0.40)
        add_light(col, "HalePadWorkL", "POINT", (-4.4, -3.0, 2.1), energy=800.0, color=(1.0, 0.72, 0.34), size=0.32)
        add_light(col, "HalePadWorkR", "POINT", (4.4, -3.0, 2.1), energy=800.0, color=(1.0, 0.72, 0.34), size=0.32)


# ---------------------------------------------------------------------------
# Render 1: 1600x900 Labeled Studio Component Catalogue (All 30 High-Poly Parts!)
# ---------------------------------------------------------------------------
def render_component_catalogue(
    cache: comp.MineComponentCache,
    out_path: str,
    samples: int = 32,
) -> None:
    print("[preview_mine] Rendering Render 1: 30-part High-Poly Component Catalogue...")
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

    canvas = np.full((sheet_h, sheet_w, 3), (18, 20, 24), dtype=np.uint8)
    # Header bar
    canvas[:header_h, :] = (12, 14, 18)
    canvas[header_h - 2:header_h, :] = (232, 134, 42)
    total_tris = sum(cache.tris.values())
    draw_text(canvas, "CLIFF_MINE KIT - 30 HIGH-POLY NANITE TIER-1 COMPONENTS (4.0M X 3.6M GRID)", 16, 12, scale=2, color=(244, 246, 250))
    draw_text(canvas, f"TOTAL: {total_tris:,} TRIS  |  SCULPTED MULTI-OCTAVE ROCK + BOLTED INDUSTRIAL STEEL + BEZIER CABLES", 16, 36, scale=1, color=(178, 190, 204))

    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    configure_render(sc, width=thumb_w, height=thumb_h, samples=samples, exposure=0.15)
    set_gradient_world(sc, (0.09, 0.10, 0.13), (0.14, 0.16, 0.21), (0.05, 0.06, 0.08), strength=0.9)

    # Studio 3-point lighting + matte dark pedestal disc
    lcol = bpy.data.collections.new("StudioLights")
    sc.collection.children.link(lcol)
    k1 = add_light(lcol, "Key", "AREA", (12, -14, 14), energy=3600.0, color=(1.0, 0.94, 0.86), size=6.0)
    aim_light(k1, (0, 0, 2))
    k2 = add_light(lcol, "Fill", "AREA", (-14, -8, 9), energy=1600.0, color=(0.76, 0.88, 1.0), size=7.0)
    aim_light(k2, (0, 0, 2))
    k3 = add_light(lcol, "Rim", "AREA", (0, 14, 11), energy=2200.0, color=(1.0, 0.78, 0.52), size=5.0)
    aim_light(k3, (0, 0, 2))

    part_names = list(mc.MINE_COMPONENTS.keys())
    with tempfile.TemporaryDirectory() as tmpdir:
        for idx, pname in enumerate(part_names):
            r = idx // cols
            c = idx % cols
            obj_col = bpy.data.collections.new(f"Cat_{pname}")
            sc.collection.children.link(obj_col)
            obj = cache.place(obj_col, pname, (0.0, 0.0, 0.0), biome="cinder")

            # Compute tight bounding box for clean 3/4 framing
            meta = cache.meta[pname]
            bmin = Vector(meta["bounds_min"])
            bmax = Vector(meta["bounds_max"])
            center = (bmin + bmax) * 0.5
            extent = bmax - bmin
            radius = max(0.8, extent.length * 0.54)

            # Adjust angle for components whose hero face points -X or -Y
            if pname in ("mn_tunnel_alcove_bay_4m", "mn_control_bay_window_4m", "mn_control_console_desk"):
                cam_dir = Vector((-1.25, -0.82, 0.58)).normalized()
            elif pname in ("mn_tunnel_straight_4m", "mn_tunnel_blast_door_4m", "mn_tunnel_deadend_vein_4m", "mn_tunnel_slope_ramp_8m", "mn_cavern_rib_arch_8m"):
                cam_dir = Vector((0.36, -1.35, 0.34)).normalized()
            elif pname == "mn_cantilever_pad_12m":
                cam_dir = Vector((0.88, -1.12, 0.78)).normalized()
            else:
                cam_dir = Vector((0.85, -1.15, 0.56)).normalized()

            dist = radius * 2.05
            eye = center + cam_dir * dist
            cam_obj = set_camera(sc, eye, center, lens=36.0)

            # Scale key/fill light positions proportionally to bounding sphere
            k1.location = center + Vector((1.8, -2.0, 2.2)) * radius
            aim_light(k1, center)
            k1.data.energy = 110.0 * (radius ** 2)
            k2.location = center + Vector((-2.2, -1.2, 1.4)) * radius
            aim_light(k2, center)
            k2.data.energy = 52.0 * (radius ** 2)
            k3.location = center + Vector((0.0, 2.2, 1.8)) * radius
            aim_light(k3, center)
            k3.data.energy = 70.0 * (radius ** 2)

            tmp_png = os.path.join(tmpdir, f"thumb_{idx:02d}.png")
            sc.render.image_settings.file_format = "PNG"
            sc.render.filepath = tmp_png
            bpy.ops.render.render(write_still=True)
            thumb = read_image_u8(tmp_png)

            # Composite into contact sheet cell
            x0 = pad + c * (cell_w + pad)
            y0 = header_h + pad + r * (cell_h + pad)
            canvas[y0:y0 + thumb_h, x0:x0 + thumb_w] = thumb
            canvas[y0 + thumb_h:y0 + cell_h, x0:x0 + cell_w] = (24, 27, 33)
            cat_col = CAT_COLORS.get(meta["category"], (200, 140, 60))
            canvas[y0 + thumb_h:y0 + thumb_h + 3, x0:x0 + cell_w] = cat_col

            short_name = pname.replace("mn_", "")
            tris_k = f"{meta['tris'] / 1000.0:.1f}K" if meta["tris"] >= 1000 else str(meta["tris"])
            draw_text(canvas, short_name[:22], x0 + 5, y0 + thumb_h + 6, scale=1, color=(236, 240, 246))
            draw_text(canvas, f"{tris_k} TRIS", x0 + cell_w - 64, y0 + thumb_h + 15, scale=1, color=cat_col)

            # Clean up cell object & camera
            bpy.data.objects.remove(obj)
            bpy.data.collections.remove(obj_col)
            bpy.data.objects.remove(cam_obj)

    save_rgb_jpeg(out_path, canvas)
    print(f"[preview_mine] Saved {out_path} in {time.time() - t0:.1f}s")


# ---------------------------------------------------------------------------
# Renders 2, 3, 4, 5: Cinder Hero Base Exterior + Full Subterranean Walkthrough
# ---------------------------------------------------------------------------
def render_cinder_hero_suite(
    cache: comp.MineComponentCache,
    out_dir: str,
    samples_ext: int = 96,
    samples_int: int = 112,
) -> dict[str, Any]:
    """Builds the full Cinder Deep-Core Basalt Mine ONCE and renders shots 2, 3, 4, and 5!"""
    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    base_col, stats = comp.compose_mine_location(sc, cache, "cinder_deepcore", include_backdrop=True)

    ext_lights = bpy.data.collections.new("ExtLights_Cinder")
    sc.collection.children.link(ext_lights)
    setup_exterior_lighting(sc, ext_lights, "cinder")

    int_lights = bpy.data.collections.new("IntLights_Cinder")
    sc.collection.children.link(int_lights)
    add_subterranean_lights(int_lights, "cinder")

    # --- RENDER 2: Dramatic Exterior Hero Shot of Cinder Cliff-Embedded Mine & Cantilevered Pad ---
    print("[preview_mine] Rendering Render 2: Cinder Cliff-Embedded Exterior & Cantilevered Pad...")
    t0 = time.time()
    configure_render(sc, width=1600, height=900, samples=samples_ext, exposure=0.10)
    cam2 = set_camera(sc, eye=(-16.8, -23.5, 8.6), target=(1.2, -2.8, 1.4), lens=27.0)
    sc.render.filepath = os.path.join(out_dir, "mine_2_cinder_cliff_exterior.jpg")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam2)
    print(f"[preview_mine] Saved mine_2_cinder_cliff_exterior.jpg in {time.time() - t0:.1f}s")

    # For subterranean interior renders (3, 4, 5), dim world sky cleanly so underground mood is pure Lumen/Cycles!
    set_gradient_world(sc, (0.015, 0.012, 0.010), (0.01, 0.01, 0.012), (0.01, 0.008, 0.006), strength=0.18)

    # --- RENDER 3: Eye-Level Player Walkthrough in Navigable Rock-Cut & Steel-Ribbed Tunnel ---
    print("[preview_mine] Rendering Render 3: Eye-Level Subterranean Tunnel Walkthrough...")
    t0 = time.time()
    configure_render(sc, width=1600, height=900, samples=samples_int, exposure=0.12)
    cam3 = set_camera(sc, eye=(-0.38, 4.95, 1.65), target=(0.18, 22.5, 1.58), lens=23.0)
    sc.render.filepath = os.path.join(out_dir, "mine_3_tunnel_walkthrough.jpg")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam3)
    print(f"[preview_mine] Saved mine_3_tunnel_walkthrough.jpg in {time.time() - t0:.1f}s")

    # --- RENDER 4: Sweeping Wide Shot of Multi-Level Underground Cavern Mining Hall ---
    print("[preview_mine] Rendering Render 4: Multi-Level Underground Cavern Mining Hall...")
    t0 = time.time()
    configure_render(sc, width=1600, height=900, samples=samples_int, exposure=0.05)
    cam4 = set_camera(sc, eye=(-1.85, 23.05, 3.65), target=(1.35, 32.8, 2.55), lens=20.0)
    sc.render.filepath = os.path.join(out_dir, "mine_4_cavern_hall_interior.jpg")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam4)
    print(f"[preview_mine] Saved mine_4_cavern_hall_interior.jpg in {time.time() - t0:.1f}s")

    # --- RENDER 5: Split Showcase — Elevated Control Room Overlook (L) + Active Ore Vein Face (R) ---
    print("[preview_mine] Rendering Render 5: Elevated Control Room & Active Ore Vein Split...")
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmpdir:
        configure_render(sc, width=800, height=900, samples=samples_ext, exposure=0.15)
        sc.render.image_settings.file_format = "PNG"

        # Left Panel: Inside Elevated Mine Control Room right behind hero console + holo-strata scanner looking down into Cavern Pit!
        cam5l = set_camera(sc, eye=(7.05, 29.85, 5.12), target=(-0.65, 32.85, 2.35), lens=20.0)
        p_left = os.path.join(tmpdir, "ctrl_room.png")
        sc.render.filepath = p_left
        bpy.ops.render.render(write_still=True)
        img_l = read_image_u8(p_left)
        bpy.data.objects.remove(cam5l)

        # Right Panel: Active Mineral Ore Vein Heading with bold protruding glowing crystals & tripod pneumatic drill!
        cam5r = set_camera(sc, eye=(5.25, 11.42, 1.56), target=(9.35, 12.02, 1.68), lens=24.0)
        p_right = os.path.join(tmpdir, "ore_vein.png")
        sc.render.filepath = p_right
        bpy.ops.render.render(write_still=True)
        img_r = read_image_u8(p_right)
        bpy.data.objects.remove(cam5r)

    comp_img = np.zeros((900, 1600, 3), dtype=np.uint8)
    comp_img[:, :800] = img_l
    comp_img[:, 800:] = img_r
    # Clean divider & crisp top banners
    comp_img[:, 798:802] = (232, 134, 42)
    comp_img[:38, :798] = (14, 16, 20)
    comp_img[:38, 802:] = (14, 16, 20)
    comp_img[36:38, :] = (232, 134, 42)
    draw_text(comp_img, "ELEVATED MINE CONTROL ROOM - OVERLOOKING CAVERN PIT", 14, 12, scale=2, color=(244, 246, 250))
    draw_text(comp_img, "ACTIVE MINERAL ORE VEIN HEADING - TRIPOD DRILL RIG", 816, 12, scale=2, color=(244, 246, 250))

    p5 = os.path.join(out_dir, "mine_5_control_room_and_vein.jpg")
    save_rgb_jpeg(p5, comp_img)
    print(f"[preview_mine] Saved {p5} in {time.time() - t0:.1f}s")
    return stats


# ---------------------------------------------------------------------------
# Render 6: 1600x900 Side-by-Side Biome Variants (Kharis Red Sandstone vs Hale Arctic Ice)
# ---------------------------------------------------------------------------
def render_biome_variants_compare(
    cache: comp.MineComponentCache,
    out_dir: str,
    samples: int = 96,
) -> tuple[dict[str, Any], dict[str, Any]]:
    print("[preview_mine] Rendering Render 6: Kharis Canyon vs Hale Arctic Ice-Cave Comparison...")
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmpdir:
        # Left Panel: Kharis Canyon Cliff-Cut Base (Arid Red Sandstone, Wealth 0.25)
        sc = bpy.context.scene
        clear_scene_keep_cache(sc)
        _, stats_kh = comp.compose_mine_location(sc, cache, "kharis_canyon", include_backdrop=True)
        lcol_kh = bpy.data.collections.new("Lights_Kharis")
        sc.collection.children.link(lcol_kh)
        setup_exterior_lighting(sc, lcol_kh, "kharis")
        configure_render(sc, width=800, height=900, samples=samples, exposure=-0.10)
        sc.render.image_settings.file_format = "PNG"
        set_camera(sc, eye=(-15.5, -24.0, 8.8), target=(2.0, -2.5, 1.5), lens=24.0)
        p_kh = os.path.join(tmpdir, "kharis.png")
        sc.render.filepath = p_kh
        bpy.ops.render.render(write_still=True)
        img_kh = read_image_u8(p_kh)

        # Right Panel: Hale Glacial Ice-Cave Bunker (Arctic Snow/Ice, Wealth 0.40)
        sc = bpy.context.scene
        clear_scene_keep_cache(sc)
        _, stats_ha = comp.compose_mine_location(sc, cache, "hale_glacier", include_backdrop=True)
        lcol_ha = bpy.data.collections.new("Lights_Hale")
        sc.collection.children.link(lcol_ha)
        setup_exterior_lighting(sc, lcol_ha, "hale")
        configure_render(sc, width=800, height=900, samples=samples, exposure=0.08)
        sc.render.image_settings.file_format = "PNG"
        set_camera(sc, eye=(-16.2, -23.5, 8.5), target=(0.8, -2.2, 1.8), lens=24.0)
        p_ha = os.path.join(tmpdir, "hale.png")
        sc.render.filepath = p_ha
        bpy.ops.render.render(write_still=True)
        img_ha = read_image_u8(p_ha)

    comp_img = np.zeros((900, 1600, 3), dtype=np.uint8)
    comp_img[:, :800] = img_kh
    comp_img[:, 800:] = img_ha
    comp_img[:, 798:802] = (96, 178, 224)
    comp_img[:44, :798] = (24, 16, 14)
    comp_img[:44, 802:] = (14, 20, 28)
    comp_img[42:44, :798] = (224, 118, 56)
    comp_img[42:44, 802:] = (96, 186, 238)
    draw_text(comp_img, "KHARIS CANYON CLIFF-CUT BASE (ARID RED SANDSTONE)", 14, 10, scale=2, color=(248, 234, 218))
    draw_text(comp_img, "WEALTH 0.25 | SAME 30 MODULES | SUN-BLEACHED STEEL & CANYON ROCK", 14, 30, scale=1, color=(224, 168, 122))
    draw_text(comp_img, "HALE GLACIAL ICE-CAVE BUNKER (ARCTIC SNOW & ICE)", 816, 10, scale=2, color=(232, 244, 255))
    draw_text(comp_img, "WEALTH 0.40 | SAME 30 MODULES | FROSTED SLATE + WARM INTERIOR GLOW", 816, 30, scale=1, color=(146, 204, 242))

    p6 = os.path.join(out_dir, "mine_6_biome_variants_compare.jpg")
    save_rgb_jpeg(p6, comp_img)
    print(f"[preview_mine] Saved {p6} in {time.time() - t0:.1f}s")
    return stats_kh, stats_ha


# ---------------------------------------------------------------------------
# Main Pipeline Entrypoint
# ---------------------------------------------------------------------------
def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    argv = sys.argv
    extra = argv[argv.index("--") + 1:] if "--" in argv else []
    only_renders = "--only-renders" in extra
    only_exports = "--only-exports" in extra
    only_render2 = "--only-render2" in extra

    t_all = time.time()
    print("=" * 78)
    print("SpaceGame — AAA High-Poly Subterranean Mine & Cliff-Embedded Kit (`cliff_mine`)")
    print("=" * 78)

    if only_render2:
        clear_scene()
        sc = bpy.context.scene
        cache = comp.MineComponentCache(base_biome="cinder")
        _, _ = comp.compose_mine_location(sc, cache, "cinder_deepcore", include_backdrop=True)
        ext_lights = bpy.data.collections.new("ExtLights_Cinder")
        sc.collection.children.link(ext_lights)
        setup_exterior_lighting(sc, ext_lights, "cinder")
        int_lights = bpy.data.collections.new("IntLights_Cinder")
        sc.collection.children.link(int_lights)
        add_subterranean_lights(int_lights, "cinder")
        configure_render(sc, width=1600, height=900, samples=56, exposure=0.05)
        cam2 = set_camera(sc, eye=(-16.8, -23.5, 8.6), target=(1.2, -2.8, 1.4), lens=27.0)
        sc.render.filepath = os.path.join(OUT_DIR, "mine_2_cinder_cliff_exterior.jpg")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam2)
        print(f"[preview_mine] Re-rendered mine_2_cinder_cliff_exterior.jpg in {time.time() - t_all:.1f}s")
        return

    # 1. Export all 30 visual GLBs + 30 collision GLBs + mine_components.json
    if not only_renders:
        mc.export_all_components(out_dir=OUT_DIR, biome="cinder")
    if only_exports:
        return

    # 2. Build shared in-memory ComponentCache once for all 6 GPU renders
    clear_scene()
    cache = comp.MineComponentCache(base_biome="cinder")
    for pname in mc.MINE_COMPONENTS.keys():
        cache.get_mesh(pname)

    # 3. Render all 6 high-res 1600x900 Cycles showcases (48 samples + adaptive sampling + OIDN)
    render_component_catalogue(cache, os.path.join(OUT_DIR, "mine_1_component_catalogue.jpg"), samples=24)
    stats_cinder = render_cinder_hero_suite(cache, OUT_DIR, samples_ext=48, samples_int=48)
    stats_kharis, stats_hale = render_biome_variants_compare(cache, OUT_DIR, samples=48)

    # 4. Write mines_manifest.json summarizing all 3 composed planet locations
    manifest = {
        "kit": "cliff_mine",
        "elapsed_s": round(time.time() - t_all, 2),
        "locations": {
            "cinder_deepcore": stats_cinder,
            "kharis_canyon": stats_kharis,
            "hale_glacier": stats_hale,
        },
        "renders": [
            "mine_1_component_catalogue.jpg",
            "mine_2_cinder_cliff_exterior.jpg",
            "mine_3_tunnel_walkthrough.jpg",
            "mine_4_cavern_hall_interior.jpg",
            "mine_5_control_room_and_vein.jpg",
            "mine_6_biome_variants_compare.jpg",
        ],
    }
    mpath = os.path.join(OUT_DIR, "mines_manifest.json")
    with open(mpath, "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"[preview_mine] ALL DONE in {manifest['elapsed_s']:.1f}s -> {OUT_DIR}")


if __name__ == "__main__":
    main()

"""Builds, exports, and renders the AAA High-Poly Military & Fortified Outpost Kit (`military_bunker`).

Usage (ALWAYS run on AWS worker via Tools/cloud_blender.py — NEVER local Mac Blender!):
    python3 Tools/cloud_blender.py blender Tools/blender/loc_kit/preview_military.py \
      --sync-in SourceAssets/pbr_library \
      --sync-out SourceAssets/generated/loc_kit/military_modular

Outputs into SourceAssets/generated/loc_kit/military_modular/:
  - 30 visual GLBs (<name>.glb) + 30 collision GLBs (<name>_c.glb)
  - military_components.json (sockets, bounds, tri counts, materials, portal clearances)
  - military_outposts_manifest.json (instance counts & tri counts for all 3 planetary outposts)
  - 6 crisp 1600x900 Cycles renders:
      1. mil_1_component_catalogue.jpg
      2. mil_2_vesper_firebase_hero.jpg
      3. mil_3_perimeter_gate_eyelevel.jpg
      4. mil_4_tactical_ops_interior.jpg
      5. mil_5_armory_and_watchtower.jpg
      6. mil_6_biome_variants_compare.jpg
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

from loc_kit import military_components as mc  # noqa: E402
from loc_kit import military_composer as comp  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import clear_scene  # noqa: E402

OUT_DIR = mc.MIL_OUT_DIR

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
    "1_bunker_exterior":   (228, 152, 46),
    "2_turrets_starport":  (234, 98,  52),
    "3_bunker_interiors":  (68,  192, 232),
    "4_battlefield_props": (132, 198, 92),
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
    img = bpy.data.images.new("_tmp_mil_jpg", width=w, height=h, alpha=False)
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
    scene.cycles.adaptive_threshold = 0.025
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 93
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 28.0) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("MilCam")
    cam_data.lens = lens
    cam_data.clip_start = 0.08
    cam_data.clip_end = 2500.0
    cam_obj = bpy.data.objects.new("MilCam", cam_data)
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
    world = bpy.data.worlds.new("MilWorld")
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


def setup_exterior_lighting(scene: bpy.types.Scene, col: bpy.types.Collection, biome: str) -> None:
    """Planet-native atmospheric sky, grazing key sun & tactical perimeter floodlights."""
    if biome == "vesper":
        # Golden/Blue-Hour Arctic Firebase: deep polar twilight sky + warm grazing low polar sun!
        set_gradient_world(
            scene,
            horizon_col=(0.76, 0.44, 0.24),
            zenith_col=(0.03, 0.08, 0.24),
            ground_col=(0.14, 0.20, 0.30),
            strength=0.62,
        )
        sun = add_light(col, "VesperSun", "SUN", (0, 0, 35), energy=4.4, color=(1.0, 0.72, 0.42), angle_deg=1.6)
        aim_light(sun, (28.0, 18.0, 5.5))
        # Practical checkpoint gantry & perimeter tripod searchlights!
        sp_gate = add_light(col, "GateGantryFlood", "SPOT", (0.0, -10.8, 4.1), energy=4800.0, color=(1.0, 0.80, 0.48), size=0.35, spot_deg=92.0, spot_blend=0.45)
        aim_light(sp_gate, (0.0, -15.5, 0.0))
        sp_air = add_light(col, "AirlockAmberSpill", "SPOT", (0.0, -1.6, 3.1), energy=4200.0, color=(1.0, 0.56, 0.14), size=0.35, spot_deg=85.0, spot_blend=0.45)
        aim_light(sp_air, (0.0, -6.5, 0.0))
        sp_pad = add_light(col, "PadFlood", "SPOT", (-4.2, -17.5, 3.5), energy=4200.0, color=(1.0, 0.84, 0.58), size=0.30, spot_deg=85.0, spot_blend=0.45)
        aim_light(sp_pad, (-11.0, -17.5, 0.0))
        add_light(col, "YardSpotL", "POINT", (-4.2, -4.6, 3.4), energy=1800.0, color=(1.0, 0.76, 0.44), size=0.25)
        add_light(col, "YardSpotR", "POINT", (+4.8, -5.2, 3.4), energy=1800.0, color=(1.0, 0.76, 0.44), size=0.25)
        add_light(col, "WatchtowerGlow", "POINT", (0.0, 0.2, 5.88), energy=420.0, color=(1.0, 0.58, 0.16), size=0.06)

    elif biome == "kharis":
        # Sun-Baked Kharis Desert Forward Base: crisp desert sunlight & deep cobalt desert sky!
        set_gradient_world(
            scene,
            horizon_col=(0.86, 0.58, 0.34),
            zenith_col=(0.14, 0.32, 0.62),
            ground_col=(0.44, 0.26, 0.14),
            strength=0.76,
        )
        sun = add_light(col, "KharisSun", "SUN", (0, 0, 35), energy=5.4, color=(1.0, 0.86, 0.66), angle_deg=1.3)
        aim_light(sun, (22.0, 14.0, 9.5))
        add_light(col, "KharisPortalAmber", "POINT", (0.0, 0.6, 2.8), energy=1600.0, color=(1.0, 0.60, 0.18), size=0.25)

    elif biome == "cinder":
        # Citadel Ash Volcanic Garrison: dark basalt smog twilight + blazing amber beacons & lava glow!
        set_gradient_world(
            scene,
            horizon_col=(0.48, 0.16, 0.06),
            zenith_col=(0.04, 0.05, 0.08),
            ground_col=(0.24, 0.06, 0.02),
            strength=0.82,
        )
        sun = add_light(col, "CinderSun", "SUN", (0, 0, 35), energy=3.8, color=(1.0, 0.62, 0.32), angle_deg=2.4)
        aim_light(sun, (-24.0, 18.0, 6.0))
        # Fiery volcanic lava chasm bounce + piercing amber fortress searchlights!
        add_light(col, "LavaBounce1", "AREA", (-12.0, -26.0, -1.0), energy=14000.0, color=(1.0, 0.28, 0.04), rot_deg=(180, 0, 0), size=16.0)
        sp_c1 = add_light(col, "CinderSpotL", "SPOT", (-3.2, -4.4, 3.5), energy=4800.0, color=(1.0, 0.60, 0.16), size=0.3, spot_deg=78.0, spot_blend=0.45)
        aim_light(sp_c1, (-8.5, -14.0, 0.0))
        sp_c2 = add_light(col, "CinderSpotR", "SPOT", (+6.2, -4.6, 3.5), energy=4800.0, color=(1.0, 0.60, 0.16), size=0.3, spot_deg=78.0, spot_blend=0.45)
        aim_light(sp_c2, (+8.0, -14.0, 0.0))
        add_light(col, "CinderPortal", "POINT", (0.0, -0.4, 2.8), energy=2200.0, color=(1.0, 0.46, 0.10), size=0.45)
        add_light(col, "CinderWatch", "POINT", (0.0, -0.4, 5.2), energy=950.0, color=(1.0, 0.48, 0.10), size=0.45)


def add_bunker_interior_lights(col: bpy.types.Collection, biome: str = "vesper") -> None:
    """Practical Cycles lighting inside Bastion 7's 2-level navigable modular bunker interiors."""
    b = mc.MIL_BIOMES[biome]
    warm = b["warm_color"]
    amber = b["amber_color"]
    cyan = b["cyan_color"]

    # 1. Entry Airlock Vestibule (0, 0, 0..3.6)
    add_light(col, "VestibuleCeil", "AREA", (0.0, 0.0, 3.15), energy=420.0, color=amber, size=1.4)

    # 2. Tactical Command & Operations Center (X in [-6, +6], Y in [+2, +10], Z in [0, 3.6])
    # Warm-industrial overhead ceiling strip lamps (dimmer near center so Cyan Holo-Table pops dramatically!)
    for ix, cx in enumerate((-4.0, 0.0, +4.0)):
        for iy, cy in enumerate((4.0, 8.0)):
            e = 260.0 if (cx == 0.0 and cy == 4.0) else 380.0
            add_light(col, f"OpsCeil_{ix}_{iy}", "AREA", (cx, cy, 3.14), energy=e, color=warm, size=1.55)
    # Hero 3D Tactical Holo-Table vibrant cyan upward/radial glow!
    add_light(col, "HoloCoreGlow", "POINT", (0.0, 5.85, 1.48), energy=540.0, color=cyan, size=0.52)
    add_light(col, "HoloTrimGlow", "POINT", (0.0, 5.85, 0.45), energy=140.0, color=cyan, size=0.45)
    # Comms Console Bank monitor bounce lights (subtle cyan/amber screen wash on chairs & desk!)
    add_light(col, "CommsGlowW", "AREA", (-2.15, 8.35, 1.55), energy=160.0, color=cyan, rot_deg=(75, 0, 0), size=1.6)
    add_light(col, "CommsGlowE", "AREA", (+2.15, 8.35, 1.55), energy=160.0, color=amber, rot_deg=(75, 0, 0), size=1.6)
    # Ops West Armory rack accent light
    add_light(col, "OpsArmoryStrip", "POINT", (-4.85, 5.60, 2.25), energy=220.0, color=warm, size=0.35)

    # 3. East Wing — Lower Armory, Barracks & Armored Stairwell Shaft (X in [+6, +14], Y in [+2, +10])
    add_light(col, "EastWingEntry", "AREA", (8.0, 4.0, 3.14), energy=460.0, color=amber, size=1.5)
    add_light(col, "BarracksLamp", "AREA", (12.0, 4.0, 3.14), energy=360.0, color=warm, size=1.5)
    # Warm amber lights climbing up the Armored Stairwell Shaft (8.0, 8.0, Z = 1.6 & 4.8)!
    add_light(col, "StairLowerGlow", "POINT", (8.8, 8.0, 2.15), energy=540.0, color=amber, size=0.38)
    add_light(col, "StairUpperGlow", "POINT", (7.4, 8.0, 5.85), energy=520.0, color=amber, size=0.42)

    # 4. Elevated 2nd-Floor Armory & Pillbox Watchtower Overlook (X in [-2, +6], Y in [+2, +10], Z in [3.6, 7.2])
    add_light(col, "UpperCeilNW", "AREA", (0.0, 8.0, 6.72), energy=380.0, color=warm, size=1.5)
    add_light(col, "UpperCeilNE", "AREA", (4.0, 8.0, 6.72), energy=420.0, color=warm, size=1.5)
    add_light(col, "UpperCeilSW", "AREA", (0.0, 4.0, 6.72), energy=320.0, color=warm, size=1.4)
    add_light(col, "UpperCeilSE", "AREA", (4.0, 4.0, 6.72), energy=280.0, color=warm, size=1.4)
    # Dedicated warm-amber weapon-rack accent spotlight grazing the Upper Armory Rack (5.30, 4.20, 3.6)!
    sp_arm = add_light(col, "UpperArmorySpot", "SPOT", (3.85, 4.20, 6.25), energy=920.0, color=warm, size=0.25, spot_deg=76.0, spot_blend=0.45)
    aim_light(sp_arm, (5.30, 4.20, 5.10))
    # Subtle red/amber battle-status sconce right above the South Pillbox Firing Embrasure!
    add_light(col, "EmbrasureSconce", "POINT", (4.0, 2.65, 5.80), energy=220.0, color=amber, size=0.25)
    # Watchtower Cupola interior cyan console wash
    add_light(col, "CupolaConsole", "POINT", (0.0, -1.2, 4.95), energy=220.0, color=cyan, size=0.35)


# ---------------------------------------------------------------------------
# Render 1: 1600x900 Labeled Studio Component Catalogue (All 30 High-Poly Parts!)
# ---------------------------------------------------------------------------
def render_component_catalogue(
    cache: comp.MilComponentCache,
    out_path: str,
    samples: int = 24,
) -> None:
    print("[preview_military] Rendering Render 1: 30-part High-Poly Component Catalogue...", flush=True)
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
    canvas[:header_h, :] = (12, 15, 20)
    canvas[header_h - 2:header_h, :] = (228, 152, 46)
    total_tris = sum(cache.tris.values())
    draw_text(canvas, "MILITARY_BUNKER KIT - 30 HIGH-POLY NANITE TIER-1 COMPONENTS (4.0M X 3.6M GRID)", 16, 12, scale=2, color=(244, 246, 250))
    draw_text(canvas, f"TOTAL: {total_tris:,} TRIS  |  BRUTALIST CONCRETE + AA TURRETS + RADAR + SCI-FI PAD + NAVIGABLE INTERIORS", 16, 36, scale=1, color=(178, 190, 204))

    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    configure_render(sc, width=thumb_w, height=thumb_h, samples=samples, exposure=0.18)
    set_gradient_world(sc, (0.09, 0.11, 0.15), (0.14, 0.17, 0.22), (0.05, 0.06, 0.08), strength=0.92)

    lcol = bpy.data.collections.new("StudioLights")
    sc.collection.children.link(lcol)
    k1 = add_light(lcol, "Key", "AREA", (12, -14, 14), energy=3600.0, color=(1.0, 0.94, 0.86), size=6.0)
    k2 = add_light(lcol, "Fill", "AREA", (-14, -8, 9), energy=1600.0, color=(0.76, 0.88, 1.0), size=7.0)
    k3 = add_light(lcol, "Rim", "AREA", (0, 14, 11), energy=2200.0, color=(1.0, 0.78, 0.52), size=5.0)

    part_names = list(mc.MIL_COMPONENTS.keys())
    with tempfile.TemporaryDirectory() as tmpdir:
        for idx, pname in enumerate(part_names):
            r = idx // cols
            c = idx % cols
            obj_col = bpy.data.collections.new(f"Cat_{pname}")
            sc.collection.children.link(obj_col)
            obj = cache.place(obj_col, pname, (0.0, 0.0, 0.0), biome="vesper")

            meta = cache.meta[pname]
            bmin = Vector(meta["bounds_min"])
            bmax = Vector(meta["bounds_max"])
            # For components with deep -4m burial skirts, frame cleanly around the visible upper structure!
            if bmin.z < -2.2 and pname != "mil_foundation_revetment_4m":
                bmin = Vector((bmin.x, bmin.y, max(bmin.z, -1.2)))
            center = (bmin + bmax) * 0.5
            extent = bmax - bmin
            radius = max(0.75, extent.length * 0.54)

            if pname == "mil_starport_pad_12m":
                cam_dir = Vector((0.62, -0.95, 1.15)).normalized()
            elif pname == "mil_int_ribbed_ceiling_4m":
                cam_dir = Vector((0.78, -1.05, -0.45)).normalized()
            elif pname in ("mil_int_floor_armored_4m", "mil_bunker_roof_armored_4m", "mil_int_tactical_holo_table"):
                cam_dir = Vector((0.78, -1.05, 0.88)).normalized()
            else:
                cam_dir = Vector((0.82, -1.18, 0.52)).normalized()

            dist = radius * (2.28 if pname in ("mil_radar_array_tower", "mil_spotlight_tripod_tower", "mil_perimeter_sensor_pylon") else 2.02)
            eye = center + cam_dir * dist
            cam_obj = set_camera(sc, eye, center, lens=36.0)

            k1.location = center + Vector((1.8, -2.0, 2.2)) * radius
            aim_light(k1, center)
            k1.data.energy = 115.0 * (radius ** 2)
            k2.location = center + Vector((-2.2, -1.2, 1.4)) * radius
            aim_light(k2, center)
            k2.data.energy = 55.0 * (radius ** 2)
            k3.location = center + Vector((0.0, 2.2, 1.8)) * radius
            aim_light(k3, center)
            k3.data.energy = 72.0 * (radius ** 2)

            tmp_png = os.path.join(tmpdir, f"thumb_{idx:02d}.png")
            sc.render.image_settings.file_format = "PNG"
            sc.render.filepath = tmp_png
            bpy.ops.render.render(write_still=True)
            thumb = read_image_u8(tmp_png)

            x0 = pad + c * (cell_w + pad)
            y0 = header_h + pad + r * (cell_h + pad)
            canvas[y0:y0 + thumb_h, x0:x0 + thumb_w] = thumb
            canvas[y0 + thumb_h:y0 + cell_h, x0:x0 + cell_w] = (24, 27, 33)
            cat_col = CAT_COLORS.get(meta["category"], (228, 152, 46))
            canvas[y0 + thumb_h:y0 + thumb_h + 3, x0:x0 + cell_w] = cat_col

            short_name = pname.replace("mil_", "")
            tris_k = f"{meta['tris'] / 1000.0:.1f}K" if meta["tris"] >= 1000 else str(meta["tris"])
            draw_text(canvas, short_name[:22], x0 + 5, y0 + thumb_h + 6, scale=1, color=(236, 240, 246))
            draw_text(canvas, f"{tris_k} TRIS", x0 + cell_w - 64, y0 + thumb_h + 15, scale=1, color=cat_col)

            bpy.data.objects.remove(obj)
            bpy.data.collections.remove(obj_col)
            bpy.data.objects.remove(cam_obj)

    save_rgb_jpeg(out_path, canvas)
    print(f"[preview_military] Saved {out_path} in {time.time() - t0:.1f}s", flush=True)


# ---------------------------------------------------------------------------
# Renders 2, 3, 4, 5: Bastion 7 (Vesper Arctic Firebase) Exterior + Navigable Interiors
# ---------------------------------------------------------------------------
def render_vesper_hero_suite(
    cache: comp.MilComponentCache,
    out_dir: str,
    samples_ext: int = 56,
    samples_int: int = 64,
    shots: set[int] | None = None,
) -> dict[str, Any]:
    """Builds Bastion 7 (Vesper Arctic Firebase) ONCE and renders selected shots from {2, 3, 4, 5}!"""
    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    _, stats = comp.compose_military_location(sc, cache, "bastion7_vesper", include_terrain=True)
    if shots is not None and not ({2, 3, 4, 5} & shots):
        return stats

    ext_lights = bpy.data.collections.new("ExtLights_Vesper")
    sc.collection.children.link(ext_lights)
    setup_exterior_lighting(sc, ext_lights, "vesper")

    int_lights = bpy.data.collections.new("IntLights_Vesper")
    sc.collection.children.link(int_lights)
    add_bunker_interior_lights(int_lights, "vesper")

    # --- RENDER 2: Golden/Blue-Hour Hero Vista of Bastion 7 (Vesper Arctic Firebase) ---
    if shots is None or 2 in shots:
        print("[preview_military] Rendering Render 2: Bastion 7 (Vesper Arctic Firebase) Hero Vista...", flush=True)
        t0 = time.time()
        configure_render(sc, width=1600, height=900, samples=samples_ext, exposure=-0.20)
        cam2 = set_camera(sc, eye=(-23.8, -34.5, 9.6), target=(-1.0, -2.5, 4.0), lens=27.0)
        sc.render.filepath = os.path.join(out_dir, "mil_2_vesper_firebase_hero.jpg")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam2)
        print(f"[preview_military] Saved mil_2_vesper_firebase_hero.jpg in {time.time() - t0:.1f}s", flush=True)

    # --- RENDER 3: Eye-Level Player Approach Through Checkpoint Gate -> Open Bunker Blast Airlock! ---
    if shots is None or 3 in shots:
        print("[preview_military] Rendering Render 3: Eye-Level Perimeter Gate & Blast Airlock...", flush=True)
        t0 = time.time()
        configure_render(sc, width=1600, height=900, samples=samples_ext, exposure=-0.10)
        cam3 = set_camera(sc, eye=(-0.65, -17.8, 1.76), target=(0.18, -1.6, 2.45), lens=21.5)
        sc.render.filepath = os.path.join(out_dir, "mil_3_perimeter_gate_eyelevel.jpg")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam3)
        print(f"[preview_military] Saved mil_3_perimeter_gate_eyelevel.jpg in {time.time() - t0:.1f}s", flush=True)

    # --- RENDER 4: Inside Navigable Tactical Command & Operations Center ---
    if shots is None or 4 in shots:
        print("[preview_military] Rendering Render 4: Tactical Command & Operations Center Interior...", flush=True)
        t0 = time.time()
        configure_render(sc, width=1600, height=900, samples=samples_int, exposure=0.10)
        cam4 = set_camera(sc, eye=(-3.65, 3.35, 1.82), target=(1.65, 6.40, 1.24), lens=20.5)
        sc.render.filepath = os.path.join(out_dir, "mil_4_tactical_ops_interior.jpg")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam4)
        print(f"[preview_military] Saved mil_4_tactical_ops_interior.jpg in {time.time() - t0:.1f}s", flush=True)

    # --- RENDER 5: Armory / Watchtower Pillbox Overlook (Weapon Racks + Stairwell + Firing Embrasure Vista!) ---
    if shots is None or 5 in shots:
        print("[preview_military] Rendering Render 5: Armory & Watchtower Pillbox Overlook...", flush=True)
        t0 = time.time()
        configure_render(sc, width=1600, height=900, samples=samples_int, exposure=0.12)
        cam5 = set_camera(sc, eye=(-0.25, 7.15, 5.20), target=(4.55, 3.70, 4.92), lens=20.0)
        sc.render.filepath = os.path.join(out_dir, "mil_5_armory_and_watchtower.jpg")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam5)
        print(f"[preview_military] Saved mil_5_armory_and_watchtower.jpg in {time.time() - t0:.1f}s", flush=True)

    return stats


# ---------------------------------------------------------------------------
# Render 6: 1600x900 Split Biome Comparison (Kharis Desert vs Cinder Volcanic)
# ---------------------------------------------------------------------------
def render_biome_variants_compare(
    cache: comp.MilComponentCache,
    out_dir: str,
    samples: int = 56,
) -> tuple[dict[str, Any], dict[str, Any]]:
    print("[preview_military] Rendering Render 6: Kharis Desert vs Cinder Volcanic Comparison...", flush=True)
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmpdir:
        # Left Panel: Outpost Redline — Kharis Desert Forward Base (Arid Dust/Sand, Wealth 0.40)
        sc = bpy.context.scene
        clear_scene_keep_cache(sc)
        _, stats_kh = comp.compose_military_location(sc, cache, "redline_kharis", include_terrain=True)
        lcol_kh = bpy.data.collections.new("Lights_Kharis")
        sc.collection.children.link(lcol_kh)
        setup_exterior_lighting(sc, lcol_kh, "kharis")
        configure_render(sc, width=800, height=900, samples=samples, exposure=-0.32)
        sc.render.image_settings.file_format = "PNG"
        set_camera(sc, eye=(-18.5, -28.5, 9.6), target=(1.5, -2.5, 3.2), lens=23.0)
        p_kh = os.path.join(tmpdir, "kharis.png")
        sc.render.filepath = p_kh
        bpy.ops.render.render(write_still=True)
        img_kh = read_image_u8(p_kh)

        # Right Panel: Citadel Ash — Cinder Volcanic Garrison (Volcanic Soot/Ash, Wealth 0.35)
        sc = bpy.context.scene
        clear_scene_keep_cache(sc)
        _, stats_ci = comp.compose_military_location(sc, cache, "citadel_cinder", include_terrain=True)
        lcol_ci = bpy.data.collections.new("Lights_Cinder")
        sc.collection.children.link(lcol_ci)
        setup_exterior_lighting(sc, lcol_ci, "cinder")
        configure_render(sc, width=800, height=900, samples=samples, exposure=0.38)
        sc.render.image_settings.file_format = "PNG"
        set_camera(sc, eye=(-21.5, -29.0, 10.6), target=(0.8, -2.5, 3.2), lens=23.0)
        p_ci = os.path.join(tmpdir, "cinder.png")
        sc.render.filepath = p_ci
        bpy.ops.render.render(write_still=True)
        img_ci = read_image_u8(p_ci)

    comp_img = np.zeros((900, 1600, 3), dtype=np.uint8)
    comp_img[:, :800] = img_kh
    comp_img[:, 800:] = img_ci
    comp_img[:, 798:802] = (228, 152, 46)
    comp_img[:44, :798] = (24, 18, 14)
    comp_img[:44, 802:] = (20, 14, 14)
    comp_img[42:44, :798] = (232, 168, 72)
    comp_img[42:44, 802:] = (238, 92, 36)
    draw_text(comp_img, "OUTPOST REDLINE - KHARIS DESERT FORWARD BASE", 14, 10, scale=2, color=(248, 236, 218))
    draw_text(comp_img, "ARID DUST/SAND | WEALTH 0.40 | EXACT SAME 30 MODULES | SUN-BLEACHED ARMOR", 14, 30, scale=1, color=(226, 184, 126))
    draw_text(comp_img, "CITADEL ASH - CINDER VOLCANIC GARRISON", 816, 10, scale=2, color=(248, 228, 218))
    draw_text(comp_img, "VOLCANIC SOOT/ASH | WEALTH 0.35 | EXACT SAME 30 MODULES | BASALT + AMBER BEACONS", 816, 30, scale=1, color=(238, 142, 92))

    p6 = os.path.join(out_dir, "mil_6_biome_variants_compare.jpg")
    save_rgb_jpeg(p6, comp_img)
    print(f"[preview_military] Saved {p6} in {time.time() - t0:.1f}s", flush=True)
    return stats_kh, stats_ci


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
    print("SpaceGame — AAA High-Poly Military & Fortified Outpost Kit (`military_bunker`)", flush=True)
    print("=" * 80, flush=True)

    # 1. Export all 30 visual GLBs + 30 collision GLBs + military_components.json
    if not only_renders:
        mc.export_all_components(out_dir=OUT_DIR, biome="vesper")
    if only_exports:
        return

    # 2. Build shared in-memory ComponentCache once for all 6 Cycles renders
    clear_scene()
    cache = comp.MilComponentCache(base_biome="vesper")
    for pname in mc.MIL_COMPONENTS.keys():
        cache.get_mesh(pname)

    # 3. Render selected (or all 6) high-res 1600x900 Cycles showcases
    if shots is None or 1 in shots:
        render_component_catalogue(cache, os.path.join(OUT_DIR, "mil_1_component_catalogue.jpg"), samples=18)
    stats_vesper = render_vesper_hero_suite(cache, OUT_DIR, samples_ext=36, samples_int=44, shots=shots)
    if shots is None or 6 in shots:
        stats_kharis, stats_cinder = render_biome_variants_compare(cache, OUT_DIR, samples=36)
    else:
        sc = bpy.context.scene
        clear_scene_keep_cache(sc)
        _, stats_kharis = comp.compose_military_location(sc, cache, "redline_kharis", include_terrain=False)
        clear_scene_keep_cache(sc)
        _, stats_cinder = comp.compose_military_location(sc, cache, "citadel_cinder", include_terrain=False)

    # 4. Write military_outposts_manifest.json summarizing all 3 composed planet outposts
    manifest = {
        "kit": "military_bunker",
        "elapsed_s": round(time.time() - t_all, 2),
        "locations": {
            "bastion7_vesper": stats_vesper,
            "redline_kharis": stats_kharis,
            "citadel_cinder": stats_cinder,
        },
        "renders": [
            "mil_1_component_catalogue.jpg",
            "mil_2_vesper_firebase_hero.jpg",
            "mil_3_perimeter_gate_eyelevel.jpg",
            "mil_4_tactical_ops_interior.jpg",
            "mil_5_armory_and_watchtower.jpg",
            "mil_6_biome_variants_compare.jpg",
        ],
    }
    mpath = os.path.join(OUT_DIR, "military_outposts_manifest.json")
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[preview_military] ALL DONE in {manifest['elapsed_s']:.1f}s -> {OUT_DIR}", flush=True)


if __name__ == "__main__":
    main()

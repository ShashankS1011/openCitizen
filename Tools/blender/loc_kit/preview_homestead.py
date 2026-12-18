"""AWS Cloud Cycles Export & 6-Shot Beauty Render Driver for `coastal_homestead`.

Run on AWS Cloud Worker (NEVER run local Blender on Mac!):
    python3 Tools/cloud_blender.py blender Tools/blender/loc_kit/preview_homestead.py \
      --sync-in SourceAssets/pbr_library \
      --sync-out SourceAssets/generated/loc_kit/homestead_modular

Outputs in SourceAssets/generated/loc_kit/homestead_modular/:
  - 30 high-poly Tier-1 visual GLBs (<name>.glb) + 30 collision GLBs (<name>_c.glb)
  - homestead_components.json (validated manifest with bounds, sockets, tri counts)
  - homestead_summary.json (settlement instancing & render timing telemetry)
  - 6 high-res 1600x900 Cycles beauty JPEGs:
      1. hs_1_component_catalogue.jpg         (labeled 6x5 studio grid of all 30 high-poly parts)
      2. hs_2_pelagos_stilt_village.jpg       (Pelagos Tidewatch Stilt-Village over sunlit ocean)
      3. hs_3_arden_farmstead_hero.jpg        (Arden Greenhollow Farmstead & twin greenhouses)
      4. hs_4_navigable_homestead_interior.jpg (walkable Coastal Tavern / Homestead interior)
      5. hs_5_navigable_greenhouse_interior.jpg (walkable Hydroponic Greenhouse aisle)
      6. hs_6_vesper_snow_lodge.jpg           (Vesper Timberline Snow Lodge in alpine twilight)
"""

from __future__ import annotations

import json
import math
import os
import sys
import tempfile
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
_PROJECT_ROOT = os.path.dirname(os.path.dirname(_PARENT_DIR))
for _p in (_THIS_DIR, _PARENT_DIR, _PROJECT_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

from loc_kit.geom import clear_scene  # noqa: E402
from loc_kit.homestead_components import (  # noqa: E402
    HOMESTEAD_COMPONENTS,
    HOMESTEAD_OUT_DIR,
    HOMESTEAD_THEMES,
    HomesteadTheme,
    build_homestead_component,
    build_homestead_theme_materials,
    export_all_homestead_components,
)
from loc_kit.homestead_composer import (  # noqa: E402
    HomesteadPrototypeLibrary,
    compose_arden_greenhollow,
    compose_pelagos_tidewatch,
    compose_vesper_timberline,
)
from loc_kit.kit_contract import import_pbr_materials  # noqa: E402


# ==============================================================================================
# 1. Crisp 5x7 Pixel Font & Canvas Utilities (Zero External Dependencies)
# ==============================================================================================

FONT_5X7: Dict[str, Tuple[str, ...]] = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01111", "10000", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10001", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10011", "10101", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "11110", "10001", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "00000", "00100", "01000"),
    ":": ("00000", "00100", "00100", "00000", "00100", "00100", "00000"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def draw_text(img: np.ndarray, x: int, y: int, text: str, color: Tuple[float, float, float], scale: int = 1) -> None:
    h, w, _ = img.shape
    cx = x
    for ch in text.upper():
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == "1":
                    y0 = y + ry * scale
                    x0 = cx + rx * scale
                    y1 = min(h, y0 + scale)
                    x1 = min(w, x0 + scale)
                    if 0 <= y0 < h and 0 <= x0 < w:
                        img[y0:y1, x0:x1] = color
        cx += 6 * scale


def load_image_topdown_rgb(filepath: str) -> np.ndarray:
    img = bpy.data.images.load(filepath, check_existing=False)
    w, h = img.size[0], img.size[1]
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    arr = buf.reshape((h, w, 4))[:, :, :3]
    return arr[::-1, :, :].copy()


def save_canvas_jpeg(canvas_topdown_f32: np.ndarray, out_path: str, quality: int = 92) -> None:
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    h, w, _ = canvas_topdown_f32.shape
    scene = bpy.context.scene
    prev_fmt = scene.render.image_settings.file_format
    prev_q = scene.render.image_settings.quality
    prev_vt = scene.view_settings.view_transform
    prev_look = scene.view_settings.look
    prev_exp = scene.view_settings.exposure

    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = quality

    img = bpy.data.images.new("_hs_canvas_out", width=w, height=h, alpha=False)
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(canvas_topdown_f32[::-1, :, :], 0.0, 1.0)
    img.pixels.foreach_set(rgba.ravel())
    img.save_render(out_path, scene=scene)
    bpy.data.images.remove(img)

    scene.render.image_settings.file_format = prev_fmt
    scene.render.image_settings.quality = prev_q
    scene.view_settings.view_transform = prev_vt
    scene.view_settings.look = prev_look
    scene.view_settings.exposure = prev_exp


# ==============================================================================================
# 2. Cycles Render, Camera & Lighting Helpers
# ==============================================================================================

def configure_cycles(
    scene: bpy.types.Scene,
    *,
    samples: int = 64,
    width: int = 1600,
    height: int = 900,
    exposure: float = 0.0,
) -> None:
    pbr = import_pbr_materials()
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92
    for vt in ("AgX", "Filmic"):
        try:
            scene.view_settings.view_transform = vt
            break
        except Exception:
            pass
    for look in ("AgX - Medium High Contrast", "AgX - Base Contrast", "None"):
        try:
            scene.view_settings.look = look
            break
        except Exception:
            pass
    scene.view_settings.exposure = exposure


def create_camera(
    name: str,
    location: Tuple[float, float, float],
    target: Tuple[float, float, float],
    *,
    lens_mm: float = 30.0,
) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens_mm
    cam_data.clip_start = 0.08
    cam_data.clip_end = 900.0
    cam_obj = bpy.data.objects.new(name, cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector(location)
    cam_obj.rotation_euler = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_obj
    return cam_obj


def add_point_light(
    name: str,
    pos: Tuple[float, float, float],
    *,
    energy: float = 300.0,
    color: Tuple[float, float, float] = (1.0, 0.72, 0.34),
    radius: float = 0.20,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, type="POINT")
    ldata.energy = energy
    ldata.color = color
    ldata.shadow_soft_size = radius
    lobj = bpy.data.objects.new(name, ldata)
    bpy.context.scene.collection.objects.link(lobj)
    lobj.location = Vector(pos)
    return lobj


def add_area_light(
    name: str,
    pos: Tuple[float, float, float],
    target: Tuple[float, float, float],
    *,
    energy: float = 400.0,
    size: float = 2.0,
    color: Tuple[float, float, float] = (1.0, 0.90, 0.78),
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, type="AREA")
    ldata.energy = energy
    ldata.size = size
    ldata.color = color
    lobj = bpy.data.objects.new(name, ldata)
    bpy.context.scene.collection.objects.link(lobj)
    lobj.location = Vector(pos)
    lobj.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    return lobj


def setup_planet_world(scene: bpy.types.Scene, theme: HomesteadTheme) -> None:
    """Physical Nishita sky tuned per planet (golden coastal Pelagos, sunny Arden, blue-twilight Vesper)."""
    world = bpy.data.worlds.new(f"World_{theme.theme_id}")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = theme.sky_strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sky = nt.nodes.new("ShaderNodeTexSky")
    try:
        sky.sky_type = "NISHITA"
    except Exception:
        pass
    for attr, val in (
        ("sun_disc", True),
        ("sun_size", math.radians(0.90)),
        ("sun_intensity", theme.sun_intensity),
        ("sun_elevation", math.radians(theme.sun_elevation_deg)),
        ("sun_rotation", math.radians(theme.sun_azimuth_deg)),
        ("air_density", theme.sky_air),
        ("dust_density", theme.sky_dust),
        ("ozone_density", theme.sky_ozone),
    ):
        if hasattr(sky, attr):
            try:
                setattr(sky, attr, val)
            except Exception:
                pass
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])


def add_pelagos_practical_lights() -> None:
    warm = (1.0, 0.72, 0.34)
    amber = (1.0, 0.54, 0.16)
    teal = (0.20, 0.92, 0.90)

    # Pier lanterns, porch string-lights & waterfront beacons
    for i, (pos, e, col) in enumerate((
        ((-4.0, -10.5, 2.35), 240.0, amber),
        ((0.0, -10.5, 2.35), 240.0, amber),
        ((8.0, -6.5, 2.35), 220.0, amber),
        ((-8.0, -6.5, 2.35), 220.0, amber),
        ((0.0, 0.2, 2.45), 280.0, warm),     # Tavern veranda string-lights
        ((4.0, 0.2, 2.45), 260.0, warm),
        ((-16.0, -2.0, 1.2), 220.0, teal),   # Starport pad accent bounce
        ((-9.5, -13.5, 2.65), 260.0, teal),  # Ocean nav buoy glow
        ((14.5, -11.5, 2.65), 260.0, teal),
    )):
        add_point_light(f"pelagos_ext_{i}", pos, energy=e, color=col, radius=0.22)

    # Navigable Pelagos Tavern Interior practical lights (matching ceiling pendants, hearth stove, table lantern & bunks!)
    for i, (pos, e, col) in enumerate((
        ((-0.25, 4.35, 1.28), 160.0, warm),  # Tabletop coastal lantern
        ((-1.03, 9.00, 0.62), 220.0, amber), # Cast-iron glowing hearth firebox!
        ((0.0, 4.2, 2.68), 240.0, warm),     # SW hall ceiling pendant
        ((0.0, 7.8, 2.68), 240.0, warm),     # NW galley ceiling pendant
        ((3.8, 7.8, 2.68), 210.0, warm),     # NE bunk room ceiling pendant
        ((4.2, 4.2, 2.95), 220.0, warm),     # SE staircase warm wash
        ((4.0, 6.2, 5.80), 220.0, warm),     # 2nd-storey loft warm window spill!
    )):
        add_point_light(f"pelagos_int_{i}", pos, energy=e, color=col, radius=0.24)


def add_arden_practical_lights() -> None:
    warm = (1.0, 0.74, 0.36)
    amber = (1.0, 0.56, 0.18)
    grow = (1.0, 0.86, 0.96)

    # Homestead porch & interior warm window glow
    for i, (pos, e, col) in enumerate((
        ((-4.0, 0.2, 2.45), 240.0, warm),
        ((0.0, 0.2, 2.45), 240.0, warm),
        ((-4.0, 5.5, 2.55), 340.0, warm),
        ((0.0, 5.5, 2.55), 320.0, warm),
        ((0.0, 6.0, 5.80), 320.0, warm),
        ((-4.0, -6.4, 2.35), 200.0, amber),
        ((0.0, -6.4, 2.35), 200.0, amber),
    )):
        add_point_light(f"arden_hs_{i}", pos, energy=e, color=col, radius=0.25)

    # Full-spectrum hydroponic grow-light pools running down BOTH navigable greenhouses!
    for gh_x in (8.0, 14.0):
        bays = (-4.0, 0.0, 4.0, 8.0) if gh_x < 10.0 else (-2.0, 2.0, 6.0)
        for bi, by in enumerate(bays):
            add_point_light(f"gh_{int(gh_x)}_{bi}_top", (gh_x, by, 2.95), energy=260.0, color=grow, radius=0.45)
            add_point_light(f"gh_{int(gh_x)}_{bi}_mid", (gh_x, by, 1.35), energy=110.0, color=(0.95, 1.0, 0.92), radius=0.35)


def add_vesper_practical_lights() -> None:
    """Blazing cozy warm amber interior & porch lights contrasting sharply against blue alpine snow twilight!"""
    hearth = (1.0, 0.58, 0.18)
    warm = (1.0, 0.70, 0.28)
    grow = (1.0, 0.80, 0.92)
    teal = (0.24, 0.90, 1.0)

    for i, (pos, e, col) in enumerate((
        # Blazing hearth-lit Lodge ground & 2nd-storey windows
        ((-2.0, 5.2, 2.65), 720.0, hearth),
        ((2.0, 5.2, 2.65), 680.0, warm),
        ((2.0, 6.2, 6.20), 680.0, hearth),
        ((-2.0, 2.2, 2.40), 420.0, warm),    # Open lodge doorway warm spill onto snowy stairs!
        # Glowing veranda string-lights & porch lanterns
        ((-2.0, 0.2, 2.95), 420.0, warm),
        ((2.0, 0.2, 2.95), 420.0, warm),
        ((2.0, -2.4, 2.95), 360.0, hearth),
        ((-6.0, -4.4, 2.65), 340.0, hearth),
        # Side trail cabin warm glow
        ((-8.5, 6.5, 2.65), 480.0, hearth),
        # Heated Alpine Hydroponic Greenhouse warm pinkish-gold glow against blue snow!
        ((9.5, -2.0, 2.65), 460.0, grow),
        ((9.5, 2.0, 2.65), 460.0, grow),
        ((9.5, 6.0, 2.65), 460.0, grow),
        # Shuttle pad & snow nav beacons
        ((-13.0, -4.5, 1.4), 280.0, hearth),
        ((-6.5, -9.8, 3.8), 320.0, teal),
        ((13.5, -8.2, 3.8), 320.0, teal),
    )):
        add_point_light(f"vesper_pt_{i}", pos, energy=e, color=col, radius=0.28)


# ==============================================================================================
# 3. Shot 1: Labeled 6x5 Studio Catalogue of All 30 High-Poly Tier-1 Components
# ==============================================================================================

CATEGORY_COLORS: Dict[str, Tuple[float, float, float]] = {
    "Stilt Piers & Docks": (0.24, 0.72, 0.78),
    "Homestead Shell": (0.86, 0.56, 0.26),
    "Navigable Interior": (0.46, 0.80, 0.42),
    "Village & Farm Props": (0.84, 0.72, 0.28),
}


def render_shot_1_catalogue(out_path: str, samples: int = 24) -> None:
    """Renders all 30 high-poly Tier-1 parts in a crisp 6x5 studio grid (1600x900) with tri counts."""
    cols, rows = 6, 5
    header_h = 65
    tile_w = 1600 // cols          # 266 px
    tile_h = (900 - header_h) // rows  # 167 px
    canvas = np.zeros((900, 1600, 3), dtype=np.float32)
    canvas[:, :, :] = (0.065, 0.075, 0.085)

    # Header bar
    canvas[0:header_h, :, :] = (0.07, 0.085, 0.095)
    canvas[header_h - 2 : header_h, :, :] = (0.26, 0.74, 0.76)
    draw_text(canvas, 20, 12, "SPACEGAME  COASTAL HOMESTEAD & FARM KIT  -  30 HIGH-POLY NANITE MODULES", (0.94, 0.92, 0.86), scale=2)
    draw_text(canvas, 20, 40, "PELAGOS STILT-PIERS  |  ARDEN COLONIAL HOMESTEADS & HYDROPONIC GREENHOUSES  |  VESPER SNOW LODGE  |  ZERO HELIPAD H", (0.68, 0.74, 0.76), scale=1)

    comp_names = list(HOMESTEAD_COMPONENTS.keys())
    tmp_dir = tempfile.mkdtemp(prefix="hs_cat_")

    for idx, name in enumerate(comp_names[: cols * rows]):
        meta = HOMESTEAD_COMPONENTS[name]
        clear_scene()
        scene = bpy.context.scene
        configure_cycles(scene, samples=samples, width=tile_w, height=tile_h, exposure=0.18)

        world = bpy.data.worlds.new("StudioWorld")
        scene.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs["Color"].default_value = (0.14, 0.16, 0.18, 1.0)
            bg.inputs["Strength"].default_value = 0.85

        mats = build_homestead_theme_materials(HOMESTEAD_THEMES["pelagos_tidewatch"])
        obj, col_obj, _ = build_homestead_component(name, materials=mats, theme_id="pelagos_tidewatch")
        if col_obj:
            bpy.data.objects.remove(col_obj, do_unlink=True)

        obj.data.calc_loop_triangles()
        n_tris = len(obj.data.loop_triangles)
        coords = np.array([v.co[:] for v in obj.data.vertices], dtype=np.float32)
        bmin = coords.min(axis=0)
        bmax = coords.max(axis=0)
        center = 0.5 * (bmin + bmax)
        ext = bmax - bmin
        radius = max(float(np.linalg.norm(ext)) * 0.5, 0.5)

        # Clean studio matte backdrop floor just below object base
        bpy.ops.mesh.primitive_plane_add(size=radius * 8.0, location=(center[0], center[1], float(bmin[2]) - 0.02))
        plane = bpy.context.active_object
        pmat = bpy.data.materials.new("StudioFloor")
        pmat.use_nodes = True
        bsdf = pmat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (0.17, 0.19, 0.21, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.86
        plane.data.materials.append(pmat)

        d = radius * 2.55
        add_area_light("Key", (center[0] + d * 0.9, center[1] + d * 0.95, center[2] + d * 0.88), tuple(center), energy=260.0 * (radius ** 1.45), size=radius * 1.4, color=(1.0, 0.93, 0.82))
        add_area_light("Fill", (center[0] - d * 1.0, center[1] + d * 0.55, center[2] + d * 0.45), tuple(center), energy=105.0 * (radius ** 1.45), size=radius * 1.8, color=(0.74, 0.88, 1.0))
        add_area_light("Rim", (center[0] - d * 0.4, center[1] - d * 1.1, center[2] + d * 0.92), tuple(center), energy=130.0 * (radius ** 1.45), size=radius * 1.2, color=(1.0, 0.86, 0.72))

        cam_dist = radius * 2.72
        elev = math.radians(22.0 if ext[2] < ext[0] * 0.45 else 16.0)
        azim = math.radians(34.0)
        cam_pos = (
            float(center[0] + cam_dist * math.cos(elev) * math.sin(azim)),
            float(center[1] + cam_dist * math.cos(elev) * math.cos(azim)),
            float(center[2] + cam_dist * math.sin(elev)),
        )
        create_camera("CatCam", cam_pos, (float(center[0]), float(center[1]), float(center[2]) - radius * 0.04), lens_mm=38.0)

        tile_file = os.path.join(tmp_dir, f"tile_{idx:02d}.png")
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = tile_file
        bpy.ops.render.render(write_still=True)

        tile_rgb = load_image_topdown_rgb(tile_file)
        r_idx = idx // cols
        c_idx = idx % cols
        y0 = header_h + r_idx * tile_h
        x0 = c_idx * tile_w
        canvas[y0 : y0 + tile_h, x0 : x0 + tile_w, :] = tile_rgb[:tile_h, :tile_w, :]

        cat_col = CATEGORY_COLORS.get(meta["category"], (0.8, 0.6, 0.3))
        canvas[y0 : y0 + 3, x0 : x0 + tile_w, :] = cat_col
        canvas[y0 + tile_h - 28 : y0 + tile_h, x0 : x0 + tile_w, :] *= 0.24
        canvas[y0 : y0 + tile_h, x0 : x0 + 1, :] = (0.16, 0.18, 0.20)

        short_name = name.replace("hs_", "")
        draw_text(canvas, x0 + 6, y0 + tile_h - 23, short_name[:26], (0.96, 0.94, 0.90), scale=1)
        draw_text(canvas, x0 + 6, y0 + tile_h - 11, f"{n_tris / 1000.0:.1f}K TRIS  |  {meta['category'][:14]}", cat_col, scale=1)

    save_canvas_jpeg(canvas, out_path, quality=92)
    print(f"[preview_homestead] Saved Shot 1 catalogue -> {out_path}", flush=True)


# ==============================================================================================
# 4. Pelagos Shots (Shot 2: Ocean Stilt-Village Hero, Shot 4: Navigable Homestead/Tavern Interior)
# ==============================================================================================

def render_pelagos_shots(
    out_dir: str,
    wanted: Sequence[str],
    *,
    samples_ext: int = 56,
    samples_int: int = 72,
) -> Dict[str, Any]:
    clear_scene()
    scene = bpy.context.scene
    theme = HOMESTEAD_THEMES["pelagos_tidewatch"]
    setup_planet_world(scene, theme)

    lib = HomesteadPrototypeLibrary("pelagos_tidewatch")
    info = compose_pelagos_tidewatch(lib)
    add_pelagos_practical_lights()

    # Shot 2: Hero golden-hour vista of Pelagos Tidewatch Stilt-Village over sunlit ocean water with open horizon sky!
    if "shot2" in wanted:
        configure_cycles(scene, samples=samples_ext, width=1600, height=900, exposure=-1.65)
        create_camera(
            "CamPelagosHero",
            location=(-13.5, -26.5, 6.8),
            target=(-0.8, 1.5, 2.7),
            lens_mm=26.0,
        )
        p = os.path.join(out_dir, "hs_2_pelagos_stilt_village.jpg")
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        print(f"[preview_homestead] Saved Shot 2 Pelagos stilt-village -> {p}", flush=True)

    # Shot 4: Eye-level inside the navigable modular Coastal Tavern / Homestead Interior!
    if "shot4" in wanted:
        configure_cycles(scene, samples=samples_int, width=1600, height=900, exposure=0.10)
        create_camera(
            "CamHomesteadInterior",
            location=(-1.42, 2.72, 1.66),
            target=(2.15, 7.65, 1.46),
            lens_mm=20.0,
        )
        p = os.path.join(out_dir, "hs_4_navigable_homestead_interior.jpg")
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        print(f"[preview_homestead] Saved Shot 4 navigable homestead interior -> {p}", flush=True)

    return info


# ==============================================================================================
# 5. Arden Shots (Shot 3: Arden Farmstead Hero, Shot 5: Navigable Hydroponic Greenhouse Interior)
# ==============================================================================================

def render_arden_shots(
    out_dir: str,
    wanted: Sequence[str],
    *,
    samples_ext: int = 56,
    samples_int: int = 72,
) -> Dict[str, Any]:
    clear_scene()
    scene = bpy.context.scene
    theme = HOMESTEAD_THEMES["arden_greenhollow"]
    setup_planet_world(scene, theme)

    lib = HomesteadPrototypeLibrary("arden_greenhollow")
    info = compose_arden_greenhollow(lib)
    add_arden_practical_lights()

    # Shot 3: Hero vista of Arden Greenhollow Farmstead with colonial homestead, twin greenhouses & open sky!
    if "shot3" in wanted:
        configure_cycles(scene, samples=samples_ext, width=1600, height=900, exposure=-1.80)
        create_camera(
            "CamArdenHero",
            location=(-15.0, -23.5, 7.2),
            target=(1.5, 3.8, 3.0),
            lens_mm=26.0,
        )
        p = os.path.join(out_dir, "hs_3_arden_farmstead_hero.jpg")
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        print(f"[preview_homestead] Saved Shot 3 Arden farmstead hero -> {p}", flush=True)

    # Shot 5: Eye-level walking down the aisle inside the navigable modular Hydroponic Greenhouse!
    if "shot5" in wanted:
        configure_cycles(scene, samples=samples_int, width=1600, height=900, exposure=-1.20)
        create_camera(
            "CamGreenhouseInterior",
            location=(8.0, -4.55, 1.56),
            target=(8.0, 10.8, 1.48),
            lens_mm=21.0,
        )
        p = os.path.join(out_dir, "hs_5_navigable_greenhouse_interior.jpg")
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        print(f"[preview_homestead] Saved Shot 5 navigable greenhouse interior -> {p}", flush=True)

    return info


# ==============================================================================================
# 6. Shot 6: Vesper Timberline Snow Lodge (Alpine Twilight)
# ==============================================================================================

def render_vesper_shot(
    out_dir: str,
    *,
    samples: int = 64,
) -> Dict[str, Any]:
    clear_scene()
    scene = bpy.context.scene
    theme = HOMESTEAD_THEMES["vesper_timberline"]
    setup_planet_world(scene, theme)

    lib = HomesteadPrototypeLibrary("vesper_timberline")
    info = compose_vesper_timberline(lib)
    add_vesper_practical_lights()

    configure_cycles(scene, samples=samples, width=1600, height=900, exposure=-0.10)
    create_camera(
        "CamVesperSnowLodge",
        location=(-14.8, -21.5, 7.2),
        target=(0.5, 4.0, 3.2),
        lens_mm=26.0,
    )
    p = os.path.join(out_dir, "hs_6_vesper_snow_lodge.jpg")
    scene.render.filepath = p
    bpy.ops.render.render(write_still=True)
    print(f"[preview_homestead] Saved Shot 6 Vesper snow lodge -> {p}", flush=True)
    return info


# ==============================================================================================
# 7. CLI Entry Point
# ==============================================================================================

def _parse_args() -> Tuple[bool, List[str], int]:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []

    skip_export = "--skip-export" in argv
    only = ["shot1", "shot2", "shot3", "shot4", "shot5", "shot6"]
    samples = 56

    for i, tok in enumerate(argv):
        if tok == "--only" and i + 1 < len(argv):
            only = [s.strip().lower() for s in argv[i + 1].split(",") if s.strip()]
        elif tok == "--samples" and i + 1 < len(argv):
            samples = max(16, int(argv[i + 1]))
    return skip_export, only, samples


def main() -> None:
    t0 = time.time()
    skip_export, only, samples = _parse_args()
    os.makedirs(HOMESTEAD_OUT_DIR, exist_ok=True)
    summary: Dict[str, Any] = {"out_dir": HOMESTEAD_OUT_DIR, "shots": only, "samples": samples}

    if not skip_export:
        manifest = export_all_homestead_components(HOMESTEAD_OUT_DIR)
        summary["manifest_validation"] = manifest["validation"]

    if "shot1" in only:
        render_shot_1_catalogue(
            os.path.join(HOMESTEAD_OUT_DIR, "hs_1_component_catalogue.jpg"),
            samples=max(18, min(28, samples // 2)),
        )

    pelagos_shots = [s for s in ("shot2", "shot4") if s in only]
    if pelagos_shots:
        summary["pelagos"] = render_pelagos_shots(
            HOMESTEAD_OUT_DIR,
            pelagos_shots,
            samples_ext=samples,
            samples_int=max(samples, int(samples * 1.25)),
        )

    arden_shots = [s for s in ("shot3", "shot5") if s in only]
    if arden_shots:
        summary["arden"] = render_arden_shots(
            HOMESTEAD_OUT_DIR,
            arden_shots,
            samples_ext=samples,
            samples_int=max(samples, int(samples * 1.25)),
        )

    if "shot6" in only:
        summary["vesper"] = render_vesper_shot(
            HOMESTEAD_OUT_DIR,
            samples=max(samples, int(samples * 1.1)),
        )

    summary["total_seconds"] = round(time.time() - t0, 2)
    with open(os.path.join(HOMESTEAD_OUT_DIR, "homestead_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(f"[preview_homestead] ALL DONE in {summary['total_seconds']:.1f}s -> {HOMESTEAD_OUT_DIR}", flush=True)


if __name__ == "__main__":
    main()

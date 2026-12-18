"""AWS Cloud GPU Cycles OptiX Export & 6-Shot Beauty Render Driver for `frontier_shanty`.

Run on AWS NVIDIA GPU worker (NEVER run local Blender on Mac!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_shanty.py \
      --sync-in SourceAssets/pbr_library \
      --sync-out SourceAssets/generated/loc_kit/shanty_modular

Outputs in SourceAssets/generated/loc_kit/shanty_modular/:
  - 32 high-poly Tier-1 visual GLBs (<name>.glb) + 32 collision GLBs (<name>_c.glb)
  - shanty_components.json (validated manifest with bounds, sockets, tri counts)
  - shanty_summary.json (settlement instancing & timing telemetry)
  - 6 high-res 1600x900 Cycles OptiX beauty JPEGs:
      1. shanty_1_component_catalogue.jpg     (labeled 8x4 studio grid of all 32 high-poly parts)
      2. shanty_2_kharis_outpost_hero.jpg     (golden-hour hero vista of Mos Karran Outpost)
      3. shanty_3_market_alley_eyelevel.jpg   (eye-level player walk under awnings -> Cantina)
      4. shanty_4_navigable_cantina_interior.jpg (navigable Cantina hall, bar, booths & stairs)
      5. shanty_5_interior_workshop_upstairs.jpg (connected Workshop bay looking through open blast door)
      6. shanty_6_biome_variants_compare.jpg  (side-by-side Arden mossy vs Vesper snow-drifted)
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
from mathutils import Euler, Vector  # noqa: E402

from loc_kit.geom import clear_scene  # noqa: E402
from loc_kit.kit_contract import (  # noqa: E402
    SHANTY_THEMES,
    CultureTheme,
    build_shanty_theme_materials,
    import_pbr_materials,
)
from loc_kit.shanty_components import (  # noqa: E402
    SHANTY_COMPONENTS,
    SHANTY_OUT_DIR,
    build_shanty_component,
    export_all_shanty_components,
)
from loc_kit.shanty_composer import (  # noqa: E402
    ShantyPrototypeLibrary,
    compose_frostbite_vesper,
    compose_mos_karran_kharis,
    compose_rusthollow_arden,
)


# ==============================================================================================
# Minimal 5x7 Pixel Font & Canvas Utilities (Zero External Deps)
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
    """Loads a rendered image file via Blender into a top-down (H, W, 3) float32 [0..1] numpy array."""
    img = bpy.data.images.load(filepath, check_existing=False)
    w, h = img.size[0], img.size[1]
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    arr = buf.reshape((h, w, 4))[:, :, :3]
    return arr[::-1, :, :].copy()


def save_canvas_jpeg(canvas_topdown_f32: np.ndarray, out_path: str, quality: int = 92) -> None:
    """Saves a top-down (H, W, 3) float32 [0..1] array as JPEG using Blender's native encoder."""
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

    img = bpy.data.images.new("_shanty_canvas_out", width=w, height=h, alpha=False)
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
# Cycles GPU, Color Management, Camera & Atmospheric Lighting Helpers
# ==============================================================================================

def configure_cycles_gpu(scene: bpy.types.Scene, *, samples: int = 96, width: int = 1600, height: int = 900, exposure: float = 0.0) -> None:
    pbr = import_pbr_materials()
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92
    # AgX cinematic tone mapping (clean fallback to Filmic)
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
    lens_mm: float = 32.0,
    dof_fstop: Optional[float] = None,
) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens_mm
    cam_data.clip_start = 0.08
    cam_data.clip_end = 800.0
    if dof_fstop is not None:
        cam_data.dof.use_dof = True
        cam_data.dof.focus_distance = (Vector(target) - Vector(location)).length
        cam_data.dof.aperture_fstop = dof_fstop
    cam_obj = bpy.data.objects.new(name, cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector(location)
    direction = Vector(target) - Vector(location)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_obj
    return cam_obj


def add_point_light(
    name: str,
    pos: Tuple[float, float, float],
    *,
    energy: float = 320.0,
    color: Tuple[float, float, float] = (1.0, 0.72, 0.36),
    radius: float = 0.18,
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
    color: Tuple[float, float, float] = (1.0, 0.90, 0.75),
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, type="AREA")
    ldata.energy = energy
    ldata.size = size
    ldata.color = color
    lobj = bpy.data.objects.new(name, ldata)
    bpy.context.scene.collection.objects.link(lobj)
    lobj.location = Vector(pos)
    direction = Vector(target) - Vector(pos)
    lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return lobj


def setup_biome_world(scene: bpy.types.Scene, theme: CultureTheme) -> None:
    """Configures physical Nishita sky + matching directional sun for Kharis / Arden / Vesper."""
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
        ("sun_size", math.radians(0.85)),
        ("sun_intensity", 1.15 if theme.climate == "arid" else 0.70 if theme.climate == "temperate" else 0.65),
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


def add_mos_karran_practical_lights() -> None:
    """Adds physically motivated warm practical lights matching hanging lanterns, terminals & street posts."""
    warm = (1.0, 0.72, 0.34)
    amber = (1.0, 0.54, 0.16)
    cyan = (0.30, 0.86, 1.0)

    # Street bazaar lanterns & courtyard arch lanterns
    for i, pos in enumerate((
        (0.0, -4.5, 3.65),
        (0.0, 7.6, 3.65),
        (0.0, 4.8, 3.10),
        (0.0, -1.2, 3.15),
        (-3.2, -10.0, 3.65),
        (3.2, -1.6, 3.65),
        (-3.2, 6.2, 3.65),
        (-2.0, 11.4, 2.80),   # Cantina exterior portal lantern
    )):
        add_point_light(f"street_lantern_{i}", pos, energy=260.0, color=amber, radius=0.22)

    # Navigable Cantina Main Hall practical interior lights (matching vaulted ceiling lanterns + bar pendants!)
    for i, (x, y, z, e, col) in enumerate((
        (-1.4, 18.2, 2.10, 240.0, warm),   # Over cantina bar
        (-0.3, 18.0, 1.50, 55.0, cyan),    # Bar POS terminal glow
        (2.1, 18.2, 2.35, 190.0, warm),    # Over Booth #1
        (2.2, 13.6, 2.35, 175.0, warm),    # Over Booth #2
        (-2.0, 14.2, 2.65, 220.0, warm),   # Main hall entrance vault
        (2.0, 16.0, 2.65, 210.0, warm),    # Main hall center vault
        (6.0, 15.8, 3.45, 240.0, warm),    # Stairwell gallery warm wash
        (6.0, 18.0, 5.80, 220.0, warm),    # Upper landing vault
    )):
        add_point_light(f"cantina_int_{i}", (x, y, z), energy=e, color=col, radius=0.26)

    # Connected Mechanic Workshop Bay practical lights (desk lamp + CRT monitor + ceiling lanterns)
    for i, (x, y, z, e, col) in enumerate((
        (-6.0, 18.7, 1.45, 145.0, warm),   # Workbench articulated task lamp
        (-5.5, 18.8, 1.32, 65.0, cyan),    # Diagnostic CRT screen bounce
        (-6.0, 14.2, 2.65, 190.0, warm),   # Workshop south vault
        (-6.0, 17.6, 2.65, 180.0, warm),   # Workshop north vault
    )):
        add_point_light(f"workshop_int_{i}", (x, y, z), energy=e, color=col, radius=0.22)


def add_variant_practical_lights(theme_id: str) -> None:
    """Adds warm interior/street practical lights for Arden (Rusthollow) and Vesper (Frostbite)."""
    amber = (1.0, 0.56, 0.18)
    warm = (1.0, 0.74, 0.36)
    boost = 1.65 if theme_id == "vesper_frostbite" else 1.15
    if theme_id == "arden_rusthollow":
        pts = [
            (0.0, 7.0, 2.6, 380.0, warm),
            (3.6, 8.0, 2.5, 320.0, warm),
            (8.0, -1.5, 2.5, 280.0, warm),
            (-3.2, 1.5, 3.6, 300.0, amber),
            (4.4, -4.2, 3.6, 300.0, amber),
            (1.5, 1.2, 2.7, 220.0, warm),
        ]
    else:
        pts = [
            (0.0, 7.6, 2.6, 460.0, warm),
            (3.6, 8.6, 2.5, 420.0, warm),
            (0.0, 10.0, 6.0, 380.0, warm),
            (8.0, -2.0, 2.5, 360.0, warm),
            (0.0, -5.2, 3.6, 380.0, amber),
            (-3.2, -2.6, 3.6, 360.0, amber),
            (3.4, -7.8, 3.6, 360.0, amber),
            (-7.0, -9.0, 3.6, 340.0, amber),
        ]
    for i, (x, y, z, e, col) in enumerate(pts):
        add_point_light(f"{theme_id}_pt_{i}", (x, y, z), energy=e * boost, color=col, radius=0.25)


# ==============================================================================================
# Shot 1: Labeled 8x4 Studio Catalogue of All 32 High-Poly Tier-1 Components
# ==============================================================================================

CATEGORY_COLORS: Dict[str, Tuple[float, float, float]] = {
    "Exterior Shell": (0.86, 0.50, 0.24),
    "Navigable Interior": (0.28, 0.72, 0.68),
    "Street & Market": (0.88, 0.70, 0.24),
    "Frontier Starport": (0.58, 0.56, 0.86),
}


def render_shot_1_catalogue(out_path: str, samples: int = 32) -> None:
    """Renders all 32 high-poly Tier-1 parts in a crisp 8x4 studio grid (1600x900) with tri counts."""
    cols, rows = 8, 4
    header_h = 68
    tile_w = 1600 // cols          # 200 px
    tile_h = (900 - header_h) // rows  # 208 px
    canvas = np.zeros((900, 1600, 3), dtype=np.float32)
    canvas[:, :, :] = (0.07, 0.075, 0.085)

    # Top title header
    canvas[0:header_h, :, :] = (0.09, 0.08, 0.075)
    canvas[header_h - 2:header_h, :, :] = (0.82, 0.48, 0.22)
    draw_text(canvas, 22, 14, "SPACEGAME  FRONTIER / SHANTY KIT  -  32 HIGH-POLY NANITE MODULES (4.0M X 3.6M GRID)", (0.96, 0.88, 0.76), scale=2)
    draw_text(canvas, 22, 42, "SUBD ORGANIC ADOBE  |  3D CORRUGATED STEEL  |  CATENARY CLOTH  |  NAVIGABLE INTERIORS  |  ZERO HELIPAD H", (0.72, 0.70, 0.66), scale=1)

    comp_names = list(SHANTY_COMPONENTS.keys())
    tmp_dir = tempfile.mkdtemp(prefix="shanty_cat_")

    for idx, name in enumerate(comp_names[: cols * rows]):
        meta = SHANTY_COMPONENTS[name]
        clear_scene()
        scene = bpy.context.scene
        configure_cycles_gpu(scene, samples=samples, width=tile_w, height=tile_h, exposure=0.15)

        # Clean studio world & warm neutral sand backdrop
        world = bpy.data.worlds.new("StudioWorld")
        scene.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs["Color"].default_value = (0.16, 0.145, 0.135, 1.0)
            bg.inputs["Strength"].default_value = 0.85

        mats = build_shanty_theme_materials(SHANTY_THEMES["kharis_mos_karran"])
        obj, col_obj, _ = build_shanty_component(name, materials=mats)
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

        # Studio matte ground plane positioned just below Z = min(0, bmin.z) (or Z=0 for skirted foundations)
        z_floor = float(bmin[2]) if bmin[2] > -0.5 else float(bmin[2])
        bpy.ops.mesh.primitive_plane_add(size=radius * 8.0, location=(center[0], center[1], z_floor - 0.02))
        plane = bpy.context.active_object
        pmat = bpy.data.materials.new("StudioFloor")
        pmat.use_nodes = True
        bsdf = pmat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (0.20, 0.18, 0.16, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.88
        plane.data.materials.append(pmat)

        # 3-point studio lighting scaled to bounding radius
        d = radius * 2.55
        add_area_light("Key", (center[0] + d * 0.9, center[1] + d * 0.95, center[2] + d * 0.85), tuple(center), energy=260.0 * (radius ** 1.45), size=radius * 1.4, color=(1.0, 0.92, 0.80))
        add_area_light("Fill", (center[0] - d * 1.0, center[1] + d * 0.55, center[2] + d * 0.45), tuple(center), energy=95.0 * (radius ** 1.45), size=radius * 1.8, color=(0.74, 0.86, 1.0))
        add_area_light("Rim", (center[0] - d * 0.4, center[1] - d * 1.1, center[2] + d * 0.9), tuple(center), energy=130.0 * (radius ** 1.45), size=radius * 1.2, color=(1.0, 0.84, 0.68))

        # Three-quarter front-right hero camera auto-fit to component bounding sphere!
        cam_dist = radius * 2.42
        elev = math.radians(24.0 if ext[2] < ext[0] * 0.4 else 18.0)
        azim = math.radians(36.0)
        cam_pos = (
            float(center[0] + cam_dist * math.cos(elev) * math.sin(azim)),
            float(center[1] + cam_dist * math.cos(elev) * math.cos(azim)),
            float(center[2] + cam_dist * math.sin(elev)),
        )
        create_camera("CatCam", cam_pos, (float(center[0]), float(center[1]), float(center[2]) - radius * 0.06), lens_mm=42.0)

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

        # Subtle tile border & bottom translucent label bar
        cat_col = CATEGORY_COLORS.get(meta["category"], (0.8, 0.6, 0.3))
        canvas[y0 : y0 + 3, x0 : x0 + tile_w, :] = cat_col
        canvas[y0 + tile_h - 32 : y0 + tile_h, x0 : x0 + tile_w, :] *= 0.25
        canvas[y0 : y0 + tile_h, x0 : x0 + 1, :] = (0.16, 0.16, 0.18)

        short_name = name.replace("fs_", "")
        draw_text(canvas, x0 + 6, y0 + tile_h - 26, short_name[:22], (0.96, 0.94, 0.90), scale=1)
        draw_text(canvas, x0 + 6, y0 + tile_h - 13, f"{n_tris/1000.0:.1f}K TRIS", cat_col, scale=1)

    save_canvas_jpeg(canvas, out_path, quality=92)
    print(f"[preview_shanty] Saved Shot 1 catalogue -> {out_path}")


# ==============================================================================================
# Shots 2, 3, 4, 5: Mos Karran Outpost (Kharis Arid Desert — Hero, Alley, Cantina & Workshop)
# ==============================================================================================

def render_mos_karran_shots(
    out_dir: str,
    wanted: Sequence[str],
    samples_ext: int = 96,
    samples_int: int = 128,
) -> Dict[str, Any]:
    """Builds Mos Karran Outpost once on GPU and renders Shots 2, 3, 4, and 5."""
    clear_scene()
    scene = bpy.context.scene
    theme = SHANTY_THEMES["kharis_mos_karran"]
    setup_biome_world(scene, theme)

    lib = ShantyPrototypeLibrary("kharis_mos_karran")
    info = compose_mos_karran_kharis(lib)
    add_mos_karran_practical_lights()

    # Shot 2: Golden-hour aerial/elevated hero vista framing Starport Pad (PAD 01), Market Alley, Domes & Vaporators!
    if "shot2" in wanted:
        configure_cycles_gpu(scene, samples=samples_ext, width=1600, height=900, exposure=-0.55)
        create_camera(
            "CamHeroKharis",
            location=(-26.5, -24.0, 12.2),
            target=(-2.5, 5.0, 3.2),
            lens_mm=30.0,
        )
        p = os.path.join(out_dir, "shanty_2_kharis_outpost_hero.jpg")
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        print(f"[preview_shanty] Saved Shot 2 Kharis hero -> {p}")

    # Shot 3: True eye-level player walk down the shaded awning-draped Bazaar Market Alley toward the open Cantina!
    if "shot3" in wanted:
        configure_cycles_gpu(scene, samples=samples_ext, width=1600, height=900, exposure=0.45)
        create_camera(
            "CamAlleyEyeLevel",
            location=(0.35, -7.8, 1.70),
            target=(-1.35, 12.2, 2.05),
            lens_mm=28.0,
        )
        p = os.path.join(out_dir, "shanty_3_market_alley_eyelevel.jpg")
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        print(f"[preview_shanty] Saved Shot 3 market alley eye-level -> {p}")

    # Shot 4: Inside the 100% navigable Cantina & Trading Post (bar, stools, booths, stairs, vaulted rafters & daylight portal!)
    if "shot4" in wanted:
        configure_cycles_gpu(scene, samples=samples_int, width=1600, height=900, exposure=0.75)
        create_camera(
            "CamCantinaInterior",
            location=(-3.15, 13.15, 1.72),
            target=(2.85, 17.55, 1.62),
            lens_mm=21.0,
        )
        p = os.path.join(out_dir, "shanty_4_navigable_cantina_interior.jpg")
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        print(f"[preview_shanty] Saved Shot 4 navigable cantina interior -> {p}")

    # Shot 5: Connected Mechanic/Smuggler Workshop Bay looking past CRT workbench through OPEN blast door into Cantina!
    if "shot5" in wanted:
        configure_cycles_gpu(scene, samples=samples_int, width=1600, height=900, exposure=0.80)
        create_camera(
            "CamWorkshopInterior",
            location=(-7.25, 13.65, 1.68),
            target=(-3.20, 17.75, 1.48),
            lens_mm=22.0,
        )
        p = os.path.join(out_dir, "shanty_5_interior_workshop_upstairs.jpg")
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        print(f"[preview_shanty] Saved Shot 5 workshop/multi-room interior -> {p}")

    return info


# ==============================================================================================
# Shot 6: Split Side-by-Side Biome Variants (Arden Mossy vs Vesper Snow-Drifted)
# ==============================================================================================

def render_shot_6_biome_compare(out_path: str, samples: int = 84) -> Dict[str, Any]:
    """Renders Rusthollow (Arden) and Frostbite Drift (Vesper) side-by-side at 1600x900."""
    tmp_dir = tempfile.mkdtemp(prefix="shanty_biomes_")
    half_w, full_h = 800, 900
    stats: Dict[str, Any] = {}

    # LEFT HALF: Rusthollow Scrap Camp (Arden — Temperate Muddy/Mossy)
    clear_scene()
    scene = bpy.context.scene
    configure_cycles_gpu(scene, samples=samples, width=half_w, height=full_h, exposure=-0.35)
    setup_biome_world(scene, SHANTY_THEMES["arden_rusthollow"])
    lib_a = ShantyPrototypeLibrary("arden_rusthollow")
    stats["arden"] = compose_rusthollow_arden(lib_a)
    add_variant_practical_lights("arden_rusthollow")
    create_camera("CamArden", location=(-17.5, -18.5, 9.2), target=(2.0, 3.0, 2.4), lens_mm=28.0)
    left_file = os.path.join(tmp_dir, "arden.png")
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = left_file
    bpy.ops.render.render(write_still=True)
    left_rgb = load_image_topdown_rgb(left_file)

    # RIGHT HALF: Frostbite Drift Shanty (Vesper — Arctic Snow-Drifted Dusk)
    clear_scene()
    scene = bpy.context.scene
    configure_cycles_gpu(scene, samples=samples, width=half_w, height=full_h, exposure=-0.10)
    setup_biome_world(scene, SHANTY_THEMES["vesper_frostbite"])
    lib_v = ShantyPrototypeLibrary("vesper_frostbite")
    stats["vesper"] = compose_frostbite_vesper(lib_v)
    add_variant_practical_lights("vesper_frostbite")
    create_camera("CamVesper", location=(-18.5, -19.0, 9.5), target=(1.5, 2.5, 2.6), lens_mm=28.0)
    right_file = os.path.join(tmp_dir, "vesper.png")
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = right_file
    bpy.ops.render.render(write_still=True)
    right_rgb = load_image_topdown_rgb(right_file)

    # Composite crisp 1600x900 side-by-side comparison with divider & biome banner labels
    canvas = np.zeros((full_h, 1600, 3), dtype=np.float32)
    canvas[:, 0:half_w, :] = left_rgb[:full_h, :half_w, :]
    canvas[:, half_w:1600, :] = right_rgb[:full_h, :half_w, :]
    canvas[:, half_w - 2 : half_w + 2, :] = (0.92, 0.84, 0.72)

    # Top dark translucent banners
    canvas[0:56, 0 : half_w - 2, :] *= 0.25
    canvas[0:56, half_w + 2 : 1600, :] *= 0.25
    draw_text(canvas, 18, 12, "RUSTHOLLOW SCRAP CAMP  (ARDEN)", (0.86, 0.94, 0.78), scale=2)
    draw_text(canvas, 18, 36, "TEMPERATE MUDDY / MOSSY  |  WEALTH 0.20  |  EXACT SAME 32 MODULES", (0.72, 0.78, 0.68), scale=1)

    draw_text(canvas, half_w + 18, 12, "FROSTBITE DRIFT SHANTY  (VESPER)", (0.82, 0.92, 1.00), scale=2)
    draw_text(canvas, half_w + 18, 36, "ARCTIC SNOW-DRIFTED DUSK  |  WEALTH 0.30  |  EXACT SAME 32 MODULES", (0.74, 0.84, 0.96), scale=1)

    save_canvas_jpeg(canvas, out_path, quality=92)
    print(f"[preview_shanty] Saved Shot 6 biome variants compare -> {out_path}")
    return stats


# ==============================================================================================
# Main CLI Entry Point
# ==============================================================================================

def _parse_args() -> Tuple[bool, List[str], int]:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []

    skip_export = "--skip-export" in argv
    only = ["shot1", "shot2", "shot3", "shot4", "shot5", "shot6"]
    samples = 64

    for i, tok in enumerate(argv):
        if tok == "--only" and i + 1 < len(argv):
            only = [s.strip().lower() for s in argv[i + 1].split(",") if s.strip()]
        elif tok == "--samples" and i + 1 < len(argv):
            samples = max(16, int(argv[i + 1]))
    return skip_export, only, samples


def main() -> None:
    t0 = time.time()
    skip_export, only, samples = _parse_args()
    os.makedirs(SHANTY_OUT_DIR, exist_ok=True)
    summary: Dict[str, Any] = {"out_dir": SHANTY_OUT_DIR, "shots": only, "samples": samples}

    if not skip_export:
        manifest = export_all_shanty_components(SHANTY_OUT_DIR)
        summary["manifest_validation"] = manifest["validation"]

    if "shot1" in only:
        render_shot_1_catalogue(
            os.path.join(SHANTY_OUT_DIR, "shanty_1_component_catalogue.jpg"),
            samples=max(20, min(32, samples // 2)),
        )

    mos_shots = [s for s in ("shot2", "shot3", "shot4", "shot5") if s in only]
    if mos_shots:
        summary["mos_karran"] = render_mos_karran_shots(
            SHANTY_OUT_DIR,
            mos_shots,
            samples_ext=samples,
            samples_int=max(samples, int(samples * 1.15)),
        )

    if "shot6" in only:
        summary["biome_variants"] = render_shot_6_biome_compare(
            os.path.join(SHANTY_OUT_DIR, "shanty_6_biome_variants_compare.jpg"),
            samples=max(48, int(samples * 0.90)),
        )

    summary["total_seconds"] = round(time.time() - t0, 2)
    with open(os.path.join(SHANTY_OUT_DIR, "shanty_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(f"[preview_shanty] ALL DONE in {summary['total_seconds']:.1f}s -> {SHANTY_OUT_DIR}")


if __name__ == "__main__":
    main()

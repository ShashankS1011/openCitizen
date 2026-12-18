"""AWS Cloud Blender Export & 5-Shot Cycles Beauty Render Driver for Modular City System.

Run exclusively on AWS Cloud Blender worker:
    python3 Tools/cloud_blender.py blender Tools/blender/loc_kit/preview_city_modular.py \
      --sync-in SourceAssets/generated/location_textures \
      --sync-out SourceAssets/generated/loc_kit/city_modular

Outputs in SourceAssets/generated/loc_kit/city_modular/:
  - 30 individual Tier-1 City component GLBs (<name>.glb) + 30 collision GLBs (<name>_c.glb)
  - city_components.json (full component catalogue with bounds, sockets, tri counts)
  - city_modular_summary.json (building & district instancing telemetry)
  - 5 crisp Cycles beauty JPEGs:
      1. citymod_1_component_catalogue.jpg  (all 30 Tier-1 modular city components labeled)
      2. citymod_2_building_variety.jpg     (6 totally distinct buildings from the same components)
      3. citymod_3_vesper_snow_district.jpg (Highspire snowy neo-arctic city district)
      4. citymod_4_kharis_desert_district.jpg (Sunreach terracotta desert city district)
      5. citymod_5_interior_concourse.jpg   (walkable grand civic interior concourse)
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from typing import Dict, List, Tuple

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
_PROJECT_ROOT = os.path.dirname(os.path.dirname(_PARENT_DIR))
for _p in (_THIS_DIR, _PARENT_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit.city_components import (  # noqa: E402
    CITY_COMPONENTS,
    CITY_MOD_OUT_DIR,
    export_all_city_components,
)
from loc_kit.city_composer import (  # noqa: E402
    BUILDING_RECIPES,
    CITY_THEMES,
    KHARIS_DISTRICT_LAYOUT,
    VESPER_DISTRICT_LAYOUT,
    ComponentLibrary,
    assemble_building,
    assemble_concourse_interior,
    assemble_district,
)
from loc_kit.geom import clear_scene  # noqa: E402


# ==============================================================================================
# Minimal 5x7 Pixel Font (Zero External Dependencies — Pure Numpy Studio Captions)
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
    ":": ("00000", "00100", "00100", "00000", "00100", "00100", "00000"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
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
                    if y0 >= 0 and x0 >= 0 and y0 < h and x0 < w:
                        img[y0:y1, x0:x1] = color
        cx += 6 * scale


def save_canvas_jpeg(canvas_topdown_f32: np.ndarray, out_path: str, quality: int = 90) -> int:
    """Saves an (H, W, 3) top-down float32 [0..1] array as JPEG using Blender's native encoder."""
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    h, w, _ = canvas_topdown_f32.shape
    scene = bpy.context.scene
    prev_fmt = scene.render.image_settings.file_format
    prev_q = scene.render.image_settings.quality
    prev_vt = scene.view_settings.view_transform
    prev_look = scene.view_settings.look
    prev_exp = scene.view_settings.exposure

    # Use Standard transform so already tone-mapped render tiles aren't double tone-mapped!
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = quality

    img = bpy.data.images.new("_canvas_save", width=w, height=h, alpha=False)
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
    return os.path.getsize(out_path)


# ==============================================================================================
# Cycles & Camera / Lighting Utilities
# ==============================================================================================

def configure_cycles(res_x: int = 1280, res_y: int = 720, samples: int = 44, quality: int = 88) -> Tuple[bpy.types.Object, bpy.types.Camera]:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.sample_clamp_indirect = 8.0

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = quality

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = 0.0

    cam_obj = scene.camera
    if cam_obj is None:
        cam_data = bpy.data.cameras.new("RenderCam")
        cam_obj = bpy.data.objects.new("RenderCam", cam_data)
        scene.collection.objects.link(cam_obj)
        scene.camera = cam_obj
    else:
        cam_data = cam_obj.data
    return cam_obj, cam_data


def aim_camera(
    cam_obj: bpy.types.Object,
    cam_data: bpy.types.Camera,
    eye: Tuple[float, float, float],
    target: Tuple[float, float, float],
    lens: float = 35.0,
    clip_start: float = 0.15,
    clip_end: float = 25000.0,
) -> None:
    cam_obj.location = Vector(eye)
    direction = Vector(target) - Vector(eye)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = lens
    cam_data.clip_start = clip_start
    cam_data.clip_end = clip_end


def add_light(
    name: str,
    ltype: str,
    loc: Tuple[float, float, float],
    energy: float,
    color: Tuple[float, float, float] = (1.0, 1.0, 1.0),
    rot_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    size: float = 4.0,
    angle_deg: float = 1.5,
    visible_glossy: bool = True,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, type=ltype)
    ldata.energy = energy
    ldata.color = color
    if ltype == "SUN":
        ldata.angle = math.radians(angle_deg)
    elif ltype == "AREA":
        ldata.size = size
    elif ltype == "POINT":
        ldata.shadow_soft_size = size
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = Vector(loc)
    lobj.rotation_euler = Euler((math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])), "XYZ")
    if hasattr(lobj, "visible_glossy"):
        lobj.visible_glossy = visible_glossy
    bpy.context.scene.collection.objects.link(lobj)
    return lobj


def add_scale_figure(loc: Tuple[float, float, float], yaw_deg: float = 0.0, color: Tuple[float, float, float] = (0.14, 0.19, 0.27)) -> bpy.types.Object:
    """1.8m stylized human scale silhouette for walkable civic interiors (render-only)."""
    bm = bmesh.new()
    for lo, hi in (
        ((-0.11, -0.17, 0.00), (0.11, -0.04, 0.86)),
        ((-0.11,  0.04, 0.00), (0.11,  0.17, 0.86)),
        ((-0.13, -0.21, 0.86), (0.13,  0.21, 1.48)),
        ((-0.07, -0.29, 0.88), (0.07, -0.21, 1.44)),
        ((-0.07,  0.21, 0.88), (0.07,  0.29, 1.44)),
        ((-0.10, -0.10, 1.52), (0.11,  0.10, 1.78)),
    ):
        c = ((lo[0] + hi[0]) * 0.5, (lo[1] + hi[1]) * 0.5, (lo[2] + hi[2]) * 0.5)
        s = (hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2])
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(Vector(c)) @ Matrix.Diagonal((s[0], s[1], s[2], 1.0)))
    mesh = bpy.data.meshes.new("scale_figure")
    bm.to_mesh(mesh)
    bm.free()
    mat = bpy.data.materials.new("scale_figure_mat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.52
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("scale_figure", mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _make_studio_floor(radius: float = 420.0, z: float = -0.02) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, radius=radius, segments=64)
    mesh = bpy.data.meshes.new("StudioFloor")
    bm.to_mesh(mesh)
    bm.free()
    mat = bpy.data.materials.new("StudioFloorMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.060, 0.070, 0.088, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.62
        bsdf.inputs["Metallic"].default_value = 0.08
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("StudioFloor", mesh)
    obj.location = Vector((0.0, 0.0, z))
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _setup_studio_world_and_lights() -> None:
    world = bpy.data.worlds.new("StudioWorld")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.045, 0.058, 0.080, 1.0)
        bg.inputs["Strength"].default_value = 0.90
    bpy.context.scene.world = world

    # Crisp 3-point architectural studio lighting from (+X, +Y, +Z) hemisphere so +Y fronts shine!
    add_light("StudioKey",  "SUN", ( 200,  220, 260), energy=4.6, color=(1.00, 0.95, 0.88), rot_deg=(48.0, 12.0,  145.0), angle_deg=3.5)
    add_light("StudioFill", "SUN", (-200,  160, 170), energy=1.45, color=(0.68, 0.84, 1.00), rot_deg=(52.0, -14.0, -125.0), angle_deg=18.0)
    add_light("StudioRim",  "SUN", (-120, -240, 190), energy=1.80, color=(0.82, 0.92, 1.00), rot_deg=(46.0, 8.0,   -28.0), angle_deg=8.0)


def _hierarchy_bounds(root: bpy.types.Object) -> Tuple[Vector, Vector]:
    bpy.context.view_layer.update()
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    stack = [root]
    while stack:
        o = stack.pop()
        if o.type == "MESH":
            for c in o.bound_box:
                wc = o.matrix_world @ Vector(c)
                mins.x = min(mins.x, wc.x)
                mins.y = min(mins.y, wc.y)
                mins.z = min(mins.z, wc.z)
                maxs.x = max(maxs.x, wc.x)
                maxs.y = max(maxs.y, wc.y)
                maxs.z = max(maxs.z, wc.z)
        stack.extend(o.children)
    return mins, maxs


def _render_tile_to_array(tw: int, th: int, tmp_png: str) -> np.ndarray:
    scene = bpy.context.scene
    scene.render.resolution_x = tw
    scene.render.resolution_y = th
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = tmp_png
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(tmp_png, check_existing=False)
    px = np.array(img.pixels[:], dtype=np.float32).reshape((th, tw, 4))[:, :, :3]
    bpy.data.images.remove(img)
    return px[::-1, :, :]


# ==============================================================================================
# Procedural Multi-Planet Terrain & Sky Backdrops (Vesper Alpine Snow vs Kharis Desert Mesas!)
# ==============================================================================================

def _ridged_fbm(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    acc = np.zeros_like(x, dtype=np.float64)
    amp = 1.0
    freq = 1.0
    weight = np.ones_like(x, dtype=np.float64)
    for ang in (0.37, 1.18, 2.09, 2.84, 0.78, 1.62):
        ca, sa = math.cos(ang), math.sin(ang)
        rx = (x * ca - y * sa) * freq
        ry = (x * sa + y * ca) * freq
        n = 0.55 * np.sin(rx + 0.7 * np.cos(ry * 1.13)) + 0.45 * np.cos(ry * 0.91 - 0.6 * np.sin(rx * 1.27))
        ridge = 1.0 - np.abs(n)
        ridge = ridge * ridge * weight
        weight = np.clip(ridge * 1.6, 0.25, 1.0)
        acc += ridge * amp
        freq *= 2.04
        amp *= 0.48
    return acc


def build_vesper_alpine_environment() -> None:
    """Ridged alpine granite & snow mountain range + textured wind-scoured snow plateau & frozen fjord."""
    # Golden-arctic polar sky
    world = bpy.data.worlds.new("VesperPolarSky")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.94, 0.76, 0.58, 1.0)  # Golden polar horizon
    e1 = ramp.color_ramp.elements.new(0.09)
    e1.color = (0.64, 0.78, 0.92, 1.0)                           # Glacial mist band
    ramp.color_ramp.elements[2].position = 0.40
    ramp.color_ramp.elements[2].color = (0.10, 0.24, 0.48, 1.0)  # High-altitude polar cobalt
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.92
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    bpy.context.scene.world = world

    # 180x180 high-resolution alpine valley & craggy snow peaks
    nx, ny = 180, 180
    xs = np.linspace(-2200.0, 2200.0, nx)
    ys = np.linspace(-850.0, 2800.0, ny)
    gx, gy = np.meshgrid(xs, ys)

    north_ramp = np.clip((gy - 180.0) / 1350.0, 0.0, 1.35)
    flank_ramp = np.clip((np.abs(gx) - 210.0) / 1150.0, 0.0, 1.15) * np.clip((gy + 160.0) / 600.0, 0.0, 1.0)
    mask = np.maximum(north_ramp ** 1.25, flank_ramp ** 1.35 * 0.80)

    ridged = _ridged_fbm(gx * 0.0023 + 1.4, gy * 0.0023 - 0.8)
    crags = _ridged_fbm(gx * 0.0085 - 3.1, gy * 0.0085 + 2.2)
    drifts = 1.4 * np.sin(gx * 0.022 + 0.5 * np.cos(gy * 0.019)) * np.cos(gy * 0.017)

    peak_w = np.exp(-((gx + 760.0) ** 2 / (500.0 ** 2) + (gy - 1080.0) ** 2 / (480.0 ** 2))) * 460.0
    peak_c = np.exp(-((gx - 120.0) ** 2 / (540.0 ** 2) + (gy - 1480.0) ** 2 / (520.0 ** 2))) * 520.0
    peak_e = np.exp(-((gx - 920.0) ** 2 / (520.0 ** 2) + (gy - 1120.0) ** 2 / (500.0 ** 2))) * 480.0

    # City plateau sits at Z = -2.4m (plinth skirts drop to -4.0m!), dipping to frozen bay at Y < -145m
    gz = -2.4 + drifts * 0.45 + mask * (95.0 + 340.0 * ridged + 110.0 * crags) + (peak_w + peak_c + peak_e) * (0.42 + 0.58 * ridged)
    bay_mask = np.clip((gy + 150.0) / 55.0, 0.0, 1.0)
    gz = -6.8 + (gz + 6.8) * bay_mask

    verts = np.stack([gx, gy, gz], axis=-1).reshape(-1, 3)
    idx_grid = np.arange(nx * ny, dtype=np.int32).reshape(ny, nx)
    faces = np.stack([idx_grid[:-1, :-1].ravel(), idx_grid[:-1, 1:].ravel(), idx_grid[1:, 1:].ravel(), idx_grid[1:, :-1].ravel()], axis=-1)

    mesh = bpy.data.meshes.new("vesper_terrain")
    mesh.from_pydata(verts.tolist(), [], faces.tolist())
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()

    # Textured Alpine Granite + Wind-Carved Snowdrifts + Frozen Bay Ice Shader (ZERO flat white!)
    mat = bpy.data.materials.new("vesper_terrain_mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    noise_big = nt.nodes.new("ShaderNodeTexNoise")
    noise_big.inputs["Scale"].default_value = 0.022
    noise_big.inputs["Detail"].default_value = 10.0
    noise_big.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], noise_big.inputs["Vector"])

    noise_fine = nt.nodes.new("ShaderNodeTexNoise")
    noise_fine.inputs["Scale"].default_value = 0.25
    noise_fine.inputs["Detail"].default_value = 8.0
    nt.links.new(geom.outputs["Position"], noise_fine.inputs["Vector"])

    pert = nt.nodes.new("ShaderNodeMath")
    pert.operation = "MULTIPLY_ADD"
    pert.inputs[1].default_value = 0.24
    nt.links.new(noise_big.outputs["Fac"], pert.inputs[0])
    nt.links.new(sep_n.outputs["Z"], pert.inputs[2])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.78
    ramp.color_ramp.elements[0].color = (0.07, 0.10, 0.16, 1.0)  # Dark granite cliffs
    e1 = ramp.color_ramp.elements.new(0.87)
    e1.color = (0.28, 0.35, 0.44, 1.0)                           # Wind-scoured slate scree
    ramp.color_ramp.elements[2].position = 0.94
    ramp.color_ramp.elements[2].color = (0.86, 0.91, 0.96, 1.0)  # Textured arctic snow
    nt.links.new(pert.outputs["Value"], ramp.inputs["Fac"])

    # Frozen icy fjord color below Z = -5.4 m
    mr_ice = nt.nodes.new("ShaderNodeMapRange")
    mr_ice.clamp = True
    mr_ice.inputs["From Min"].default_value = -6.2
    mr_ice.inputs["From Max"].default_value = -4.2
    mr_ice.inputs["To Min"].default_value = 1.0
    mr_ice.inputs["To Max"].default_value = 0.0
    nt.links.new(sep_p.outputs["Z"], mr_ice.inputs["Value"])

    mix_ice = nt.nodes.new("ShaderNodeMix")
    mix_ice.data_type = "RGBA"
    mix_ice.inputs[7].default_value = (0.14, 0.24, 0.34, 1.0)  # Deep glacial ice fjord
    nt.links.new(mr_ice.outputs["Result"], mix_ice.inputs["Factor"])
    nt.links.new(ramp.outputs["Color"], mix_ice.inputs[6])

    # Subtle snow drift shadow variation so flat areas have crisp relief
    mix_var = nt.nodes.new("ShaderNodeMix")
    mix_var.data_type = "RGBA"
    mix_var.blend_type = "MULTIPLY"
    mix_var.inputs["Factor"].default_value = 0.18
    nt.links.new(mix_ice.outputs[2], mix_var.inputs[6])
    nt.links.new(noise_fine.outputs["Color"], mix_var.inputs[7])
    nt.links.new(mix_var.outputs[2], bsdf.inputs["Base Color"])

    mr_rough = nt.nodes.new("ShaderNodeMapRange")
    mr_rough.clamp = True
    mr_rough.inputs["From Min"].default_value = 0.0
    mr_rough.inputs["From Max"].default_value = 1.0
    mr_rough.inputs["To Min"].default_value = 0.84
    mr_rough.inputs["To Max"].default_value = 0.18  # Glossy ice on frozen bay!
    nt.links.new(mr_ice.outputs["Result"], mr_rough.inputs["Value"])
    nt.links.new(mr_rough.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.65
    bump.inputs["Distance"].default_value = 3.5
    nt.links.new(noise_big.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("vesper_terrain", mesh)
    bpy.context.scene.collection.objects.link(obj)


def build_kharis_desert_environment() -> None:
    """Sculpted red-sandstone desert mesas, stratified canyon cliffs & wind-rippled ochre dunes!"""
    # Warm golden-amber desert horizon fading to deep arid turquoise-blue sky zenith
    world = bpy.data.worlds.new("KharisDesertSky")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.98, 0.68, 0.42, 1.0)  # Sun-baked terracotta dust haze
    e1 = ramp.color_ramp.elements.new(0.11)
    e1.color = (0.86, 0.72, 0.58, 1.0)                           # Warm arid sand mist
    ramp.color_ramp.elements[2].position = 0.42
    ramp.color_ramp.elements[2].color = (0.14, 0.34, 0.52, 1.0)  # Crisp desert azure zenith
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.05
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    bpy.context.scene.world = world

    # 180x180 high-resolution stepped desert mesas + wind-rippled sand dunes + canyon wash
    nx, ny = 180, 180
    xs = np.linspace(-2200.0, 2200.0, nx)
    ys = np.linspace(-850.0, 2800.0, ny)
    gx, gy = np.meshgrid(xs, ys)

    north_ramp = np.clip((gy - 190.0) / 1100.0, 0.0, 1.35)
    flank_ramp = np.clip((np.abs(gx) - 210.0) / 1050.0, 0.0, 1.15) * np.clip((gy + 160.0) / 600.0, 0.0, 1.0)
    mask = np.maximum(north_ramp ** 1.2, flank_ramp ** 1.3 * 0.78)

    # Terraced mesa function: quantize smooth hills with sharp sandstone bench strata!
    raw_h = _ridged_fbm(gx * 0.0020 - 0.9, gy * 0.0020 + 1.7)
    crags = _ridged_fbm(gx * 0.0075 + 2.4, gy * 0.0075 - 1.5)
    # Sculpt 3 towering flat-topped red-sandstone buttes/mesas on horizon
    mesa_w = np.clip(np.exp(-((gx + 740.0) ** 2 / (460.0 ** 2) + (gy - 960.0) ** 2 / (380.0 ** 2))) * 2.4, 0.0, 1.0) ** 1.6 * 265.0
    mesa_c = np.clip(np.exp(-((gx - 150.0) ** 2 / (560.0 ** 2) + (gy - 1380.0) ** 2 / (420.0 ** 2))) * 2.6, 0.0, 1.0) ** 1.6 * 310.0
    mesa_e = np.clip(np.exp(-((gx - 900.0) ** 2 / (480.0 ** 2) + (gy - 1020.0) ** 2 / (380.0 ** 2))) * 2.5, 0.0, 1.0) ** 1.6 * 280.0

    h_mesas = mask * (65.0 + 195.0 * raw_h + 45.0 * crags) + (mesa_w + mesa_c + mesa_e) * (0.72 + 0.28 * crags)
    # Stepped canyon sandstone strata terraces (makes unmistakable Utah/Dune/Star-Citizen Hurston mesas!)
    step_sz = 38.0
    h_terraced = np.floor(h_mesas / step_sz) * step_sz + np.clip(((h_mesas % step_sz) / step_sz) * 1.45 - 0.15, 0.0, 1.0) * step_sz

    # Foreground wind-rippled ochre sand dunes around city basin
    dunes = 2.6 * np.sin(gx * 0.018 + 0.8 * np.sin(gy * 0.014)) * np.cos(gy * 0.012 - 0.4)
    city_flat = np.clip((np.hypot(gx / 175.0, (gy + 15.0) / 140.0) - 0.85) / 0.65, 0.0, 1.0)
    gz = -2.4 + dunes * city_flat + h_terraced

    verts = np.stack([gx, gy, gz], axis=-1).reshape(-1, 3)
    idx_grid = np.arange(nx * ny, dtype=np.int32).reshape(ny, nx)
    faces = np.stack([idx_grid[:-1, :-1].ravel(), idx_grid[:-1, 1:].ravel(), idx_grid[1:, 1:].ravel(), idx_grid[1:, :-1].ravel()], axis=-1)

    mesh = bpy.data.meshes.new("kharis_terrain")
    mesh.from_pydata(verts.tolist(), [], faces.tolist())
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()

    # Photorealistic Eroded Red-Sandstone Canyon Cliffs + Windblown Ochre Dunes + Desert Dust Haze
    mat = bpy.data.materials.new("kharis_terrain_mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    # Multi-scale natural canyon rock & dune ripple noise (ZERO artificial zebra stripes!)
    noise_macro = nt.nodes.new("ShaderNodeTexNoise")
    noise_macro.inputs["Scale"].default_value = 0.0045
    noise_macro.inputs["Detail"].default_value = 10.0
    noise_macro.inputs["Roughness"].default_value = 0.68
    nt.links.new(geom.outputs["Position"], noise_macro.inputs["Vector"])

    noise_geo = nt.nodes.new("ShaderNodeTexNoise")
    noise_geo.inputs["Scale"].default_value = 0.022
    noise_geo.inputs["Detail"].default_value = 9.0
    noise_geo.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], noise_geo.inputs["Vector"])

    # Subtle irregular geological strata modulated heavily by macro noise
    z_scaled = nt.nodes.new("ShaderNodeMath")
    z_scaled.operation = "MULTIPLY"
    z_scaled.inputs[1].default_value = 0.0085
    nt.links.new(sep_p.outputs["Z"], z_scaled.inputs[0])

    strata_warp = nt.nodes.new("ShaderNodeMath")
    strata_warp.operation = "MULTIPLY_ADD"
    strata_warp.inputs[1].default_value = 0.72
    nt.links.new(noise_macro.outputs["Fac"], strata_warp.inputs[0])
    nt.links.new(z_scaled.outputs["Value"], strata_warp.inputs[2])

    strata_frac = nt.nodes.new("ShaderNodeMath")
    strata_frac.operation = "FRACT"
    nt.links.new(strata_warp.outputs["Value"], strata_frac.inputs[0])

    mix_rock_n = nt.nodes.new("ShaderNodeMix")
    mix_rock_n.data_type = "FLOAT"
    mix_rock_n.inputs["Factor"].default_value = 0.58
    nt.links.new(strata_frac.outputs["Value"], mix_rock_n.inputs[2])
    nt.links.new(noise_geo.outputs["Fac"], mix_rock_n.inputs[3])

    ramp_rock = nt.nodes.new("ShaderNodeValToRGB")
    ramp_rock.color_ramp.elements[0].position = 0.18
    ramp_rock.color_ramp.elements[0].color = (0.26, 0.11, 0.06, 1.0)  # Deep ironstone shadow cliff
    e1 = ramp_rock.color_ramp.elements.new(0.50)
    e1.color = (0.50, 0.22, 0.12, 1.0)                                # Eroded red-terracotta sandstone
    ramp_rock.color_ramp.elements[2].position = 0.82
    ramp_rock.color_ramp.elements[2].color = (0.72, 0.42, 0.24, 1.0)  # Sun-bleached ochre ridge
    nt.links.new(mix_rock_n.outputs[0], ramp_rock.inputs["Fac"])

    # Slope-driven sand drift accumulation on mesa tops, ledges & basin floor
    n_pert = nt.nodes.new("ShaderNodeMath")
    n_pert.operation = "MULTIPLY_ADD"
    n_pert.inputs[1].default_value = 0.20
    nt.links.new(noise_geo.outputs["Fac"], n_pert.inputs[0])
    nt.links.new(sep_n.outputs["Z"], n_pert.inputs[2])

    mr_sand = nt.nodes.new("ShaderNodeMapRange")
    mr_sand.clamp = True
    mr_sand.inputs["From Min"].default_value = 0.80
    mr_sand.inputs["From Max"].default_value = 0.96
    mr_sand.inputs["To Min"].default_value = 0.0
    mr_sand.inputs["To Max"].default_value = 0.90
    nt.links.new(n_pert.outputs["Value"], mr_sand.inputs["Value"])

    # Warm sand with subtle wind-ripple variation
    mix_sand_col = nt.nodes.new("ShaderNodeMix")
    mix_sand_col.data_type = "RGBA"
    mix_sand_col.inputs[6].default_value = (0.66, 0.39, 0.21, 1.0)
    mix_sand_col.inputs[7].default_value = (0.80, 0.54, 0.32, 1.0)
    nt.links.new(noise_macro.outputs["Fac"], mix_sand_col.inputs["Factor"])

    mix_sand = nt.nodes.new("ShaderNodeMix")
    mix_sand.data_type = "RGBA"
    nt.links.new(mr_sand.outputs["Result"], mix_sand.inputs["Factor"])
    nt.links.new(ramp_rock.outputs["Color"], mix_sand.inputs[6])
    nt.links.new(mix_sand_col.outputs[2], mix_sand.inputs[7])

    # Warm desert atmospheric distance dust haze on distant mesas (Y > 450 m)
    mr_haze = nt.nodes.new("ShaderNodeMapRange")
    mr_haze.clamp = True
    mr_haze.inputs["From Min"].default_value = 420.0
    mr_haze.inputs["From Max"].default_value = 1850.0
    mr_haze.inputs["To Min"].default_value = 0.0
    mr_haze.inputs["To Max"].default_value = 0.44
    nt.links.new(sep_p.outputs["Y"], mr_haze.inputs["Value"])

    mix_haze = nt.nodes.new("ShaderNodeMix")
    mix_haze.data_type = "RGBA"
    mix_haze.inputs[7].default_value = (0.86, 0.66, 0.48, 1.0)
    nt.links.new(mr_haze.outputs["Result"], mix_haze.inputs["Factor"])
    nt.links.new(mix_sand.outputs[2], mix_haze.inputs[6])
    nt.links.new(mix_haze.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.90
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.78
    bump.inputs["Distance"].default_value = 4.5
    nt.links.new(noise_geo.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("kharis_terrain", mesh)
    bpy.context.scene.collection.objects.link(obj)


# ==============================================================================================
# Shot 1: All 30 Tier-1 Modular City Components Catalogue (`citymod_1_component_catalogue.jpg`)
# ==============================================================================================

def render_shot_1_component_catalogue(out_path: str) -> int:
    """Renders all 30 Tier-1 city components individually in a crisp 6x5 studio catalogue (1920x1080)."""
    clear_scene()
    lib = ComponentLibrary(load_textures=True)

    # Register clean unweathered satin-matte studio theme so every bevel & texture pops clearly!
    if "_studio_clean" not in CITY_THEMES:
        studio_t = dict(CITY_THEMES["vesper_highspire"])
        studio_t["weather_strength"] = 0.0
        CITY_THEMES["_studio_clean"] = studio_t

    _setup_studio_world_and_lights()
    floor_obj = _make_studio_floor(radius=140.0, z=-0.02)
    cam_obj, cam_data = configure_cycles(308, 180, samples=22, quality=90)
    bpy.context.scene.view_settings.exposure = 0.12

    W, H = 1920, 1080
    header_h = 42
    cols, rows = 6, 5
    pad = 8
    caption_h = 30
    tile_w = (W - (cols + 1) * pad) // cols  # 310
    tile_h = (H - header_h - (rows + 1) * pad) // rows - caption_h  # 169

    canvas = np.full((H, W, 3), (0.045, 0.055, 0.072), dtype=np.float32)
    canvas[0:header_h, :, :] = (0.055, 0.072, 0.102)
    canvas[header_h - 2:header_h, :, :] = (0.18, 0.62, 0.84)
    draw_text(
        canvas, 14, 14,
        f"TIER-1 MODULAR CITY COMPONENT LIBRARY ({len(CITY_COMPONENTS)} SNAPPABLE PARTS | 8.0M/4.0M GRID | 2K PBR)",
        (0.92, 0.96, 1.0), scale=2,
    )

    cat_colors = {
        "Street & Podium":           (0.38, 0.78, 1.00),
        "Tower Structural & Facade": (1.00, 0.76, 0.36),
        "Tower Crowns & Domes":      (0.56, 0.92, 0.64),
        "Walkable Civic Interior":   (0.84, 0.64, 1.00),
    }

    tmp_png = os.path.join(CITY_MOD_OUT_DIR, "_tmp_comp_tile.png")
    part_names = list(CITY_COMPONENTS.keys())

    for idx, pname in enumerate(part_names):
        spec = CITY_COMPONENTS[pname]
        inst = lib.spawn(pname, None, (0.0, 0.0, 0.0), yaw_deg=0.0, theme="_studio_clean")
        bmin, bmax = _hierarchy_bounds(inst)
        center = (bmin + bmax) * 0.5
        dims = bmax - bmin
        floor_obj.location = Vector((0.0, 0.0, bmin.z - 0.02))

        # Per-component optimal 3/4 camera angle (+Y is front for facades/lobbies/hangars!)
        if pname == "cc_crown_helipad_deck":
            az_deg, el_deg, d_mult = 32.0, 46.0, 1.38
        elif pname in ("cc_plaza_plinth_8m", "cc_setback_ledge", "cc_dome_apex_oculus"):
            az_deg, el_deg, d_mult = 36.0, 32.0, 1.42
        elif pname in ("cc_skywalk_span", "cc_viaduct_deck"):
            az_deg, el_deg, d_mult = 28.0, 24.0, 1.32
        elif pname == "cc_dome_rib_sector":
            az_deg, el_deg, d_mult = 55.0, 24.0, 1.38
        elif pname == "cc_crown_sovereign_fin":
            az_deg, el_deg, d_mult = 62.0, 14.0, 1.14
        elif pname == "cc_crown_spire_mast":
            az_deg, el_deg, d_mult = 38.0, 14.0, 1.12
        elif pname == "cc_int_atrium_column":
            az_deg, el_deg, d_mult = 36.0, 16.0, 1.18
        else:
            az_deg, el_deg, d_mult = 32.0, 22.0, 1.38

        cam_data.lens = 45.0
        aspect = tile_w / float(tile_h)
        fov_h = 2.0 * math.atan(18.0 / cam_data.lens)
        fov_v = 2.0 * math.atan(math.tan(fov_h * 0.5) / max(aspect, 0.5))
        half_z = dims.z * 0.52
        half_xy = math.hypot(dims.x, dims.y) * 0.44
        dist = max(half_z / math.tan(fov_v * 0.5), half_xy / math.tan(fov_h * 0.5)) * d_mult

        az, el = math.radians(az_deg), math.radians(el_deg)
        vdir = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))).normalized()
        eye = center + vdir * dist
        aim_camera(cam_obj, cam_data, eye=tuple(eye), target=tuple(center), lens=45.0, clip_end=4000.0)

        px = _render_tile_to_array(tile_w, tile_h, tmp_png)
        bpy.data.objects.remove(inst, do_unlink=True)

        r = idx // cols
        c = idx % cols
        dx = pad + c * (tile_w + pad)
        dy = header_h + pad + r * (tile_h + caption_h + pad)
        canvas[dy:dy + tile_h, dx:dx + tile_w, :] = px

        # Crisp dark caption bar underneath each component tile
        canvas[dy + tile_h:dy + tile_h + caption_h, dx:dx + tile_w, :] = (0.075, 0.092, 0.120)
        cc = cat_colors.get(spec["category"], (0.8, 0.85, 0.9))
        tris = lib.tris.get(pname, 0)
        draw_text(canvas, dx + 6, dy + tile_h + 4, f"{idx + 1:02d} {spec['category'].upper()} ({tris}T)", cc, scale=1)
        draw_text(canvas, dx + 6, dy + tile_h + 16, pname, (0.95, 0.97, 1.0), scale=1)

    if os.path.exists(tmp_png):
        os.remove(tmp_png)
    return save_canvas_jpeg(canvas, out_path, quality=90)


# ==============================================================================================
# Shot 2: 6 Totally Distinct Buildings From The Same Components (`citymod_2_building_variety.jpg`)
# ==============================================================================================

def render_shot_2_building_variety(out_path: str) -> Tuple[int, List[dict]]:
    """Renders 6 radically different skyscrapers & civic hubs in a 3x2 studio showcase (1280x720),
    each assembled 100% by instancing the exact same Tier-1 component library!"""
    clear_scene()
    lib = ComponentLibrary(load_textures=True)
    if "_studio_clean" not in CITY_THEMES:
        studio_t = dict(CITY_THEMES["vesper_highspire"])
        studio_t["weather_strength"] = 0.0
        CITY_THEMES["_studio_clean"] = studio_t

    _setup_studio_world_and_lights()
    floor_obj = _make_studio_floor(radius=2400.0, z=-0.05)
    cam_obj, cam_data = configure_cycles(418, 316, samples=28, quality=90)
    bpy.context.scene.view_settings.exposure = 0.08

    W, H = 1280, 720
    header_h = 36
    cols, rows = 3, 2
    pad = 8
    caption_h = 34
    tile_w = (W - (cols + 1) * pad) // cols  # 416
    tile_h = (H - header_h - (rows + 1) * pad) // rows - caption_h  # 296

    canvas = np.full((H, W, 3), (0.042, 0.052, 0.070), dtype=np.float32)
    canvas[0:header_h, :, :] = (0.052, 0.070, 0.102)
    canvas[header_h - 2:header_h, :, :] = (0.18, 0.62, 0.84)
    draw_text(
        canvas, 14, 11,
        "6 DISTINCT BUILDINGS ASSEMBLED 100% FROM THE SAME 30 TIER-1 MODULAR COMPONENTS",
        (0.92, 0.96, 1.0), scale=2,
    )

    # Showcase 6 distinct recipes — each tightly hero-framed!
    showcase = [
        ("sovereign_hero_spire",    "_studio_clean",     -34.0, 15.0, 1.12),
        ("stepped_corporate_tower", "_studio_clean",     -36.0, 24.0, 1.24),
        ("louvered_blade_tower",    "kharis_sunreach",   -38.0, 20.0, 1.22),
        ("needle_obs_tower",        "_studio_clean",     -30.0, 14.0, 1.10),
        ("civic_dome_transit_hub",  "pelagos_tidewatch", -36.0, 32.0, 1.32),
        ("terraced_plaza_block",    "arden_meridian",    -28.0, 26.0, 1.28),
    ]

    tmp_png = os.path.join(CITY_MOD_OUT_DIR, "_tmp_bldg_tile.png")
    building_stats: List[dict] = []

    for idx, (rname, theme_key, az_deg, el_deg, d_mult) in enumerate(showcase):
        root, stats = assemble_building(lib, rname, theme=theme_key, location=(0.0, 0.0, 0.0))
        building_stats.append(stats)

        bmin, bmax = _hierarchy_bounds(root)
        center = (bmin + bmax) * 0.5
        dims = bmax - bmin
        floor_obj.location = Vector((0.0, 0.0, bmin.z - 0.04))

        cam_data.lens = 40.0
        aspect = tile_w / float(tile_h)
        fov_h = 2.0 * math.atan(18.0 / cam_data.lens)
        fov_v = 2.0 * math.atan(math.tan(fov_h * 0.5) / max(aspect, 0.5))
        half_z = dims.z * 0.52
        half_xy = math.hypot(dims.x, dims.y) * 0.44
        dist = max(half_z / math.tan(fov_v * 0.5), half_xy / math.tan(fov_h * 0.5)) * d_mult

        # View from -Y front hemisphere (where grand lobby arches & stairs face!)
        az, el = math.radians(az_deg), math.radians(el_deg)
        vdir = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))).normalized()
        eye = center + vdir * dist
        aim_camera(cam_obj, cam_data, eye=tuple(eye), target=tuple(center), lens=40.0, clip_end=6000.0)

        px = _render_tile_to_array(tile_w, tile_h, tmp_png)

        # Clean up this building's instances before next panel
        to_del = []
        stack = [root]
        while stack:
            o = stack.pop()
            to_del.append(o)
            stack.extend(o.children)
        for o in to_del:
            bpy.data.objects.remove(o, do_unlink=True)

        r = idx // cols
        c = idx % cols
        dx = pad + c * (tile_w + pad)
        dy = header_h + pad + r * (tile_h + caption_h + pad)
        canvas[dy:dy + tile_h, dx:dx + tile_w, :] = px

        canvas[dy + tile_h:dy + tile_h + caption_h, dx:dx + tile_w, :] = (0.068, 0.086, 0.114)
        theme_tag = "VESPER" if theme_key == "_studio_clean" else theme_key.split("_")[0].upper()
        draw_text(
            canvas, dx + 8, dy + tile_h + 5,
            f"0{idx + 1} {stats['label']} ({theme_tag})",
            (0.95, 0.98, 1.0), scale=1,
        )
        draw_text(
            canvas, dx + 8, dy + tile_h + 19,
            f"{stats['total_instances']} INSTANCES | {stats['unique_components']} UNIQUE PARTS | {int(round(stats['height_m']))}M TALL",
            (0.46, 0.84, 0.98), scale=1,
        )

    if os.path.exists(tmp_png):
        os.remove(tmp_png)
    return save_canvas_jpeg(canvas, out_path, quality=90), building_stats


# ==============================================================================================
# Shot 3: Highspire (Vesper) Snowy Neo-Arctic City District (`citymod_3_vesper_snow_district.jpg`)
# ==============================================================================================

def render_shot_3_vesper_district(out_path: str) -> Tuple[int, dict]:
    clear_scene()
    lib = ComponentLibrary(load_textures=True)
    _, dstats = assemble_district(lib, VESPER_DISTRICT_LAYOUT, theme_override="vesper_highspire")

    build_vesper_alpine_environment()
    add_light("VesperSun",  "SUN", ( 280, -320, 185), energy=5.6, color=(1.00, 0.88, 0.72), rot_deg=(66.0, 12.0, -44.0), angle_deg=1.4)
    add_light("VesperFill", "SUN", (-220,  200, 180), energy=1.05, color=(0.56, 0.78, 1.00), rot_deg=(48.0, -14.0, 136.0), angle_deg=16.0)

    cam_obj, cam_data = configure_cycles(1280, 720, samples=44, quality=88)
    bpy.context.scene.view_settings.exposure = -0.10
    aim_camera(cam_obj, cam_data, eye=(-162.0, -268.0, 118.0), target=(2.0, 6.0, 44.0), lens=24.0)

    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return os.path.getsize(out_path), dstats


# ==============================================================================================
# Shot 4: Sunreach (Kharis) Terracotta Desert City District (`citymod_4_kharis_desert_district.jpg`)
# ==============================================================================================

def render_shot_4_kharis_district(out_path: str) -> Tuple[int, dict]:
    clear_scene()
    lib = ComponentLibrary(load_textures=True)
    _, dstats = assemble_district(lib, KHARIS_DISTRICT_LAYOUT, theme_override="kharis_sunreach")

    build_kharis_desert_environment()
    # Warm golden desert sunlight casting rich crisp louver shadows + dusty sky bounce
    add_light("KharisSun",  "SUN", ( 310, -280, 195), energy=6.4, color=(1.00, 0.84, 0.62), rot_deg=(62.0, 16.0, -52.0), angle_deg=1.1)
    add_light("KharisFill", "SUN", (-240,  190, 165), energy=1.15, color=(0.86, 0.68, 0.54), rot_deg=(50.0, -12.0, 132.0), angle_deg=18.0)

    cam_obj, cam_data = configure_cycles(1280, 720, samples=44, quality=88)
    bpy.context.scene.view_settings.exposure = -0.14
    aim_camera(cam_obj, cam_data, eye=(160.0, -264.0, 114.0), target=(-2.0, 6.0, 44.0), lens=24.0)

    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return os.path.getsize(out_path), dstats


# ==============================================================================================
# Shot 5: Walkable Modular Civic Interior Concourse (`citymod_5_interior_concourse.jpg`)
# ==============================================================================================

def render_shot_5_interior_concourse(out_path: str) -> Tuple[int, dict]:
    clear_scene()
    lib = ComponentLibrary(load_textures=True)

    # Use clean unweathered interior theme so snow doesn't appear inside the vaulted lobby!
    if "_vesper_interior" not in CITY_THEMES:
        int_t = dict(CITY_THEMES["vesper_highspire"])
        int_t["weather_strength"] = 0.0
        CITY_THEMES["_vesper_interior"] = int_t

    _, istats = assemble_concourse_interior(lib, theme="_vesper_interior", location=(0.0, 0.0, 0.0))

    # Add real snowy Vesper outdoor plaza & modular skyline right outside the grand +Y glazed lobby arch!
    build_vesper_alpine_environment()
    assemble_building(lib, "civic_dome_transit_hub", theme="vesper_highspire", location=(0.0, 56.0, 0.0), yaw_deg=0.0)
    assemble_building(lib, "stepped_corporate_tower", theme="vesper_highspire", location=(-44.0, 92.0, 0.0), yaw_deg=18.0)
    assemble_building(lib, "needle_obs_tower", theme="vesper_highspire", location=(38.0, 98.0, 0.0), yaw_deg=-22.0)

    # Outdoor polar sun raking diagonally through the grand lobby arch & skylight!
    add_light("PolarSun", "SUN", (180, 260, 140), energy=5.2, color=(1.00, 0.88, 0.72), rot_deg=(64.0, 10.0, 152.0), angle_deg=1.6)

    # Warm balanced architectural interior lighting (visible_glossy=False -> zero fake light squares!)
    add_light("AtriumKey1", "AREA", (0.0, -5.0, 9.2),  energy=5200.0, color=(1.00, 0.88, 0.70), size=7.0, visible_glossy=False)
    add_light("AtriumKey2", "AREA", (0.0,  5.5, 9.2),  energy=5800.0, color=(1.00, 0.90, 0.74), size=7.0, visible_glossy=False)
    add_light("HoloAccent", "POINT", (0.0, 2.5, 5.4),  energy=1600.0, color=(0.24, 0.88, 1.00), size=1.4, visible_glossy=False)
    add_light("MezzWest",   "POINT", (-9.4, -2.0, 6.4), energy=1200.0, color=(1.00, 0.86, 0.68), size=1.5, visible_glossy=False)
    add_light("MezzEast",   "POINT", ( 9.4, -2.0, 6.4), energy=1200.0, color=(1.00, 0.86, 0.68), size=1.5, visible_glossy=False)

    # 1.8m human scale figures walking through the concourse & across the mezzanine balcony!
    for loc, yaw in (
        ((-2.6, -2.2, 0.0),   24.0),
        (( 3.4,  0.4, 0.0),  -38.0),
        ((-1.8,  8.6, 0.0),   12.0),
        (( 8.6, -1.2, 3.62), -90.0),
        ((-8.6,  2.8, 3.62),  90.0),
    ):
        add_scale_figure(loc, yaw_deg=yaw)

    cam_obj, cam_data = configure_cycles(1280, 720, samples=48, quality=88)
    bpy.context.scene.view_settings.exposure = -0.08
    aim_camera(cam_obj, cam_data, eye=(-4.4, -11.8, 2.25), target=(0.4, 14.0, 3.65), lens=20.0)

    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return os.path.getsize(out_path), istats


# ==============================================================================================
# Main Driver
# ==============================================================================================

def main() -> dict:
    t0 = time.time()
    os.makedirs(CITY_MOD_OUT_DIR, exist_ok=True)

    # 1. Export all 30 individual Tier-1 modular city GLBs + collision GLBs + city_components.json
    cat = None
    if "--skip-export" not in sys.argv:
        cat = export_all_city_components(out_dir=CITY_MOD_OUT_DIR, load_textures=False)

    renders: Dict[str, int] = {}

    print("[city_modular] Rendering 1/5: citymod_1_component_catalogue.jpg (30 Tier-1 parts)...", flush=True)
    p1 = os.path.join(CITY_MOD_OUT_DIR, "citymod_1_component_catalogue.jpg")
    renders["citymod_1_component_catalogue.jpg"] = render_shot_1_component_catalogue(p1)

    print("[city_modular] Rendering 2/5: citymod_2_building_variety.jpg (6 distinct modular buildings)...", flush=True)
    p2 = os.path.join(CITY_MOD_OUT_DIR, "citymod_2_building_variety.jpg")
    renders["citymod_2_building_variety.jpg"], bldg_stats = render_shot_2_building_variety(p2)

    print("[city_modular] Rendering 3/5: citymod_3_vesper_snow_district.jpg (Highspire snowy district)...", flush=True)
    p3 = os.path.join(CITY_MOD_OUT_DIR, "citymod_3_vesper_snow_district.jpg")
    renders["citymod_3_vesper_snow_district.jpg"], vesper_stats = render_shot_3_vesper_district(p3)

    print("[city_modular] Rendering 4/5: citymod_4_kharis_desert_district.jpg (Sunreach desert district)...", flush=True)
    p4 = os.path.join(CITY_MOD_OUT_DIR, "citymod_4_kharis_desert_district.jpg")
    renders["citymod_4_kharis_desert_district.jpg"], kharis_stats = render_shot_4_kharis_district(p4)

    print("[city_modular] Rendering 5/5: citymod_5_interior_concourse.jpg (Walkable modular concourse)...", flush=True)
    p5 = os.path.join(CITY_MOD_OUT_DIR, "citymod_5_interior_concourse.jpg")
    renders["citymod_5_interior_concourse.jpg"], interior_stats = render_shot_5_interior_concourse(p5)

    elapsed = round(time.time() - t0, 2)
    summary = {
        "elapsed_s": elapsed,
        "component_count": len(CITY_COMPONENTS),
        "building_variety": bldg_stats,
        "vesper_district": vesper_stats,
        "kharis_district": kharis_stats,
        "interior_concourse": interior_stats,
        "renders": renders,
    }
    summary_path = os.path.join(CITY_MOD_OUT_DIR, "city_modular_summary.json")
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)

    print("=== CITY_MODULAR_SUMMARY_START ===", flush=True)
    print(json.dumps(summary, indent=2), flush=True)
    print("=== CITY_MODULAR_SUMMARY_END ===", flush=True)
    return summary


if __name__ == "__main__":
    main()

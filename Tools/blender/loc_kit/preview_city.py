"""Export & Cycles Beauty Render Driver for Pillar 2C Hero City Architectural Kit.

Run on AWS Cloud Blender worker:
    python3 Tools/cloud_blender.py blender Tools/blender/loc_kit/preview_city.py \
      --sync-in SourceAssets/generated/location_textures \
      --sync-out SourceAssets/generated/loc_kit/city

Exports into SourceAssets/generated/loc_kit/city/:
    - 7 individual visual GLBs (<name>.glb) + 7 collision GLBs (<name>_c.glb)
    - city_skyline_demo.glb (full ~650 m assembled snowy skyline)
    - city_kit.json (bounds, triangles, materials, Tier-1 parts, sockets, interior_bounds, snow_roof_masks)
    - 4 crisp 1280x720 Cycles beauty JPEGs:
        1. city_1_skyline_aerial.jpg
        2. city_2_hero_spire_plaza.jpg
        3. city_3_lobby_interior.jpg
        4. city_4_kit_catalogue.jpg
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from typing import Dict, List, Tuple

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PARENT_DIR = os.path.dirname(SCRIPT_DIR)
PROJECT_ROOT = os.path.dirname(os.path.dirname(PARENT_DIR))
for p in (SCRIPT_DIR, PARENT_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

import city as city_kit  # noqa: E402

CITY_OUT = os.path.join(PROJECT_ROOT, "SourceAssets", "generated", "loc_kit", "city")


# ---------------------------------------------------------------------------
# Minimal 5x7 Pixel Font (Zero External Deps — Pure Numpy Studio Labels!)
# ---------------------------------------------------------------------------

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
    "W": ("10001", "10001", "10001", "10001", "10101", "11011", "10001"),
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
    ",": ("00000", "00000", "00000", "00000", "00100", "00100", "01000"),
    ":": ("00000", "00100", "00100", "00000", "00100", "00100", "00000"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def draw_text(img: np.ndarray, x: int, y: int, text: str, color: Tuple[float, float, float], scale: int = 1) -> None:
    """Draws crisp bitmap text into an (H, W, 3) top-down float32 image."""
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


# ---------------------------------------------------------------------------
# GLB Export & Cycles Rendering Utilities
# ---------------------------------------------------------------------------

def export_objects_glb(objs: List[bpy.types.Object], filepath: str) -> None:
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.hide_viewport = False
        o.select_set(True)
    if objs:
        bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_image_format="NONE",
        export_yup=True,
        export_normals=True,
        export_texcoords=True,
        export_materials="EXPORT",
    )


def export_hierarchy_glb(root: bpy.types.Object, filepath: str) -> None:
    objs = [root]
    queue = [root]
    while queue:
        cur = queue.pop()
        for ch in cur.children:
            objs.append(ch)
            queue.append(ch)
    export_objects_glb(objs, filepath)


def configure_cycles(
    res_x: int = 1280,
    res_y: int = 720,
    samples: int = 44,
    quality: int = 88,
) -> Tuple[bpy.types.Object, bpy.types.Camera]:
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
        cam_data = bpy.data.cameras.new("PreviewCamera")
        cam_obj = bpy.data.objects.new("PreviewCamera", cam_data)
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
    clip_start: float = 0.25,
    clip_end: float = 25000.0,
    roll_deg: float = 0.0,
) -> None:
    cam_obj.location = Vector(eye)
    direction = Vector(target) - Vector(eye)
    quat = direction.to_track_quat("-Z", "Y")
    if abs(roll_deg) > 1e-4:
        quat = quat @ Euler((0.0, 0.0, math.radians(roll_deg)), "XYZ").to_quaternion()
    cam_obj.rotation_euler = quat.to_euler()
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
    bpy.context.scene.collection.objects.link(lobj)
    return lobj


def add_scale_figure(
    loc: Tuple[float, float, float],
    yaw_deg: float = 0.0,
    color: Tuple[float, float, float] = (0.14, 0.20, 0.28),
) -> bpy.types.Object:
    """1.8 m stylized human scale silhouette for walkable interiors (render-only)."""
    bm = bmesh.new()
    parts = [
        ((-0.11, -0.17, 0.00), (0.11, -0.04, 0.86)),
        ((-0.11, 0.04, 0.00), (0.11, 0.17, 0.86)),
        ((-0.13, -0.21, 0.86), (0.13, 0.21, 1.48)),
        ((-0.07, -0.29, 0.88), (0.07, -0.21, 1.44)),
        ((-0.07, 0.21, 0.88), (0.07, 0.29, 1.44)),
        ((-0.10, -0.10, 1.52), (0.11, 0.10, 1.78)),
    ]
    for lo, hi in parts:
        c = ((lo[0] + hi[0]) * 0.5, (lo[1] + hi[1]) * 0.5, (lo[2] + hi[2]) * 0.5)
        s = (hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2])
        m = Matrix.Translation(Vector(c)) @ Matrix.Diagonal((s[0], s[1], s[2], 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    mesh = bpy.data.meshes.new("scale_figure")
    bm.to_mesh(mesh)
    bm.free()
    mat = bpy.data.materials.new("scale_figure_mat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.42
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("scale_figure", mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    bpy.context.scene.collection.objects.link(obj)
    return obj


def render_to_jpeg(path: str, max_bytes: int = 980_000) -> int:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    scene = bpy.context.scene
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    size = os.path.getsize(path)
    if size > max_bytes:
        scene.render.image_settings.quality = 74
        bpy.ops.render.render(write_still=True)
        size = os.path.getsize(path)
        scene.render.image_settings.quality = 88
    return size


# ---------------------------------------------------------------------------
# High-Resolution Ridged-Multifractal Alpine Mountain Range & Polar Sky
# ---------------------------------------------------------------------------

def _ridged_fbm(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Fast vectorized multi-octave ridged alpine noise for craggy glaciated mountain peaks."""
    acc = np.zeros_like(x, dtype=np.float64)
    amp = 1.0
    freq = 1.0
    weight = np.ones_like(x, dtype=np.float64)
    # Deterministic rotated octaves to break any axis-aligned grid patterns
    angles = (0.37, 1.18, 2.09, 2.84, 0.78, 1.62)
    for ang in angles:
        ca, sa = math.cos(ang), math.sin(ang)
        rx = (x * ca - y * sa) * freq
        ry = (x * sa + y * ca) * freq
        # Crisp ridged harmonic wave combination
        n = 0.55 * np.sin(rx + 0.7 * np.cos(ry * 1.13)) + 0.45 * np.cos(ry * 0.91 - 0.6 * np.sin(rx * 1.27))
        ridge = 1.0 - np.abs(n)
        ridge = ridge * ridge * weight
        weight = np.clip(ridge * 1.6, 0.25, 1.0)
        acc += ridge * amp
        freq *= 2.04
        amp *= 0.48
    return acc


def build_alpine_mountain_backdrop() -> List[bpy.types.Object]:
    """High-resolution 200x200 eroded alpine granite & snow mountain range + atmospheric mist shading."""
    nx, ny = 200, 200
    xs = np.linspace(-2600.0, 2600.0, nx)
    ys = np.linspace(-950.0, 3200.0, ny)
    gx, gy = np.meshgrid(xs, ys)

    # Smooth valley apron around city plateau (x in [-420, 420], y in [-350, 280])
    # Rising sharply into dramatic surrounding alpine peaks on north/east/west!
    north_ramp = np.clip((gy - 290.0) / 1450.0, 0.0, 1.35)
    flank_ramp = np.clip((np.abs(gx) - 520.0) / 1400.0, 0.0, 1.15) * np.clip((gy + 120.0) / 700.0, 0.0, 1.0)
    mask = np.maximum(north_ramp ** 1.25, flank_ramp ** 1.35 * 0.78)

    # Ridged multifractal alpine peaks (zero smooth low-poly cones!)
    ridged = _ridged_fbm(gx * 0.0021 + 1.4, gy * 0.0021 - 0.8)
    crags = _ridged_fbm(gx * 0.0072 - 3.1, gy * 0.0072 + 2.2)

    # Hero alpine peaks framing left, center-rear, and right behind the Hero Spire (crisp jagged silhouettes!)
    peak_w = np.exp(-((gx + 820.0) ** 2 / (540.0 ** 2) + (gy - 1180.0) ** 2 / (520.0 ** 2))) * 490.0
    peak_c = np.exp(-((gx - 180.0) ** 2 / (580.0 ** 2) + (gy - 1580.0) ** 2 / (560.0 ** 2))) * 540.0
    peak_e = np.exp(-((gx - 1080.0) ** 2 / (560.0 ** 2) + (gy - 1220.0) ** 2 / (540.0 ** 2))) * 510.0

    gz = -7.8 + mask * (120.0 + 360.0 * ridged + 115.0 * crags) + (peak_w + peak_c + peak_e) * (0.42 + 0.58 * ridged)
    # Keep frozen foreground bay flat below -7.8 m
    bay_flat = np.clip((gy + 200.0) / 180.0, 0.0, 1.0)
    gz = np.where(gy < -200.0, -8.2 + np.maximum(0.0, (np.abs(gx) - 560.0) * 0.04) * crags, -7.8 + (gz + 7.8) * bay_flat)

    verts = np.stack([gx, gy, gz], axis=-1).reshape(-1, 3)
    idx_grid = np.arange(nx * ny, dtype=np.int32).reshape(ny, nx)
    v00 = idx_grid[:-1, :-1].ravel()
    v10 = idx_grid[:-1, 1:].ravel()
    v11 = idx_grid[1:, 1:].ravel()
    v01 = idx_grid[1:, :-1].ravel()
    faces = np.stack([v00, v10, v11, v01], axis=-1)

    mesh = bpy.data.meshes.new("alpine_mountains")
    mesh.from_pydata(verts.tolist(), [], faces.tolist())
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()

    # Photorealistic Alpine Granite Cliffs + Wind-Scoured Snow Ridges + Distance Aerial Mist Shader!
    mat = bpy.data.materials.new("alpine_granite_snow_mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Fine rocky strata detail & micro-bump
    noise_rock = nt.nodes.new("ShaderNodeTexNoise")
    noise_rock.inputs["Scale"].default_value = 0.018
    noise_rock.inputs["Detail"].default_value = 10.0
    noise_rock.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], noise_rock.inputs["Vector"])

    # Slope-driven Granite vs Snow mask (perturbed by noise so snow drifts organically into gullies!)
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    add_pert = nt.nodes.new("ShaderNodeMath")
    add_pert.operation = "ADD"
    mul_n = nt.nodes.new("ShaderNodeMath")
    mul_n.operation = "MULTIPLY"
    mul_n.inputs[1].default_value = 0.22
    nt.links.new(noise_rock.outputs["Fac"], mul_n.inputs[0])
    nt.links.new(sep_n.outputs["Z"], add_pert.inputs[0])
    nt.links.new(mul_n.outputs["Value"], add_pert.inputs[1])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.78
    ramp.color_ramp.elements[0].color = (0.07, 0.11, 0.17, 1.0)  # Deep dark alpine granite cliff faces
    e1 = ramp.color_ramp.elements.new(0.86)
    e1.color = (0.28, 0.36, 0.46, 1.0)  # Frosted slate scree
    ramp.color_ramp.elements[2].position = 0.93
    ramp.color_ramp.elements[2].color = (0.90, 0.94, 0.99, 1.0)  # Crisp bright snow ridges
    nt.links.new(add_pert.outputs["Value"], ramp.inputs["Fac"])

    # Height-attenuated glacial valley mist (thickest in low valleys behind towers, clear at high jagged peaks!)
    sep_pos = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])
    mist_dist = nt.nodes.new("ShaderNodeMapRange")
    mist_dist.clamp = True
    mist_dist.inputs["From Min"].default_value = 380.0
    mist_dist.inputs["From Max"].default_value = 1800.0
    mist_dist.inputs["To Min"].default_value = 0.0
    mist_dist.inputs["To Max"].default_value = 0.42
    nt.links.new(sep_pos.outputs["Y"], mist_dist.inputs["Value"])

    mist_alt = nt.nodes.new("ShaderNodeMapRange")
    mist_alt.clamp = True
    mist_alt.inputs["From Min"].default_value = 40.0
    mist_alt.inputs["From Max"].default_value = 340.0
    mist_alt.inputs["To Min"].default_value = 1.0
    mist_alt.inputs["To Max"].default_value = 0.25
    nt.links.new(sep_pos.outputs["Z"], mist_alt.inputs["Value"])

    mist_fac = nt.nodes.new("ShaderNodeMath")
    mist_fac.operation = "MULTIPLY"
    nt.links.new(mist_dist.outputs["Result"], mist_fac.inputs[0])
    nt.links.new(mist_alt.outputs["Result"], mist_fac.inputs[1])

    mix_mist = nt.nodes.new("ShaderNodeMix")
    mix_mist.data_type = "RGBA"
    mix_mist.inputs[7].default_value = (0.72, 0.82, 0.94, 1.0)  # Cool glacial valley mist
    nt.links.new(mist_fac.outputs["Value"], mix_mist.inputs["Factor"])
    nt.links.new(ramp.outputs["Color"], mix_mist.inputs[6])
    nt.links.new(mix_mist.outputs[2], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.72
    bump.inputs["Distance"].default_value = 6.0
    nt.links.new(noise_rock.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Roughness"].default_value = 0.78
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mesh.materials.append(mat)

    obj = bpy.data.objects.new("alpine_mountains", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return [obj]


def setup_polar_sky_world(strength: float = 0.95) -> None:
    scene = bpy.context.scene
    world = bpy.data.worlds.new("HighspirePolarSky")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.96, 0.79, 0.62, 1.0)  # Golden polar horizon warmth
    e1 = ramp.color_ramp.elements.new(0.08)
    e1.color = (0.66, 0.79, 0.92, 1.0)  # Glacial arctic mist band
    ramp.color_ramp.elements[2].position = 0.38
    ramp.color_ramp.elements[2].color = (0.11, 0.25, 0.49, 1.0)  # Deep high-altitude cobalt zenith
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    scene.world = world


# ---------------------------------------------------------------------------
# Shot 4: Clean 7-Module Studio Catalogue Sheet (`city_4_kit_catalogue.jpg`)
# ---------------------------------------------------------------------------

def render_kit_catalogue(
    kit: Dict[str, Tuple[bpy.types.Object, bpy.types.Object, dict]],
    out_path: str,
) -> int:
    """Renders each of the 7 Tier-2 modules in a crisp studio environment and composites a
    clean 1280x720 labeled showcase sheet (4 tall towers top row, 3 civic/transit/hangar bottom row)."""
    # Hide everything currently in scene
    prev_hidden = {}
    for obj in bpy.context.scene.objects:
        prev_hidden[obj.name] = (obj.hide_viewport, obj.hide_render)
        obj.hide_viewport = True
        obj.hide_render = True

    # Build clean dark-slate studio environment
    world = bpy.data.worlds.new("StudioCatalogueWorld")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.045, 0.062, 0.088, 1.0)
    bg.inputs["Strength"].default_value = 0.85
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    bpy.context.scene.world = world

    # Large dark studio turntable floor disk
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=420.0, radius2=420.0, depth=1.0)
    fl_mesh = bpy.data.meshes.new("studio_floor")
    bm.to_mesh(fl_mesh)
    bm.free()
    fl_mat = bpy.data.materials.new("studio_floor_mat")
    fl_mat.use_nodes = True
    bsdf = fl_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.075, 0.095, 0.125, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.34
        bsdf.inputs["Metallic"].default_value = 0.12
    fl_mesh.materials.append(fl_mat)
    fl_obj = bpy.data.objects.new("studio_floor", fl_mesh)
    fl_obj.location = Vector((0.0, 0.0, -2.5))
    bpy.context.scene.collection.objects.link(fl_obj)

    # Studio 3-point architectural lighting
    s_key = add_light("StudioKey", "SUN", (200.0, -220.0, 260.0), energy=4.8, color=(1.0, 0.94, 0.86), rot_deg=(54.0, 12.0, -40.0), angle_deg=3.0)
    s_fill = add_light("StudioFill", "SUN", (-200.0, -140.0, 160.0), energy=1.35, color=(0.64, 0.82, 1.0), rot_deg=(48.0, -14.0, 52.0), angle_deg=18.0)
    s_rim = add_light("StudioRim", "SUN", (-140.0, 240.0, 180.0), energy=1.65, color=(0.82, 0.92, 1.0), rot_deg=(52.0, 10.0, 148.0), angle_deg=8.0)

    cam_obj, cam_data = configure_cycles(320, 360, samples=28, quality=92)
    bpy.context.scene.view_settings.exposure = 0.05

    # Panel specs: (asset_name, label, (tile_w, tile_h), (dest_x, dest_y), yaw_bias_deg, elev_factor, dist_factor)
    W, H = 1280, 720
    header_h = 34
    top_h = 344
    bot_h = H - header_h - top_h  # 342
    panels = [
        ("city_hero_spire",       "01 HERO SPIRE",       (320, top_h), (0,   header_h),        -34.0, 0.28, 1.38),
        ("city_tower_tapered",    "02 TOWER TAPERED",    (320, top_h), (320, header_h),        -36.0, 0.30, 1.36),
        ("city_tower_blade",      "03 TOWER BLADE",      (320, top_h), (640, header_h),        -48.0, 0.28, 1.36),
        ("city_needle_spire",     "04 NEEDLE SPIRE",     (320, top_h), (960, header_h),        -28.0, 0.26, 1.32),
        ("city_plaza_dome",       "05 PLAZA DOME",       (426, bot_h), (0,   header_h + top_h), -35.0, 0.42, 1.32),
        ("city_transit_viaduct",  "06 TRANSIT VIADUCT",  (428, bot_h), (426, header_h + top_h), -52.0, 0.36, 1.30),
        ("city_spaceport_hangar", "07 SPACEPORT HANGAR", (426, bot_h), (854, header_h + top_h), -32.0, 0.36, 1.34),
    ]

    canvas = np.full((H, W, 3), (0.04, 0.055, 0.078), dtype=np.float32)
    # Top header banner
    canvas[0:header_h, :, :] = (0.055, 0.075, 0.108)
    canvas[header_h - 2:header_h, :, :] = (0.18, 0.58, 0.78)
    draw_text(canvas, 14, 10, "TIER-2 HERO CITY ARCHITECTURAL KIT CATALOGUE (7 MODULES | 2K PBR + TIER-1 COMPOSED)", (0.86, 0.94, 1.0), scale=2)

    tmp_png = os.path.join(CITY_OUT, "_tmp_panel.png")
    scene = bpy.context.scene
    scene.render.image_settings.file_format = "PNG"

    for asset_name, label, (tw, th), (dx, dy), yaw_deg, elev_fac, dist_fac in panels:
        vis_obj, _, meta = kit[asset_name]
        vis_obj.hide_viewport = False
        vis_obj.hide_render = False

        bmin = Vector(meta["bounds"]["min"])
        bmax = Vector(meta["bounds"]["max"])
        center = (bmin + bmax) * 0.5
        dims = bmax - bmin
        fl_obj.location = Vector((0.0, 0.0, bmin.z - 0.5))

        # Fit bounding sphere tightly to camera FOV for exact studio framing
        scene.render.resolution_x = tw
        scene.render.resolution_y = th
        cam_data.lens = 42.0
        aspect = tw / float(th)
        fov_h = 2.0 * math.atan(18.0 / cam_data.lens)
        fov_v = 2.0 * math.atan(math.tan(fov_h * 0.5) / max(aspect, 0.5))

        # Effective half-height and half-width in view plane
        half_z = dims.z * 0.52
        half_xy = math.hypot(dims.x, dims.y) * 0.42
        d_v = half_z / max(math.tan(fov_v * 0.5), 0.15)
        d_h = half_xy / max(math.tan(fov_h * 0.5), 0.15)
        dist = max(d_v, d_h) * dist_fac

        yaw_rad = math.radians(yaw_deg)
        eye = (
            center.x + math.sin(yaw_rad) * dist,
            center.y - math.cos(yaw_rad) * dist,
            center.z + dist * elev_fac - dims.z * 0.04,
        )
        target = (center.x, center.y, center.z - dims.z * 0.04)
        aim_camera(cam_obj, cam_data, eye=eye, target=target, lens=42.0, clip_end=12000.0)

        scene.render.filepath = tmp_png
        bpy.ops.render.render(write_still=True)

        img_bl = bpy.data.images.load(tmp_png, check_existing=False)
        px = np.array(img_bl.pixels[:], dtype=np.float32).reshape((th, tw, 4))[:, :, :3]
        bpy.data.images.remove(img_bl)
        # Flip vertical (Blender bottom-up -> canvas top-down)
        px = px[::-1, :, :]

        # Add clean dark lower info footer bar directly over panel bottom
        bar_h = 34
        px[th - bar_h:th, :, :] = px[th - bar_h:th, :, :] * 0.25 + np.array([0.025, 0.038, 0.058], dtype=np.float32)
        px[th - bar_h:th - bar_h + 1, :, :] = (0.16, 0.52, 0.72)

        tris_k = f"{meta['triangles'] / 1000.0:.1f}K TRIS"
        dims_str = f"{int(round(dims.x))}X{int(round(dims.y))}X{int(round(dims.z))}M"
        draw_text(px, 8, th - bar_h + 6, label, (0.94, 0.98, 1.0), scale=1)
        draw_text(px, 8, th - bar_h + 19, f"{dims_str} | {tris_k}", (0.56, 0.84, 0.96), scale=1)

        canvas[dy:dy + th, dx:dx + tw, :] = px
        vis_obj.hide_viewport = True
        vis_obj.hide_render = True

    if os.path.exists(tmp_png):
        os.remove(tmp_png)

    # Crisp 2px dark divider gridlines between studio panels
    canvas[header_h + top_h - 1:header_h + top_h + 1, :, :] = (0.12, 0.22, 0.34)
    for vx in (320, 640, 960):
        canvas[header_h:header_h + top_h, vx - 1:vx + 1, :] = (0.12, 0.22, 0.34)
    for vx in (426, 854):
        canvas[header_h + top_h:H, vx - 1:vx + 1, :] = (0.12, 0.22, 0.34)

    # Save composited 1280x720 catalogue JPEG via Blender image datablock
    out_img = bpy.data.images.new("city_catalogue_out", width=W, height=H, alpha=False)
    rgba = np.ones((H, W, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(canvas[::-1, :, :], 0.0, 1.0)
    out_img.pixels.foreach_set(rgba.ravel())
    out_img.filepath_raw = out_path
    out_img.file_format = "JPEG"
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90
    out_img.save_render(out_path, scene=scene)
    bpy.data.images.remove(out_img)

    # Clean up temporary studio objects & restore visibility
    for o in (fl_obj, s_key, s_fill, s_rim):
        bpy.data.objects.remove(o, do_unlink=True)
    for name, (hv, hr) in prev_hidden.items():
        obj = bpy.data.objects.get(name)
        if obj:
            obj.hide_viewport = hv
            obj.hide_render = hr

    return os.path.getsize(out_path)


# ---------------------------------------------------------------------------
# Main City Build + Export + 4 Cycles Beauty Renders Pipeline
# ---------------------------------------------------------------------------

def run_city_pipeline() -> dict:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(CITY_OUT, exist_ok=True)

    print("[city] Building 7 Tier-2 Hero City modules + Tier-1 atomic compositions + 650 m skyline demo...", flush=True)
    kit, demo_root, demo_meta = city_kit.build_city_kit(load_textures=True)
    t_build = time.time()
    print(f"[city] Geometry built in {t_build - t0:.1f}s", flush=True)

    for name, (_, _, meta) in kit.items():
        print(
            f"  {name:24s} | {meta['triangles']:6d} tris | col {meta['collision_triangles']:4d} tris | "
            f"dims {meta['dimensions_m']} | atomic={sum(meta['tier1_atomic_parts'].values())}",
            flush=True,
        )

    # Export individual unit GLBs & collision GLBs at origin
    demo_objs = [demo_root] + list(demo_root.children)
    for o in demo_objs:
        o.hide_viewport = True
        o.hide_render = True

    for name, (vis_obj, col_obj, meta) in kit.items():
        export_objects_glb([vis_obj], os.path.join(CITY_OUT, f"{name}.glb"))
        export_objects_glb([col_obj], os.path.join(CITY_OUT, f"{name}_c.glb"))
        vis_obj.hide_viewport = True
        vis_obj.hide_render = True
        col_obj.hide_viewport = True
        col_obj.hide_render = True

    # Unhide assembled skyline demo & export `city_skyline_demo.glb`
    for o in demo_objs:
        o.hide_viewport = False
        o.hide_render = False
    export_hierarchy_glb(demo_root, os.path.join(CITY_OUT, "city_skyline_demo.glb"))
    manifest_path = city_kit.write_city_manifest(CITY_OUT, kit, demo_meta)
    t_export = time.time()
    print(f"[city] Exported GLBs + manifest in {t_export - t_build:.1f}s", flush=True)

    renders: Dict[str, int] = {}

    # 4. Render `city_4_kit_catalogue.jpg` BEFORE adding alpine mountains (clean studio!)
    print("[city] Rendering 4/4: city_4_kit_catalogue.jpg (7-module studio showcase)...", flush=True)
    p4 = os.path.join(CITY_OUT, "city_4_kit_catalogue.jpg")
    renders["city_4_kit_catalogue.jpg"] = render_kit_catalogue(kit, p4)

    # Set up dramatic Golden-Arctic lighting & 200x200 ridged alpine mountains for skyline & plaza shots!
    setup_polar_sky_world(strength=0.92)
    build_alpine_mountain_backdrop()
    sun_key = add_light("PolarSun", "SUN", (280.0, -340.0, 175.0), energy=5.8, color=(1.0, 0.87, 0.70), rot_deg=(70.0, 14.0, -46.0), angle_deg=1.2)
    sun_fill = add_light("ArcticFill", "SUN", (-240.0, 220.0, 190.0), energy=0.95, color=(0.56, 0.78, 1.0), rot_deg=(48.0, -15.0, 138.0), angle_deg=14.0)

    cam_obj, cam_data = configure_cycles(1280, 720, samples=44, quality=88)

    # 1. `city_1_skyline_aerial.jpg` — Sweeping elevated hero skyline over snowy terraces & alpine mountains
    print("[city] Rendering 1/4: city_1_skyline_aerial.jpg...", flush=True)
    bpy.context.scene.view_settings.exposure = -0.10
    aim_camera(cam_obj, cam_data, eye=(-138.0, -432.0, 182.0), target=(14.0, 18.0, 96.0), lens=25.0)
    p1 = os.path.join(CITY_OUT, "city_1_skyline_aerial.jpg")
    renders["city_1_skyline_aerial.jpg"] = render_to_jpeg(p1)

    # 2. `city_2_hero_spire_plaza.jpg` — Low-angle plaza vista looking across Plaza Dome & Viaduct up Hero Spire!
    print("[city] Rendering 2/4: city_2_hero_spire_plaza.jpg...", flush=True)
    bpy.context.scene.view_settings.exposure = -0.12
    aim_camera(cam_obj, cam_data, eye=(-58.0, -172.0, 24.0), target=(8.0, 18.0, 108.0), lens=20.0)
    p2 = os.path.join(CITY_OUT, "city_2_hero_spire_plaza.jpg")
    renders["city_2_hero_spire_plaza.jpg"] = render_to_jpeg(p2)

    # 3. `city_3_lobby_interior.jpg` — Inside walkable Hero Spire Grand Concourse Lobby!
    print("[city] Rendering 3/4: city_3_lobby_interior.jpg...", flush=True)
    spire_loc = Vector((0.0, 26.0, 0.0))
    spire_rot = Euler((0.0, 0.0, math.radians(-16.0)), "XYZ").to_matrix()

    def in_spire(local_pt: Tuple[float, float, float]) -> Tuple[float, float, float]:
        w = spire_loc + spire_rot @ Vector(local_pt)
        return (w.x, w.y, w.z)

    # Balanced architectural interior lights (visible_glossy=False on fill lamps -> zero fake reflection squares!)
    l_warm = add_light("LobbyAtriumWarm", "AREA", in_spire((0.0, 6.0, 19.5)), energy=16000.0, color=(1.0, 0.85, 0.66), rot_deg=(0.0, 0.0, 0.0), size=10.0)
    l_cyan = add_light("LobbyAtriumCyan", "POINT", in_spire((0.0, -3.5, 11.5)), energy=4800.0, color=(0.38, 0.86, 1.0), size=2.4)
    l_ml = add_light("LobbyMezzLeft", "POINT", in_spire((-12.0, -6.0, 5.2)), energy=2200.0, color=(1.0, 0.88, 0.72), size=1.8)
    l_mr = add_light("LobbyMezzRight", "POINT", in_spire((12.0, -6.0, 5.2)), energy=2200.0, color=(1.0, 0.88, 0.72), size=1.8)
    for lobj in (l_warm, l_cyan, l_ml, l_mr):
        if hasattr(lobj, "visible_glossy"):
            lobj.visible_glossy = False

    # Human scale figures walking across the Tier-1 concourse floor & mezzanine!
    for fl, fyaw in (
        ((-4.2, -10.0, 0.0), 18.0),
        ((4.8, -12.5, 0.0), -32.0),
        ((-6.8, -2.5, 0.0), 60.0),
        ((12.4, -3.5, 7.75), -90.0),
    ):
        add_scale_figure(in_spire(fl), yaw_deg=fyaw - 16.0, color=(0.14, 0.19, 0.27))

    bpy.context.scene.cycles.samples = 44
    bpy.context.scene.view_settings.exposure = -0.18
    aim_camera(cam_obj, cam_data, eye=in_spire((-6.4, 16.4, 2.85)), target=in_spire((0.8, -18.0, 5.9)), lens=20.0)
    p3 = os.path.join(CITY_OUT, "city_3_lobby_interior.jpg")
    renders["city_3_lobby_interior.jpg"] = render_to_jpeg(p3)

    elapsed = time.time() - t0
    summary = {
        "elapsed_s": round(elapsed, 2),
        "manifest": manifest_path,
        "assets": {
            k: {
                "tris": v[2]["triangles"],
                "col_tris": v[2]["collision_triangles"],
                "dims": v[2]["dimensions_m"],
                "atomic_parts": sum(v[2]["tier1_atomic_parts"].values()),
            }
            for k, v in kit.items()
        },
        "demo": demo_meta,
        "renders": renders,
    }
    print("=== PILLAR_2C_CITY_SUMMARY_START ===", flush=True)
    print(json.dumps(summary, indent=2), flush=True)
    print("=== PILLAR_2C_CITY_SUMMARY_END ===", flush=True)
    return summary


if __name__ == "__main__":
    run_city_pipeline()

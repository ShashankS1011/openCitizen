"""Cloud Cycles Export & 4-Shot Beauty Preview Driver for Pillar 2C Orbital Space Station Kit.

Run on AWS Cloud Blender worker:
    python3 Tools/cloud_blender.py blender Tools/blender/loc_kit/preview_station.py \
      --sync-in SourceAssets/generated/location_textures \
      --sync-out SourceAssets/generated/loc_kit/station

Outputs into SourceAssets/generated/loc_kit/station/:
  - 5 modular visual GLBs + 5 collision GLBs (*_c.glb)
  - stn_assembled_orbital.glb (~650 m full assembled AAA orbital station)
  - station_kit.json manifest
  - 4 crisp 1280x720 Cycles beauty JPEGs:
      1. stn_1_orbit_hero.jpg
      2. stn_2_hangar_ring_closeup.jpg
      3. stn_3_galleria_interior.jpg
      4. stn_4_kit_catalogue.jpg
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
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))
for p in (SCRIPT_DIR, PARENT_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

import station as station_kit  # noqa: E402

STATION_OUT = os.path.join(PROJECT_ROOT, "SourceAssets", "generated", "loc_kit", "station")


# ---------------------------------------------------------------------------
# Crisp 5x7 Bitmap Font for Studio Catalogue Labels (Zero External Deps)
# ---------------------------------------------------------------------------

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
    "|": ["00100", "00100", "00100", "00100", "00100", "00100", "00100"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    "/": ["00001", "00010", "00100", "00100", "01000", "10000", "00000"],
    ",": ["00000", "00000", "00000", "00000", "00100", "00100", "01000"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
}


def draw_text(img_u8: np.ndarray, text: str, x0: int, y0: int, scale: int = 2, color: Tuple[int, int, int] = (238, 242, 248)) -> None:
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


def save_rgb_u8_as_jpeg(rgb_u8: np.ndarray, filepath: str, quality: int = 90) -> int:
    """Saves an HxWx3 uint8 RGB numpy array as a JPEG using Blender's native image saver (cross-platform!)."""
    h, w, _ = rgb_u8.shape
    img = bpy.data.images.new("_tmp_comp_out", width=w, height=h, alpha=False)
    # Blender image buffers are bottom-to-top float RGBA in [0..1]
    flipped = np.flipud(rgb_u8).astype(np.float32) / 255.0
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = flipped
    img.pixels.foreach_set(rgba.ravel())
    scene = bpy.context.scene
    prev_fmt = scene.render.image_settings.file_format
    prev_q = scene.render.image_settings.quality
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = quality
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    img.save_render(filepath, scene=scene)
    scene.render.image_settings.file_format = prev_fmt
    scene.render.image_settings.quality = prev_q
    bpy.data.images.remove(img)
    return os.path.getsize(filepath)


def load_render_to_rgb_u8(filepath: str) -> np.ndarray:
    """Loads a rendered PNG/JPG file via Blender into top-to-bottom HxWx3 uint8 RGB array."""
    img = bpy.data.images.load(filepath, check_existing=False)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    rgba = buf.reshape((h, w, 4))
    rgb = np.clip(rgba[:, :, :3] * 255.0, 0.0, 255.0).astype(np.uint8)
    return np.flipud(rgb)


# ---------------------------------------------------------------------------
# Export & Cycles Render Utilities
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


def configure_cycles(scene: bpy.types.Scene, res_x: int = 1280, res_y: int = 720, samples: int = 44) -> Tuple[bpy.types.Object, bpy.types.Camera]:
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.sample_clamp_indirect = 8.0

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = 0.05

    cam_data = bpy.data.cameras.new("PreviewCamera")
    cam_obj = bpy.data.objects.new("PreviewCamera", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj, cam_data


def aim_camera(
    cam_obj: bpy.types.Object,
    cam_data: bpy.types.Camera,
    eye: Tuple[float, float, float],
    target: Tuple[float, float, float],
    lens: float = 35.0,
    clip_start: float = 0.25,
    clip_end: float = 65000.0,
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
    size_y: float = 4.0,
    angle_deg: float = 0.65,
    visible_glossy: bool = True,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, type=ltype)
    ldata.energy = energy
    ldata.color = color
    if ltype == "SUN":
        ldata.angle = math.radians(angle_deg)
    elif ltype == "AREA":
        ldata.shape = "RECTANGLE"
        ldata.size = size
        ldata.size_y = size_y
    elif ltype == "POINT":
        ldata.shadow_soft_size = size
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = Vector(loc)
    lobj.rotation_euler = Euler((math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])), "XYZ")
    if hasattr(lobj, "visible_glossy"):
        lobj.visible_glossy = visible_glossy
    bpy.context.scene.collection.objects.link(lobj)
    return lobj


def add_scale_figure(loc: Tuple[float, float, float], yaw_deg: float = 0.0, color: Tuple[float, float, float] = (0.20, 0.28, 0.38)) -> bpy.types.Object:
    """1.8 m human crew silhouette for walkable Galleria Atrium scale grounding (render-only)."""
    bm = bmesh.new()
    parts = [
        ((-0.11, -0.17, 0.00), (0.11, -0.04, 0.86)),
        ((-0.11,  0.04, 0.00), (0.11,  0.17, 0.86)),
        ((-0.13, -0.22, 0.86), (0.13,  0.22, 1.48)),
        ((-0.07, -0.30, 0.88), (0.07, -0.22, 1.44)),
        ((-0.07,  0.22, 0.88), (0.07,  0.30, 1.44)),
        ((-0.10, -0.10, 1.52), (0.11,  0.10, 1.78)),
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
        bsdf.inputs["Roughness"].default_value = 0.45
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("scale_figure", mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Cinematic Orbital Space Backdrop (Rich Clouded Planet + Atmosphere Halo + Stars)
# ---------------------------------------------------------------------------

def setup_space_world(scene: bpy.types.Scene) -> None:
    world = bpy.data.worlds.new("DeepOrbitSpace")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")

    # Crisp dual-scale procedural starfield over true deep-space indigo-black
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor1 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor1.inputs["Scale"].default_value = 420.0
    ramp1 = nt.nodes.new("ShaderNodeValToRGB")
    ramp1.color_ramp.elements[0].position = 0.0
    ramp1.color_ramp.elements[0].color = (1.0, 0.96, 0.90, 1.0)
    ramp1.color_ramp.elements[1].position = 0.024
    ramp1.color_ramp.elements[1].color = (0.0014, 0.0020, 0.0046, 1.0)

    vor2 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor2.inputs["Scale"].default_value = 180.0
    ramp2 = nt.nodes.new("ShaderNodeValToRGB")
    ramp2.color_ramp.elements[0].position = 0.0
    ramp2.color_ramp.elements[0].color = (0.72, 0.86, 1.0, 1.0)
    ramp2.color_ramp.elements[1].position = 0.014
    ramp2.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)

    add_st = nt.nodes.new("ShaderNodeMix")
    add_st.data_type = "RGBA"
    add_st.blend_type = "ADD"
    add_st.inputs["Factor"].default_value = 1.0

    nt.links.new(tc.outputs["Generated"], vor1.inputs["Vector"])
    nt.links.new(vor1.outputs["Distance"], ramp1.inputs["Fac"])
    nt.links.new(tc.outputs["Generated"], vor2.inputs["Vector"])
    nt.links.new(vor2.outputs["Distance"], ramp2.inputs["Fac"])
    nt.links.new(ramp1.outputs["Color"], add_st.inputs["A"])
    nt.links.new(ramp2.outputs["Color"], add_st.inputs["B"])
    nt.links.new(add_st.outputs["Result"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.15
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    scene.world = world


def build_orbital_planet_backdrop(scene: bpy.types.Scene) -> List[bpy.types.Object]:
    """Sunlit curved orbital planet (Arden) with oceans, continents, swirling clouds & glowing atmosphere halo!"""
    created: List[bpy.types.Object] = []
    planet_r = 6600.0
    planet_center = Vector((7800.0, 6600.0, -8600.0))

    # 1. Planet Surface Sphere (uses Generated [0..1] coordinates so continents & clouds read crisply at 13 km!)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=112, v_segments=72, radius=planet_r)
    for f in bm.faces:
        f.smooth = True
    pmesh = bpy.data.meshes.new("orbital_planet")
    bm.to_mesh(pmesh)
    bm.free()

    pmat = bpy.data.materials.new("arden_planet_mat")
    pmat.use_nodes = True
    nt = pmat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")

    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Continents & deep cobalt-slate oceans (using Generated coordinates!)
    n_land = nt.nodes.new("ShaderNodeTexNoise")
    n_land.inputs["Scale"].default_value = 4.8
    n_land.inputs["Detail"].default_value = 10.0
    n_land.inputs["Roughness"].default_value = 0.62
    r_land = nt.nodes.new("ShaderNodeValToRGB")
    r_land.color_ramp.elements[0].position = 0.34
    r_land.color_ramp.elements[0].color = (0.04, 0.11, 0.22, 1.0)  # Deep oceanic indigo-blue
    e_coast = r_land.color_ramp.elements.new(0.49)
    e_coast.color = (0.14, 0.24, 0.28, 1.0)  # Coastal shelf teal-slate
    e_cont = r_land.color_ramp.elements.new(0.56)
    e_cont.color = (0.44, 0.34, 0.24, 1.0)  # Ochre/terracotta continental highlands
    r_land.color_ramp.elements[3].position = 0.74
    r_land.color_ramp.elements[3].color = (0.64, 0.56, 0.46, 1.0)  # High arid plateau

    # Swirling white orbital cloud systems layered cleanly over continents
    n_cloud = nt.nodes.new("ShaderNodeTexNoise")
    n_cloud.inputs["Scale"].default_value = 9.5
    n_cloud.inputs["Detail"].default_value = 11.0
    n_cloud.inputs["Roughness"].default_value = 0.58
    n_cloud.inputs["Distortion"].default_value = 1.6
    r_cloud = nt.nodes.new("ShaderNodeValToRGB")
    r_cloud.color_ramp.elements[0].position = 0.48
    r_cloud.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    r_cloud.color_ramp.elements[1].position = 0.72
    r_cloud.color_ramp.elements[1].color = (0.88, 0.88, 0.88, 1.0)

    mix_cloud = nt.nodes.new("ShaderNodeMix")
    mix_cloud.data_type = "RGBA"
    mix_cloud.inputs["B"].default_value = (0.94, 0.96, 0.99, 1.0)

    # Spherical day-night terminator aligned with our key sun!
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_sun = nt.nodes.new("ShaderNodeVectorMath")
    dot_sun.operation = "DOT_PRODUCT"
    dot_sun.inputs[1].default_value = (-0.58, -0.46, 0.67)
    term_ramp = nt.nodes.new("ShaderNodeValToRGB")
    term_ramp.color_ramp.elements[0].position = -0.14
    term_ramp.color_ramp.elements[0].color = (0.012, 0.018, 0.036, 1.0)
    e_twi = term_ramp.color_ramp.elements.new(0.06)
    e_twi.color = (0.52, 0.34, 0.24, 1.0)  # Warm golden-amber sunset terminator!
    term_ramp.color_ramp.elements[2].position = 0.36
    term_ramp.color_ramp.elements[2].color = (1.0, 0.97, 0.92, 1.0)

    lit_surf = nt.nodes.new("ShaderNodeMix")
    lit_surf.data_type = "RGBA"
    lit_surf.blend_type = "MULTIPLY"
    lit_surf.inputs["Factor"].default_value = 1.0

    # Rayleigh Atmospheric Limb Scatter near horizon edge!
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34
    atmo_ramp = nt.nodes.new("ShaderNodeValToRGB")
    atmo_ramp.color_ramp.elements[0].position = 0.36
    atmo_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    atmo_ramp.color_ramp.elements[1].position = 0.92
    atmo_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

    mix_atmo = nt.nodes.new("ShaderNodeMix")
    mix_atmo.data_type = "RGBA"
    mix_atmo.inputs["B"].default_value = (0.38, 0.72, 1.00, 1.0)

    nt.links.new(tc.outputs["Generated"], n_land.inputs["Vector"])
    nt.links.new(n_land.outputs["Fac"], r_land.inputs["Fac"])
    nt.links.new(tc.outputs["Generated"], n_cloud.inputs["Vector"])
    nt.links.new(n_cloud.outputs["Fac"], r_cloud.inputs["Fac"])
    nt.links.new(r_cloud.outputs["Color"], mix_cloud.inputs["Factor"])
    nt.links.new(r_land.outputs["Color"], mix_cloud.inputs["A"])

    nt.links.new(geom.outputs["Normal"], dot_sun.inputs[0])
    nt.links.new(dot_sun.outputs["Value"], term_ramp.inputs["Fac"])
    nt.links.new(mix_cloud.outputs["Result"], lit_surf.inputs["A"])
    nt.links.new(term_ramp.outputs["Color"], lit_surf.inputs["B"])

    nt.links.new(lw.outputs["Facing"], atmo_ramp.inputs["Fac"])
    nt.links.new(atmo_ramp.outputs["Color"], mix_atmo.inputs["Factor"])
    nt.links.new(lit_surf.outputs["Result"], mix_atmo.inputs["A"])
    nt.links.new(mix_atmo.outputs["Result"], emit.inputs["Color"])
    emit.inputs["Strength"].default_value = 1.25
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    pmesh.materials.append(pmat)

    pobj = bpy.data.objects.new("orbital_planet", pmesh)
    pobj.location = planet_center
    if hasattr(pobj, "visible_shadow"):
        pobj.visible_shadow = False
    scene.collection.objects.link(pobj)
    created.append(pobj)

    # 2. Translucent Outer Rayleigh Atmospheric Glow Shell (+220 m above planet surface, exact N.I tangent math -> ZERO gap!)
    atmo_r = planet_r + 220.0
    bm2 = bmesh.new()
    bmesh.ops.create_uvsphere(bm2, u_segments=112, v_segments=72, radius=atmo_r)
    for f in bm2.faces:
        f.smooth = True
    amesh = bpy.data.meshes.new("orbital_planet_atmo")
    bm2.to_mesh(amesh)
    bm2.free()

    amat = bpy.data.materials.new("arden_atmo_halo_mat")
    amat.use_nodes = True
    ant = amat.node_tree
    ant.nodes.clear()
    aout = ant.nodes.new("ShaderNodeOutputMaterial")
    aemit = ant.nodes.new("ShaderNodeEmission")
    aemit.inputs["Color"].default_value = (0.38, 0.78, 1.0, 1.0)
    aemit.inputs["Strength"].default_value = 2.4
    atransp = ant.nodes.new("ShaderNodeBsdfTransparent")
    amix = ant.nodes.new("ShaderNodeMixShader")

    # Exact cosine of view-to-normal angle: at planet limb tangent, cos_t = sqrt(1 - (R/R_atmo)^2) = 0.252!
    ageom = ant.nodes.new("ShaderNodeNewGeometry")
    adot = ant.nodes.new("ShaderNodeVectorMath")
    adot.operation = "DOT_PRODUCT"
    aramp = ant.nodes.new("ShaderNodeValToRGB")
    aramp.color_ramp.interpolation = "B_SPLINE"
    aramp.color_ramp.elements[0].position = 0.00
    aramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e_limb = aramp.color_ramp.elements.new(0.24)
    e_limb.color = (0.68, 0.68, 0.68, 1.0)  # Peaks smoothly right on the planet horizon — zero black gap!
    aramp.color_ramp.elements[2].position = 0.44
    aramp.color_ramp.elements[2].color = (0.0, 0.0, 0.0, 1.0)

    ant.links.new(ageom.outputs["Normal"], adot.inputs[0])
    ant.links.new(ageom.outputs["Incoming"], adot.inputs[1])
    ant.links.new(adot.outputs["Value"], aramp.inputs["Fac"])
    ant.links.new(aramp.outputs["Color"], amix.inputs["Fac"])
    ant.links.new(atransp.outputs["BSDF"], amix.inputs[1])
    ant.links.new(aemit.outputs["Emission"], amix.inputs[2])
    ant.links.new(amix.outputs["Shader"], aout.inputs["Surface"])
    amesh.materials.append(amat)

    aobj = bpy.data.objects.new("orbital_planet_atmo", amesh)
    aobj.location = planet_center
    if hasattr(aobj, "visible_shadow"):
        aobj.visible_shadow = False
    scene.collection.objects.link(aobj)
    created.append(aobj)

    return created


# ---------------------------------------------------------------------------
# Shot 4: Clean 5-Panel Studio Showcase Catalogue of All 5 Tier-2 Assemblies!
# ---------------------------------------------------------------------------

def render_studio_catalogue_sheet(
    kit: Dict[str, Tuple[bpy.types.Object, bpy.types.Object, dict]],
    out_path: str,
) -> int:
    """Renders a crisp 1280x720 labelled studio showcase sheet of all 5 individual Tier-2 assemblies."""
    # Canvas: 1280 x 720 (Header 44px | Top row: 3 x 420x328 | Bottom row: 2 x 632x328)
    W, H = 1280, 720
    header_h = 44
    gap = 8
    row_h = (H - header_h - gap * 3) // 2  # 326 px
    top_w = (W - gap * 4) // 3             # 416 px
    bot_w = (W - gap * 3) // 2             # 628 px

    canvas = np.full((H, W, 3), (18, 22, 28), dtype=np.uint8)
    canvas[:header_h, :] = (12, 15, 20)
    canvas[header_h - 2:header_h, :] = (46, 132, 185)
    draw_text(canvas, "TIER-2 ORBITAL SPACE STATION KIT STUDIO CATALOGUE (5 MODULAR ASSEMBLIES | 2K PBR)", 16, 15, scale=2, color=(234, 240, 248))

    # Build a clean isolated studio scene reusing the already-built mesh datablocks!
    studio_scene = bpy.data.scenes.new("StationStudioCatalogue")
    bpy.context.window.scene = studio_scene
    cam_obj, cam_data = configure_cycles(studio_scene, res_x=top_w, res_y=row_h, samples=28)
    studio_scene.render.image_settings.file_format = "PNG"
    studio_scene.view_settings.exposure = 0.42

    world = bpy.data.worlds.new("StationStudioWorld")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.052, 0.065, 0.086, 1.0)
        bg.inputs["Strength"].default_value = 1.05
    studio_scene.world = world

    # Crisp 3-point aerospace studio lighting (warm directional key + bright cool fill + warm rim)
    add_light("StudioKey",  "SUN", (0.0, 0.0, 100.0), energy=5.2, color=(1.0, 0.96, 0.90), rot_deg=(48.0, 14.0, -34.0), angle_deg=3.0)
    add_light("StudioFill", "SUN", (0.0, 0.0, 100.0), energy=2.1, color=(0.72, 0.86, 1.0), rot_deg=(58.0, -18.0, 128.0), angle_deg=18.0)
    add_light("StudioRim",  "SUN", (0.0, 0.0, 100.0), energy=1.8, color=(0.98, 0.84, 0.66), rot_deg=(30.0, -24.0, 165.0), angle_deg=8.0)

    # Panel definitions: (asset_name, title, x, y, w, h, cam_azim_deg, cam_elev_deg, pad_factor)
    panels = [
        ("stn_central_core",      "01 CENTRAL CORE + GALLERIA", gap,                   header_h + gap,              top_w, row_h, -42.0, 22.0, 1.22),
        ("stn_solar_sail_pair",   "02 SOLAR/RADIATOR SAIL PAIR", gap * 2 + top_w,      header_h + gap,              top_w, row_h, -52.0, 14.0, 1.16),
        ("stn_ventral_fuel_mast", "03 VENTRAL CRYO FUEL MAST",  gap * 3 + top_w * 2,   header_h + gap,              top_w, row_h, -38.0, 14.0, 1.16),
        ("stn_hab_ring_segment",  "04 HABITATION RING (60 DEG)", gap,                  header_h + gap * 2 + row_h,  bot_w, row_h, -32.0, 30.0, 1.12),
        ("stn_docking_arm",       "05 DOCKING & HANGAR ARM",    gap * 2 + bot_w,       header_h + gap * 2 + row_h,  bot_w, row_h, -38.0, 24.0, 1.04),
    ]

    tmp_png = os.path.join(STATION_OUT, "_tmp_studio_tile.png")
    for asset_name, title, px, py, pw, ph, az_deg, el_deg, pad in panels:
        src_obj, _, meta = kit[asset_name]
        inst = bpy.data.objects.new(f"studio_{asset_name}", src_obj.data)
        studio_scene.collection.objects.link(inst)

        # Compute exact bounding box center & radius to frame asset cleanly in panel
        bmin = Vector(meta["bounds"]["min"])
        bmax = Vector(meta["bounds"]["max"])
        center = (bmin + bmax) * 0.5
        ext = bmax - bmin
        radius = max(ext.length * 0.5, 1.0)

        # Project bounding box onto camera view plane to compute tight distance
        az = math.radians(az_deg)
        el = math.radians(el_deg)
        view_dir = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))).normalized()
        up_vec = Vector((0.0, 0.0, 1.0))
        right_vec = up_vec.cross(view_dir).normalized()
        cam_up = view_dir.cross(right_vec).normalized()

        corners = [Vector((x, y, z)) - center for x in (bmin.x, bmax.x) for y in (bmin.y, bmax.y) for z in (bmin.z, bmax.z)]
        max_rx = max(abs(c.dot(right_vec)) for c in corners)
        max_ry = max(abs(c.dot(cam_up)) for c in corners)

        studio_scene.render.resolution_x = pw
        studio_scene.render.resolution_y = ph
        lens = 44.0
        sensor_w = 36.0
        aspect = pw / ph
        fov_x = 2.0 * math.atan(sensor_w / (2.0 * lens))
        fov_y = 2.0 * math.atan((sensor_w / aspect) / (2.0 * lens))
        dist_x = (max_rx * pad) / math.tan(fov_x * 0.5)
        dist_y = (max_ry * pad) / math.tan(fov_y * 0.5)
        dist = max(dist_x, dist_y, radius * 1.1) + radius * 0.22

        eye = center + view_dir * dist
        aim_camera(cam_obj, cam_data, tuple(eye), tuple(center), lens=lens, clip_start=0.5, clip_end=dist * 6.0)
        studio_scene.render.filepath = tmp_png
        bpy.ops.render.render(write_still=True)

        tile = load_render_to_rgb_u8(tmp_png)
        # Draw dark semi-translucent footer caption bar over bottom 40px of tile
        bar_h = 38
        tile[-bar_h:, :, :] = (tile[-bar_h:, :, :].astype(np.float32) * 0.25 + np.array([12, 15, 22]) * 0.75).astype(np.uint8)
        tile[-bar_h:-bar_h + 1, :, :] = (54, 142, 196)
        dims = meta["dimensions_m"]
        sub = f"{meta['triangles']:,} TRIS | {dims[0]:.0f}x{dims[1]:.0f}x{dims[2]:.0f}M"
        draw_text(tile, title, 8, ph - 32, scale=2, color=(238, 244, 250))
        draw_text(tile, sub,   8, ph - 14, scale=1, color=(122, 198, 240))

        # Subtle 1px frame border
        tile[0, :, :] = (46, 56, 70)
        tile[-1, :, :] = (46, 56, 70)
        tile[:, 0, :] = (46, 56, 70)
        tile[:, -1, :] = (46, 56, 70)
        canvas[py:py + ph, px:px + pw] = tile

        studio_scene.collection.objects.unlink(inst)
        bpy.data.objects.remove(inst)

    if os.path.exists(tmp_png):
        os.remove(tmp_png)

    size_bytes = save_rgb_u8_as_jpeg(canvas, out_path, quality=90)
    return size_bytes


# ---------------------------------------------------------------------------
# Main Build, Export & 4-Shot Cloud Cycles Render Pipeline
# ---------------------------------------------------------------------------

def main() -> None:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(STATION_OUT, exist_ok=True)

    print("[station_preview] Building all 5 Tier-2 orbital station assemblies + full ~650 m assembled station...")
    kit, asm_root, asm_meta = station_kit.build_station_kit(load_textures=True)
    t_build = time.time()
    print(f"[station_preview] Geometry built in {t_build - t0:.1f}s:")
    for name, (_, _, meta) in kit.items():
        d = meta["dimensions_m"]
        print(f"  {name:24s} | {meta['triangles']:6d} tris | col {meta['collision_triangles']:4d} tris | {d[0]:.1f}x{d[1]:.1f}x{d[2]:.1f}m | {len(meta['materials'])} mats")
    print(f"  {'stn_assembled_orbital':24s} | {asm_meta['triangles_instanced_total']:6d} instanced tris | {asm_meta['instance_count']} instances")

    # Export individual modular visual & collision GLBs
    asm_objs = [asm_root] + list(asm_root.children)
    for o in asm_objs:
        o.hide_viewport = True
        o.hide_render = True

    for name, (vis_obj, col_obj, meta) in kit.items():
        export_objects_glb([vis_obj], os.path.join(STATION_OUT, f"{name}.glb"))
        export_objects_glb([col_obj], os.path.join(STATION_OUT, f"{name}_c.glb"))
        vis_obj.hide_viewport = True
        vis_obj.hide_render = True
        col_obj.hide_viewport = True
        col_obj.hide_render = True

    # Unhide assembled station and export `stn_assembled_orbital.glb`
    for o in asm_objs:
        o.hide_viewport = False
        o.hide_render = False
    export_hierarchy_glb(asm_root, os.path.join(STATION_OUT, "stn_assembled_orbital.glb"))
    manifest_path = station_kit.write_station_manifest(STATION_OUT, kit, asm_meta)
    t_export = time.time()
    print(f"[station_preview] Exported all GLBs + {manifest_path} in {t_export - t_build:.1f}s")

    # Configure dramatic Cycles orbital lighting & planet backdrop
    main_scene = bpy.context.scene
    cam_obj, cam_data = configure_cycles(main_scene, res_x=1280, res_y=720, samples=44)
    setup_space_world(main_scene)
    build_orbital_planet_backdrop(main_scene)

    # Harsh orbital sunlight (0.5 deg solar disc for crisp aerospace shadows) + cool planet-albedo rim light!
    add_light("OrbitalSunKey",      "SUN", (-420.0, -520.0, 360.0), energy=6.8, color=(1.00, 0.95, 0.86), rot_deg=(54.0, 16.0, -34.0), angle_deg=0.50)
    add_light("PlanetAlbedoBounce", "SUN", (420.0,  520.0, -480.0), energy=1.65, color=(0.56, 0.78, 1.00), rot_deg=(-126.0, -14.0, 142.0), angle_deg=20.0)
    add_light("StarRimWarm",        "SUN", (-400.0, 420.0,  200.0), energy=0.75, color=(0.98, 0.72, 0.44), rot_deg=(40.0, -26.0, 122.0), angle_deg=12.0)

    renders: Dict[str, int] = {}

    # -----------------------------------------------------------------------
    # SHOT 1: `stn_1_orbit_hero.jpg` — Dramatic 3/4 Orbital Hero Shot (~650 m station over planet limb!)
    # -----------------------------------------------------------------------
    t_s = time.time()
    main_scene.view_settings.exposure = 0.08
    main_scene.cycles.samples = 44
    aim_camera(cam_obj, cam_data, eye=(-545.0, -565.0, 152.0), target=(8.0, 4.0, -10.0), lens=24.0, clip_end=65000.0, roll_deg=-10.0)
    p1 = os.path.join(STATION_OUT, "stn_1_orbit_hero.jpg")
    main_scene.render.filepath = p1
    bpy.ops.render.render(write_still=True)
    renders["stn_1_orbit_hero.jpg"] = os.path.getsize(p1)
    print(f"[station_preview] Rendered stn_1_orbit_hero.jpg ({renders['stn_1_orbit_hero.jpg'] / 1024:.0f} KB) in {time.time() - t_s:.1f}s")

    # -----------------------------------------------------------------------
    # SHOT 2: `stn_2_hangar_ring_closeup.jpg` — Close-up of Hab Ring, Hangar Arm, Trusses & PBR Cladding!
    # -----------------------------------------------------------------------
    t_s = time.time()
    main_scene.view_settings.exposure = 0.12
    main_scene.cycles.samples = 48
    # Camera frames the -Y docking arm twin hangar pod + glowing bay interior + curved 280m hab ring + central core + sail root!
    aim_camera(cam_obj, cam_data, eye=(-162.0, -285.0, 46.0), target=(8.0, -92.0, 4.0), lens=32.0, clip_end=65000.0, roll_deg=-4.0)
    p2 = os.path.join(STATION_OUT, "stn_2_hangar_ring_closeup.jpg")
    main_scene.render.filepath = p2
    bpy.ops.render.render(write_still=True)
    renders["stn_2_hangar_ring_closeup.jpg"] = os.path.getsize(p2)
    print(f"[station_preview] Rendered stn_2_hangar_ring_closeup.jpg ({renders['stn_2_hangar_ring_closeup.jpg'] / 1024:.0f} KB) in {time.time() - t_s:.1f}s")

    # -----------------------------------------------------------------------
    # SHOT 3: `stn_3_galleria_interior.jpg` — Walkable Galleria Atrium overlooking Ring & Planet Limb!
    # -----------------------------------------------------------------------
    t_s = time.time()
    # Clean downward architectural area lights (visible_glossy=False so panoramic windows stay razor-clean!)
    add_light("GalCoreCyan",     "AREA", (0.0, 0.0, 14.5),    energy=4200.0, color=(0.35, 0.88, 1.00), size=5.0, size_y=5.0, visible_glossy=False)
    add_light("GalConcourseW1",  "AREA", (-12.0, -14.0, 15.0), energy=6200.0, color=(1.00, 0.88, 0.72), size=7.0, size_y=7.0, visible_glossy=False)
    add_light("GalConcourseW2",  "AREA", (12.0, -14.0, 15.0),  energy=5200.0, color=(1.00, 0.88, 0.72), size=7.0, size_y=7.0, visible_glossy=False)
    add_light("GalPromenadeW",   "AREA", (8.0, 16.0, 15.5),    energy=4800.0, color=(0.98, 0.90, 0.78), size=8.0, size_y=6.0, visible_glossy=False)
    add_light("GalMezUnderL",    "AREA", (-16.0, -18.0, 6.2),  energy=2200.0, color=(1.00, 0.84, 0.64), size=4.5, size_y=4.5, visible_glossy=False)
    add_light("GalMezUnderR",    "AREA", (16.0, -18.0, 6.2),   energy=2200.0, color=(1.00, 0.84, 0.64), size=4.5, size_y=4.5, visible_glossy=False)

    # Human EVA / station crew scale figures strolling concourse & mezzanine
    for fl, fyaw in (
        ((3.8, 24.5, 0.02), -15.0),
        ((-5.2, 21.0, 0.02), 25.0),
        ((13.2, 12.0, 0.02), -50.0),
        ((-15.5, -16.5, 7.42), 38.0),
        ((15.5, -16.5, 7.42), -38.0),
    ):
        add_scale_figure(fl, yaw_deg=fyaw, color=(0.24, 0.30, 0.38))

    main_scene.view_settings.exposure = 0.05
    main_scene.cycles.samples = 48
    # Unobstructed grand concourse vista framing inlaid Tier-1 floor tiles, ops consoles, central holo pillar,
    # curved mezzanine balcony + Tier-1 stairs, overhead ceiling trusses, AND crystal-clear panoramic space windows!
    aim_camera(cam_obj, cam_data, eye=(-20.2, -9.2, 3.6), target=(14.5, 24.5, 4.8), lens=20.0, clip_end=65000.0, roll_deg=0.0)
    p3 = os.path.join(STATION_OUT, "stn_3_galleria_interior.jpg")
    main_scene.render.filepath = p3
    bpy.ops.render.render(write_still=True)
    renders["stn_3_galleria_interior.jpg"] = os.path.getsize(p3)
    print(f"[station_preview] Rendered stn_3_galleria_interior.jpg ({renders['stn_3_galleria_interior.jpg'] / 1024:.0f} KB) in {time.time() - t_s:.1f}s")

    # -----------------------------------------------------------------------
    # SHOT 4: `stn_4_kit_catalogue.jpg` — Clean 5-Panel Studio Showcase of All 5 Tier-2 Assemblies!
    # -----------------------------------------------------------------------
    t_s = time.time()
    p4 = os.path.join(STATION_OUT, "stn_4_kit_catalogue.jpg")
    renders["stn_4_kit_catalogue.jpg"] = render_studio_catalogue_sheet(kit, p4)
    print(f"[station_preview] Rendered stn_4_kit_catalogue.jpg ({renders['stn_4_kit_catalogue.jpg'] / 1024:.0f} KB) in {time.time() - t_s:.1f}s")

    summary = {
        "elapsed_s": round(time.time() - t0, 2),
        "manifest": manifest_path,
        "assets": {k: {"tris": v[2]["triangles"], "col_tris": v[2]["collision_triangles"], "dims": v[2]["dimensions_m"]} for k, v in kit.items()},
        "assembled": asm_meta,
        "renders": renders,
    }
    print("=== PILLAR_2C_STATION_SUMMARY_START ===")
    print(json.dumps(summary, indent=2))
    print("=== PILLAR_2C_STATION_SUMMARY_END ===")


if __name__ == "__main__":
    main()

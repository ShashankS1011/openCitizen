"""AWS Cloud Blender Export & 5-Shot Cycles Beauty Preview Driver for Modular Station Kit (Pillar 2C).

Run on AWS Cloud Blender worker:
    python3 Tools/cloud_blender.py blender Tools/blender/loc_kit/preview_station_modular.py \
      --sync-in SourceAssets/generated/location_textures \
      --sync-out SourceAssets/generated/loc_kit/station_modular

Outputs into SourceAssets/generated/loc_kit/station_modular/:
  - 28 individual Tier-1 component GLBs + 28 collision GLBs (*_c.glb)
  - 3 full composed station GLBs:
      highport_concord.glb, anchorage_refinery.glb, frontier_relay_outpost.glb
  - station_components.json manifest (sockets, bounds, tri counts, station breakdowns)
  - 5 crisp 1280x720 Cycles beauty JPEGs:
      1. stnmod_1_component_catalogue.jpg  (all 28 labeled Tier-1 atomic parts in 7x4 grid)
      2. stnmod_2_highport_concord.jpg     (Concord Civic Hub over Arden)
      3. stnmod_3_anchorage_refinery.jpg   (Guild Ring-Refinery in Brannoch's Icy Rings)
      4. stnmod_4_hangar_detail_closeup.jpg (elevated detail closeup: hangar, pad, crane, umbilical)
      5. stnmod_5_galleria_interior.jpg    (walkable modular Galleria Atrium + Pillar 2A atomic props)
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

import station_components as sc_kit  # noqa: E402
import station_composer as sc_comp  # noqa: E402

OUT_DIR = os.path.join(PROJECT_ROOT, "SourceAssets", "generated", "loc_kit", "station_modular")


# ---------------------------------------------------------------------------
# Crisp 5x7 Bitmap Font & Image Compositing Helpers (Zero External Deps)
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

CATEGORY_COLORS = {
    "Hull & Core":      (64, 148, 212),
    "Habitation Ring":  (46, 198, 218),
    "Docking & Cargo":  (228, 160, 48),
    "Power & Comms":    (232, 108, 46),
    "Station Interior": (64, 198, 148),
}


def draw_text(img_u8: np.ndarray, text: str, x0: int, y0: int, scale: int = 1, color: Tuple[int, int, int] = (238, 242, 248)) -> None:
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


def save_rgb_u8_as_jpeg(rgb_u8: np.ndarray, filepath: str, quality: int = 92) -> int:
    h, w, _ = rgb_u8.shape
    img = bpy.data.images.new("_tmp_comp_out", width=w, height=h, alpha=False)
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
    img = bpy.data.images.load(filepath, check_existing=False)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    rgba = buf.reshape((h, w, 4))
    rgb = np.clip(rgba[:, :, :3] * 255.0, 0.0, 255.0).astype(np.uint8)
    return np.flipud(rgb)


# ---------------------------------------------------------------------------
# Cycles, Lighting, Export & Scale Figure Utilities
# ---------------------------------------------------------------------------

def export_hierarchy_glb(root: bpy.types.Object, filepath: str) -> None:
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    objs = [root]
    queue = [root]
    while queue:
        cur = queue.pop()
        for ch in cur.children:
            objs.append(ch)
            queue.append(ch)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.hide_viewport = False
        o.select_set(True)
    bpy.context.view_layer.objects.active = root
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
    scene.render.image_settings.quality = 92
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = 0.08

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
    scene: bpy.types.Scene,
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
    scene.collection.objects.link(lobj)
    return lobj


def add_scale_figure(
    scene: bpy.types.Scene,
    loc: Tuple[float, float, float],
    yaw_deg: float = 0.0,
    color: Tuple[float, float, float] = (0.20, 0.28, 0.38),
) -> bpy.types.Object:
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
        bsdf.inputs["Roughness"].default_value = 0.48
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("scale_figure", mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    scene.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Orbital Space Worlds & Planetary Backdrops (Arden + Ringed Gas Giant Brannoch!)
# ---------------------------------------------------------------------------

def setup_space_world(scene: bpy.types.Scene, nebula_tint: Tuple[float, float, float] = (0.0014, 0.0020, 0.0048)) -> None:
    world = bpy.data.worlds.new("OrbitalSpaceWorld")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor1 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor1.inputs["Scale"].default_value = 420.0
    ramp1 = nt.nodes.new("ShaderNodeValToRGB")
    ramp1.color_ramp.elements[0].position = 0.0
    ramp1.color_ramp.elements[0].color = (1.0, 0.96, 0.90, 1.0)
    ramp1.color_ramp.elements[1].position = 0.024
    ramp1.color_ramp.elements[1].color = (*nebula_tint, 1.0)

    vor2 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor2.inputs["Scale"].default_value = 180.0
    ramp2 = nt.nodes.new("ShaderNodeValToRGB")
    ramp2.color_ramp.elements[0].position = 0.0
    ramp2.color_ramp.elements[0].color = (0.76, 0.88, 1.0, 1.0)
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


def build_arden_planet_backdrop(scene: bpy.types.Scene) -> List[bpy.types.Object]:
    """Sunlit terrestrial planet Arden with cobalt oceans, ochre continents, swirling clouds & Rayleigh halo."""
    created: List[bpy.types.Object] = []
    planet_r = 6600.0
    planet_center = Vector((7800.0, 6600.0, -8600.0))

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=112, v_segments=72, radius=planet_r)
    for f in bm.faces:
        f.smooth = True
    pmesh = bpy.data.meshes.new("arden_planet")
    bm.to_mesh(pmesh)
    bm.free()

    pmat = bpy.data.materials.new("arden_planet_mat")
    pmat.use_nodes = True
    nt = pmat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    n_land = nt.nodes.new("ShaderNodeTexNoise")
    n_land.inputs["Scale"].default_value = 4.8
    n_land.inputs["Detail"].default_value = 10.0
    n_land.inputs["Roughness"].default_value = 0.62
    r_land = nt.nodes.new("ShaderNodeValToRGB")
    r_land.color_ramp.elements[0].position = 0.34
    r_land.color_ramp.elements[0].color = (0.04, 0.12, 0.24, 1.0)
    e1 = r_land.color_ramp.elements.new(0.49)
    e1.color = (0.14, 0.26, 0.30, 1.0)
    e2 = r_land.color_ramp.elements.new(0.56)
    e2.color = (0.44, 0.34, 0.24, 1.0)
    r_land.color_ramp.elements[3].position = 0.74
    r_land.color_ramp.elements[3].color = (0.64, 0.56, 0.46, 1.0)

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

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_sun = nt.nodes.new("ShaderNodeVectorMath")
    dot_sun.operation = "DOT_PRODUCT"
    dot_sun.inputs[1].default_value = (-0.58, -0.46, 0.67)
    term_ramp = nt.nodes.new("ShaderNodeValToRGB")
    term_ramp.color_ramp.elements[0].position = -0.14
    term_ramp.color_ramp.elements[0].color = (0.012, 0.018, 0.036, 1.0)
    e_twi = term_ramp.color_ramp.elements.new(0.06)
    e_twi.color = (0.52, 0.34, 0.24, 1.0)
    term_ramp.color_ramp.elements[2].position = 0.36
    term_ramp.color_ramp.elements[2].color = (1.0, 0.97, 0.92, 1.0)

    lit_surf = nt.nodes.new("ShaderNodeMix")
    lit_surf.data_type = "RGBA"
    lit_surf.blend_type = "MULTIPLY"
    lit_surf.inputs["Factor"].default_value = 1.0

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

    pobj = bpy.data.objects.new("arden_planet", pmesh)
    pobj.location = planet_center
    if hasattr(pobj, "visible_shadow"):
        pobj.visible_shadow = False
    scene.collection.objects.link(pobj)
    created.append(pobj)

    # Atmospheric limb glow halo
    bm2 = bmesh.new()
    bmesh.ops.create_uvsphere(bm2, u_segments=112, v_segments=72, radius=planet_r + 220.0)
    for f in bm2.faces:
        f.smooth = True
    amesh = bpy.data.meshes.new("arden_atmo")
    bm2.to_mesh(amesh)
    bm2.free()
    amat = bpy.data.materials.new("arden_atmo_mat")
    amat.use_nodes = True
    ant = amat.node_tree
    ant.nodes.clear()
    aout = ant.nodes.new("ShaderNodeOutputMaterial")
    aemit = ant.nodes.new("ShaderNodeEmission")
    aemit.inputs["Color"].default_value = (0.38, 0.78, 1.0, 1.0)
    aemit.inputs["Strength"].default_value = 2.4
    atransp = ant.nodes.new("ShaderNodeBsdfTransparent")
    amix = ant.nodes.new("ShaderNodeMixShader")
    ageom = ant.nodes.new("ShaderNodeNewGeometry")
    adot = ant.nodes.new("ShaderNodeVectorMath")
    adot.operation = "DOT_PRODUCT"
    aramp = ant.nodes.new("ShaderNodeValToRGB")
    aramp.color_ramp.interpolation = "B_SPLINE"
    aramp.color_ramp.elements[0].position = 0.00
    aramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e_limb = aramp.color_ramp.elements.new(0.24)
    e_limb.color = (0.68, 0.68, 0.68, 1.0)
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
    aobj = bpy.data.objects.new("arden_atmo", amesh)
    aobj.location = planet_center
    if hasattr(aobj, "visible_shadow"):
        aobj.visible_shadow = False
    scene.collection.objects.link(aobj)
    created.append(aobj)
    return created


def build_brannoch_ringed_giant_backdrop(scene: bpy.types.Scene) -> List[bpy.types.Object]:
    """Banded amber-ochre gas giant Brannoch with sweeping translucent icy ring bands & floating ring boulders!"""
    created: List[bpy.types.Object] = []
    planet_r = 5800.0
    planet_center = Vector((7400.0, 6800.0, -6400.0))

    # 1. Banded Gas Giant Sphere (warm gold, sienna, umber & ivory cloud storms!)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=112, v_segments=72, radius=planet_r)
    for f in bm.faces:
        f.smooth = True
    pmesh = bpy.data.meshes.new("brannoch_planet")
    bm.to_mesh(pmesh)
    bm.free()

    pmat = bpy.data.materials.new("brannoch_planet_mat")
    pmat.use_nodes = True
    nt = pmat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Stretch noise horizontally for authentic gas-giant latitude bands
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 1.0, 7.5)
    n_band = nt.nodes.new("ShaderNodeTexNoise")
    n_band.inputs["Scale"].default_value = 3.2
    n_band.inputs["Detail"].default_value = 9.0
    n_band.inputs["Distortion"].default_value = 1.4
    r_band = nt.nodes.new("ShaderNodeValToRGB")
    r_band.color_ramp.elements[0].position = 0.22
    r_band.color_ramp.elements[0].color = (0.18, 0.11, 0.07, 1.0)
    eb1 = r_band.color_ramp.elements.new(0.42)
    eb1.color = (0.48, 0.28, 0.14, 1.0)
    eb2 = r_band.color_ramp.elements.new(0.62)
    eb2.color = (0.76, 0.56, 0.34, 1.0)
    r_band.color_ramp.elements[3].position = 0.82
    r_band.color_ramp.elements[3].color = (0.88, 0.78, 0.62, 1.0)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_sun = nt.nodes.new("ShaderNodeVectorMath")
    dot_sun.operation = "DOT_PRODUCT"
    dot_sun.inputs[1].default_value = (-0.64, -0.42, 0.64)
    term_ramp = nt.nodes.new("ShaderNodeValToRGB")
    term_ramp.color_ramp.elements[0].position = -0.18
    term_ramp.color_ramp.elements[0].color = (0.018, 0.012, 0.010, 1.0)
    etw = term_ramp.color_ramp.elements.new(0.05)
    etw.color = (0.58, 0.26, 0.10, 1.0)
    term_ramp.color_ramp.elements[2].position = 0.38
    term_ramp.color_ramp.elements[2].color = (1.0, 0.94, 0.84, 1.0)

    lit = nt.nodes.new("ShaderNodeMix")
    lit.data_type = "RGBA"
    lit.blend_type = "MULTIPLY"
    lit.inputs["Factor"].default_value = 1.0

    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n_band.inputs["Vector"])
    nt.links.new(n_band.outputs["Fac"], r_band.inputs["Fac"])
    nt.links.new(geom.outputs["Normal"], dot_sun.inputs[0])
    nt.links.new(dot_sun.outputs["Value"], term_ramp.inputs["Fac"])
    nt.links.new(r_band.outputs["Color"], lit.inputs["A"])
    nt.links.new(term_ramp.outputs["Color"], lit.inputs["B"])
    nt.links.new(lit.outputs["Result"], emit.inputs["Color"])
    emit.inputs["Strength"].default_value = 1.15
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    pmesh.materials.append(pmat)

    pobj = bpy.data.objects.new("brannoch_planet", pmesh)
    pobj.location = planet_center
    if hasattr(pobj, "visible_shadow"):
        pobj.visible_shadow = False
    scene.collection.objects.link(pobj)
    created.append(pobj)

    # 2. Sweeping Multi-Band Translucent Icy Ring System around Brannoch!
    bm_r = bmesh.new()
    segs = 128
    r_in, r_out = planet_r * 1.28, planet_r * 2.45
    v_in = [bm_r.verts.new((r_in * math.cos(2 * math.pi * i / segs), r_in * math.sin(2 * math.pi * i / segs), 0.0)) for i in range(segs)]
    v_out = [bm_r.verts.new((r_out * math.cos(2 * math.pi * i / segs), r_out * math.sin(2 * math.pi * i / segs), 0.0)) for i in range(segs)]
    uv_l = bm_r.loops.layers.uv.verify()
    for i in range(segs):
        jn = (i + 1) % segs
        f = bm_r.faces.new((v_in[i], v_out[i], v_out[jn], v_in[jn]))
        for loop, uv in zip(f.loops, ((0.0, i / segs), (1.0, i / segs), (1.0, (i + 1) / segs), (0.0, (i + 1) / segs))):
            loop[uv_l].uv = uv
    rmesh = bpy.data.meshes.new("brannoch_rings")
    bm_r.to_mesh(rmesh)
    bm_r.free()

    rmat = bpy.data.materials.new("brannoch_rings_mat")
    rmat.use_nodes = True
    rnt = rmat.node_tree
    rnt.nodes.clear()
    rout = rnt.nodes.new("ShaderNodeOutputMaterial")
    remit = rnt.nodes.new("ShaderNodeEmission")
    rtransp = rnt.nodes.new("ShaderNodeBsdfTransparent")
    rmix = rnt.nodes.new("ShaderNodeMixShader")
    rtc = rnt.nodes.new("ShaderNodeTexCoord")
    sep_uv = rnt.nodes.new("ShaderNodeSeparateXYZ")
    wave = rnt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.inputs["Scale"].default_value = 9.5
    wave.inputs["Distortion"].default_value = 1.2
    wave.inputs["Detail"].default_value = 4.0

    col_r = rnt.nodes.new("ShaderNodeValToRGB")
    col_r.color_ramp.elements[0].position = 0.15
    col_r.color_ramp.elements[0].color = (0.42, 0.34, 0.28, 1.0)
    col_r.color_ramp.elements[1].position = 0.80
    col_r.color_ramp.elements[1].color = (0.86, 0.78, 0.68, 1.0)

    # Ring density fade at inner/outer edges + Cassini gap
    op_r = rnt.nodes.new("ShaderNodeValToRGB")
    op_r.color_ramp.elements[0].position = 0.02
    op_r.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e_a = op_r.color_ramp.elements.new(0.18)
    e_a.color = (0.62, 0.62, 0.62, 1.0)
    e_gap = op_r.color_ramp.elements.new(0.56)
    e_gap.color = (0.08, 0.08, 0.08, 1.0)
    e_b = op_r.color_ramp.elements.new(0.72)
    e_b.color = (0.55, 0.55, 0.55, 1.0)
    op_r.color_ramp.elements[4].position = 0.98
    op_r.color_ramp.elements[4].color = (0.0, 0.0, 0.0, 1.0)

    rnt.links.new(rtc.outputs["UV"], sep_uv.inputs["Vector"])
    rnt.links.new(rtc.outputs["UV"], wave.inputs["Vector"])
    rnt.links.new(wave.outputs["Fac"], col_r.inputs["Fac"])
    rnt.links.new(col_r.outputs["Color"], remit.inputs["Color"])
    remit.inputs["Strength"].default_value = 0.95
    rnt.links.new(sep_uv.outputs["X"], op_r.inputs["Fac"])
    rnt.links.new(op_r.outputs["Color"], rmix.inputs["Fac"])
    rnt.links.new(rtransp.outputs["BSDF"], rmix.inputs[1])
    rnt.links.new(remit.outputs["Emission"], rmix.inputs[2])
    rnt.links.new(rmix.outputs["Shader"], rout.inputs["Surface"])
    rmesh.materials.append(rmat)

    robj = bpy.data.objects.new("brannoch_rings", rmesh)
    robj.location = planet_center
    robj.rotation_euler = Euler((math.radians(24.0), math.radians(-18.0), math.radians(12.0)), "XYZ")
    if hasattr(robj, "visible_shadow"):
        robj.visible_shadow = False
    scene.collection.objects.link(robj)
    created.append(robj)

    # 3. Subtle Dark Icy Ring Debris Fragments in Mid-Background (smooth shaded, matte rock-ice!)
    rng = np.random.default_rng(42)
    rock_mat = bpy.data.materials.new("ring_ice_rock_mat")
    rock_mat.use_nodes = True
    rbsdf = rock_mat.node_tree.nodes.get("Principled BSDF")
    if rbsdf:
        rbsdf.inputs["Base Color"].default_value = (0.20, 0.17, 0.15, 1.0)
        rbsdf.inputs["Roughness"].default_value = 0.88
        rbsdf.inputs["Metallic"].default_value = 0.04

    rock_positions = [
        (-360.0, -240.0, -90.0, 9.0), (-290.0,  270.0,  95.0, 12.0),
        ( 330.0,  220.0, -70.0, 14.0), ( 280.0, -260.0, 110.0,  8.5),
        (-420.0,   60.0,  40.0, 15.0), ( 380.0,  -90.0, -110.0, 11.0),
        ( 220.0,  310.0, -55.0, 10.0), (-180.0,  340.0, -45.0,  9.5),
    ]
    for ri, (rx, ry, rz, rad) in enumerate(rock_positions):
        bm_a = bmesh.new()
        bmesh.ops.create_icosphere(bm_a, subdivisions=3, radius=rad)
        for v in bm_a.verts:
            p = v.co
            n_val = 0.80 + 0.25 * math.sin(p.x * 0.35 + ri) * math.cos(p.y * 0.32 - ri) + 0.14 * float(rng.random())
            v.co = Vector((p.x * n_val, p.y * (0.78 + 0.32 * n_val), p.z * (0.62 + 0.36 * n_val)))
        for f in bm_a.faces:
            f.smooth = True
        amesh = bpy.data.meshes.new(f"ring_rock_{ri}")
        bm_a.to_mesh(amesh)
        bm_a.free()
        amesh.materials.append(rock_mat)
        aobj = bpy.data.objects.new(f"ring_rock_{ri}", amesh)
        aobj.location = Vector((rx, ry, rz))
        aobj.rotation_euler = Euler((float(rng.random()) * 3.1, float(rng.random()) * 3.1, float(rng.random()) * 3.1), "XYZ")
        scene.collection.objects.link(aobj)
        created.append(aobj)

    return created


# ---------------------------------------------------------------------------
# SHOT 1: 7x4 Studio Component Catalogue of ALL 28 Tier-1 Atomic Components!
# ---------------------------------------------------------------------------

def render_component_catalogue_sheet(
    kit: Dict[str, Tuple[bpy.types.Object, bpy.types.Object, dict]],
    out_path: str,
) -> int:
    """Renders a crisp 1280x720 labelled 7x4 studio catalogue showcasing ALL 28 Tier-1 station components!"""
    W, H = 1280, 720
    header_h = 40
    cols, rows = 7, 4
    gap = 6
    cell_w = (W - gap * (cols + 1)) // cols   # 176 px
    cell_h = (H - header_h - gap * (rows + 1)) // rows  # 162 px
    x_margin = (W - (cols * cell_w + (cols - 1) * gap)) // 2

    canvas = np.full((H, W, 3), (15, 19, 25), dtype=np.uint8)
    canvas[:header_h, :] = (10, 13, 18)
    canvas[header_h - 2:header_h, :] = (56, 152, 212)
    draw_text(canvas, f"TIER-1 MODULAR ORBITAL STATION COMPONENT LIBRARY ({len(kit)} ATOMIC PARTS | 2K PBR + WEAR)", 14, 13, scale=2, color=(236, 242, 250))

    # Build isolated studio scene reusing pre-built meshes
    studio_scene = bpy.data.scenes.new("StationComponentsStudio")
    bpy.context.window.scene = studio_scene
    cam_obj, cam_data = configure_cycles(studio_scene, res_x=cell_w, res_y=cell_h, samples=22)
    studio_scene.render.image_settings.file_format = "PNG"
    studio_scene.view_settings.exposure = 0.45

    world = bpy.data.worlds.new("StudioCatWorld")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.048, 0.060, 0.082, 1.0)
        bg.inputs["Strength"].default_value = 1.05
    studio_scene.world = world

    add_light(studio_scene, "CatKey",  "SUN", (0, 0, 100), energy=5.4, color=(1.00, 0.96, 0.90), rot_deg=(48.0, 16.0, -36.0), angle_deg=3.5)
    add_light(studio_scene, "CatFill", "SUN", (0, 0, 100), energy=2.3, color=(0.74, 0.88, 1.00), rot_deg=(58.0, -18.0, 132.0), angle_deg=18.0)
    add_light(studio_scene, "CatRim",  "SUN", (0, 0, 100), energy=1.8, color=(1.00, 0.84, 0.64), rot_deg=(28.0, -24.0, 165.0), angle_deg=9.0)

    # Custom viewing angles for tall/curved/front-facing pieces so every single part shows its hero face!
    custom_angles = {
        "sc_external_greeble_pack":    ( 52.0, 20.0, 1.15),
        "sc_ring_dock_blister":        ( 52.0, 22.0, 1.16),
        "sc_int_shopfront_bay":        ( 54.0, 18.0, 1.15),
        "sc_hangar_portal_door":       ( 56.0, 18.0, 1.16),
        "sc_command_bridge_pod":       ( 48.0, 24.0, 1.16),
        "sc_landing_pad_ext":          (-35.0, 44.0, 1.12),
        "sc_int_galleria_floor_wedge": (-32.0, 40.0, 1.15),
        "sc_int_mezzanine_arc":        (-36.0, 28.0, 1.14),
        "sc_core_viewport_bay":        ( 54.0, 18.0, 1.16),
        "sc_ring_hab_bay_15deg":       (-36.0, 24.0, 1.12),
        "sc_counter_ring_arc":         (-34.0, 30.0, 1.12),
        "sc_radiator_vane_panel":      (-56.0, 14.0, 1.14),
        "sc_comms_spire_mast":         (-42.0, 14.0, 1.14),
        "sc_hangar_frame_bay":         ( 48.0, 22.0, 1.14),
    }

    tmp_png = os.path.join(OUT_DIR, "_tmp_cat_tile.png")
    names = list(kit.keys())
    for idx, name in enumerate(names[:cols * rows]):
        col = idx % cols
        row = idx // cols
        px = x_margin + col * (cell_w + gap)
        py = header_h + gap + row * (cell_h + gap)

        src_obj, _, meta = kit[name]
        inst = bpy.data.objects.new(f"cat_{name}", src_obj.data)
        studio_scene.collection.objects.link(inst)

        bmin = Vector(meta["bounds"]["min"])
        bmax = Vector(meta["bounds"]["max"])
        center = (bmin + bmax) * 0.5
        ext = bmax - bmin
        radius = max(ext.length * 0.5, 1.0)

        az_deg, el_deg, pad = custom_angles.get(name, (-38.0, 24.0, 1.16))
        az, el = math.radians(az_deg), math.radians(el_deg)
        view_dir = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))).normalized()
        right_vec = Vector((0, 0, 1)).cross(view_dir).normalized()
        cam_up = view_dir.cross(right_vec).normalized()

        corners = [Vector((x, y, z)) - center for x in (bmin.x, bmax.x) for y in (bmin.y, bmax.y) for z in (bmin.z, bmax.z)]
        max_rx = max(abs(c.dot(right_vec)) for c in corners)
        max_ry = max(abs(c.dot(cam_up)) for c in corners)

        lens = 46.0
        sensor_w = 36.0
        aspect = cell_w / cell_h
        fov_x = 2.0 * math.atan(sensor_w / (2.0 * lens))
        fov_y = 2.0 * math.atan((sensor_w / aspect) / (2.0 * lens))
        dist = max((max_rx * pad) / math.tan(fov_x * 0.5), (max_ry * pad) / math.tan(fov_y * 0.5), radius * 1.15) + radius * 0.25
        # Nudge target slightly down so tile footer caption doesn't cover the bottom of the model
        target = center - cam_up * (max_ry * 0.14)
        eye = target + view_dir * dist

        aim_camera(cam_obj, cam_data, tuple(eye), tuple(target), lens=lens, clip_start=0.2, clip_end=dist * 6.0)
        studio_scene.render.filepath = tmp_png
        bpy.ops.render.render(write_still=True)

        tile = load_render_to_rgb_u8(tmp_png)
        cat_col = CATEGORY_COLORS.get(meta["category"], (90, 150, 200))

        # Top 3px category color bar + translucent dark caption bar at bottom 24px
        tile[:3, :, :] = cat_col
        bar_h = 24
        tile[-bar_h:, :, :] = (tile[-bar_h:, :, :].astype(np.float32) * 0.22 + np.array([10, 13, 19]) * 0.78).astype(np.uint8)
        tile[-bar_h:-bar_h + 1, :, :] = cat_col

        short_id = name.replace("sc_", "")
        if len(short_id) > 22:
            short_id = short_id[:22]
        draw_text(tile, f"{idx + 1:02d} {short_id}", 5, cell_h - 21, scale=1, color=(238, 244, 250))
        dims = meta["dimensions_m"]
        sub = f"{meta['triangles']:,}T | {dims[0]:.0f}x{dims[1]:.0f}x{dims[2]:.0f}M"
        draw_text(tile, sub, 5, cell_h - 10, scale=1, color=cat_col)

        # Crisp 1px border
        tile[-1, :, :] = (42, 52, 66)
        tile[:, 0, :] = (42, 52, 66)
        tile[:, -1, :] = (42, 52, 66)
        canvas[py:py + cell_h, px:px + cell_w] = tile

        studio_scene.collection.objects.unlink(inst)
        bpy.data.objects.remove(inst)

    if os.path.exists(tmp_png):
        os.remove(tmp_png)

    bpy.data.scenes.remove(studio_scene)
    return save_rgb_u8_as_jpeg(canvas, out_path, quality=92)


# ---------------------------------------------------------------------------
# Main Build, Export & 5-Shot Cloud Cycles Render Pipeline
# ---------------------------------------------------------------------------

def main() -> None:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(OUT_DIR, exist_ok=True)

    print("[station_modular] Building all 28 Tier-1 orbital station atomic components...")
    kit = sc_kit.build_all_station_components(load_textures=True)
    t_kit = time.time()
    print(f"[station_modular] Built {len(kit)} components in {t_kit - t0:.1f}s:")
    for name, (_, _, meta) in kit.items():
        d = meta["dimensions_m"]
        print(f"  {name:28s} | {meta['triangles']:5d} tris | {d[0]:5.1f}x{d[1]:5.1f}x{d[2]:5.1f}m | {len(meta['sockets'])} sockets")

    # Export all 28 individual visual + collision GLBs
    for name, (vis_obj, col_obj, _) in kit.items():
        sc_kit.export_component_glb(vis_obj, os.path.join(OUT_DIR, f"{name}.glb"))
        sc_kit.export_component_glb(col_obj, os.path.join(OUT_DIR, f"{name}_c.glb"))
        vis_obj.hide_viewport = True
        vis_obj.hide_render = True
        col_obj.hide_viewport = True
        col_obj.hide_render = True
    t_exp_parts = time.time()
    print(f"[station_modular] Exported {len(kit) * 2} component GLBs in {t_exp_parts - t_kit:.1f}s")

    # Compose all 3 radically different stations into dedicated scenes & export GLBs!
    atomic_cache: Dict[str, bpy.types.Mesh] = {}
    theme_mesh_cache: Dict[Tuple[str, str], bpy.types.Mesh] = {}
    stations_meta: Dict[str, dict] = {}
    station_scenes: Dict[str, bpy.types.Scene] = {}

    for stn_id, recipe_fn in sc_comp.STATION_RECIPES.items():
        recipe = recipe_fn()
        scn = bpy.data.scenes.new(f"Scene_{stn_id}")
        bpy.context.window.scene = scn
        root, meta = sc_comp.compose_station(
            recipe,
            kit,
            atomic_cache=atomic_cache,
            theme_mesh_cache=theme_mesh_cache,
            collection=scn.collection,
            load_textures=True,
        )
        export_hierarchy_glb(root, os.path.join(OUT_DIR, f"{stn_id}.glb"))
        stations_meta[stn_id] = meta
        station_scenes[stn_id] = scn
        print(
            f"  [composed] {stn_id:24s} | theme={meta['theme']:16s} | "
            f"{meta['instance_count']:3d} instances ({meta['unique_components_used']} unique parts) | "
            f"{meta['triangles_instanced_total']:,} instanced tris"
        )

    manifest_path = sc_kit.write_components_manifest(OUT_DIR, kit, stations_meta=stations_meta)
    t_comp = time.time()
    print(f"[station_modular] Composed & exported 3 stations + {manifest_path} in {t_comp - t_exp_parts:.1f}s")

    renders: Dict[str, int] = {}

    # -----------------------------------------------------------------------
    # SHOT 1: stnmod_1_component_catalogue.jpg — All 28 Tier-1 Parts (7x4 Grid!)
    # -----------------------------------------------------------------------
    t_s = time.time()
    p1 = os.path.join(OUT_DIR, "stnmod_1_component_catalogue.jpg")
    renders["stnmod_1_component_catalogue.jpg"] = render_component_catalogue_sheet(kit, p1)
    print(f"[station_modular] Rendered stnmod_1_component_catalogue.jpg ({renders['stnmod_1_component_catalogue.jpg'] / 1024:.0f} KB) in {time.time() - t_s:.1f}s")

    # -----------------------------------------------------------------------
    # SHOT 2: stnmod_2_highport_concord.jpg — Highport Concord Hub over Arden!
    # -----------------------------------------------------------------------
    t_s = time.time()
    hp_scene = station_scenes["highport_concord"]
    bpy.context.window.scene = hp_scene
    cam_hp, cam_hp_data = configure_cycles(hp_scene, res_x=1280, res_y=720, samples=42)
    setup_space_world(hp_scene)
    build_arden_planet_backdrop(hp_scene)
    add_light(hp_scene, "ArdenSunKey",    "SUN", (-420, -520, 360), energy=6.6, color=(1.00, 0.96, 0.88), rot_deg=(54.0, 16.0, -34.0), angle_deg=0.55)
    add_light(hp_scene, "ArdenBounce",    "SUN", ( 420,  520, -480), energy=1.85, color=(0.54, 0.78, 1.00), rot_deg=(-126.0, -14.0, 142.0), angle_deg=22.0)
    add_light(hp_scene, "ArdenWarmRim",   "SUN", (-400,  420,  200), energy=0.80, color=(0.98, 0.76, 0.52), rot_deg=(40.0, -26.0, 122.0), angle_deg=12.0)

    hp_scene.view_settings.exposure = 0.14
    aim_camera(cam_hp, cam_hp_data, eye=(-425.0, -435.0, 140.0), target=(0.0, 0.0, 6.0), lens=28.0, clip_end=65000.0, roll_deg=-9.0)
    p2 = os.path.join(OUT_DIR, "stnmod_2_highport_concord.jpg")
    hp_scene.render.filepath = p2
    bpy.ops.render.render(write_still=True)
    renders["stnmod_2_highport_concord.jpg"] = os.path.getsize(p2)
    print(f"[station_modular] Rendered stnmod_2_highport_concord.jpg ({renders['stnmod_2_highport_concord.jpg'] / 1024:.0f} KB) in {time.time() - t_s:.1f}s")

    # -----------------------------------------------------------------------
    # SHOT 4 (rendered while Highport scene is active!): stnmod_4_hangar_detail_closeup.jpg
    #   Elevated close-up on Hangar Portal, Starship Landing Pad (ZERO 'H'!),
    #   Orbital Crane, Docking Umbilical, Truss Gussets & Hab Ring!
    # -----------------------------------------------------------------------
    t_s = time.time()
    hp_scene.view_settings.exposure = 0.18
    hp_scene.cycles.samples = 46
    # Frames the -Y cruciform arm (R=130..230 along -Y): terminal starship pad at (0, -216, 5.5),
    # boarding umbilical at (13.5, -190, 4), pass-through hangar + crane + bridge at (0, -166),
    # and the massive curved Habitation Ring & Central Core sweeping behind!
    aim_camera(cam_hp, cam_hp_data, eye=(88.0, -258.0, 56.0), target=(-4.0, -172.0, 6.0), lens=34.0, clip_end=65000.0, roll_deg=-3.0)
    p4 = os.path.join(OUT_DIR, "stnmod_4_hangar_detail_closeup.jpg")
    hp_scene.render.filepath = p4
    bpy.ops.render.render(write_still=True)
    renders["stnmod_4_hangar_detail_closeup.jpg"] = os.path.getsize(p4)
    print(f"[station_modular] Rendered stnmod_4_hangar_detail_closeup.jpg ({renders['stnmod_4_hangar_detail_closeup.jpg'] / 1024:.0f} KB) in {time.time() - t_s:.1f}s")

    # -----------------------------------------------------------------------
    # SHOT 5 (rendered while Highport scene is active!): stnmod_5_galleria_interior.jpg
    #   Walkable Modular Galleria Atrium looking past Floor Wedges, Core Pillar,
    #   Shopfronts, Mezzanine, Pillar 2A Consoles/Stairs & Canted Space Windows!
    # -----------------------------------------------------------------------
    t_s = time.time()
    # Architectural interior area lights (visible_glossy=False keeps panoramic space glass razor clear!)
    add_light(hp_scene, "GalCoreCyan",   "AREA", (  0.0,   0.0, 14.4), energy=4600.0, color=(0.35, 0.88, 1.00), size=5.5, size_y=5.5, visible_glossy=False)
    add_light(hp_scene, "GalMainWarm1",  "AREA", (-12.0, -12.0, 14.8), energy=6500.0, color=(1.00, 0.90, 0.74), size=7.5, size_y=7.5, visible_glossy=False)
    add_light(hp_scene, "GalMainWarm2",  "AREA", ( 12.0, -12.0, 14.8), energy=5600.0, color=(1.00, 0.90, 0.74), size=7.5, size_y=7.5, visible_glossy=False)
    add_light(hp_scene, "GalVistaWarm",  "AREA", (  6.0,  16.0, 14.8), energy=5200.0, color=(0.98, 0.92, 0.82), size=8.0, size_y=6.0, visible_glossy=False)
    add_light(hp_scene, "GalShopUnder1", "AREA", (-16.0, -16.0,  6.2), energy=2800.0, color=(1.00, 0.86, 0.66), size=5.0, size_y=5.0, visible_glossy=False)
    add_light(hp_scene, "GalShopUnder2", "AREA", ( 16.0, -16.0,  6.2), energy=2800.0, color=(1.00, 0.86, 0.66), size=5.0, size_y=5.0, visible_glossy=False)

    # Human crew scale figures strolling concourse, browsing shopfronts & standing on mezzanine
    for fl, fyaw in (
        ((  4.2,  21.5, 0.02), -18.0),
        (( -6.4,  18.2, 0.02),  28.0),
        (( 14.2,   6.0, 0.02), -65.0),
        ((-12.0, -14.5, 0.02),  40.0),
        (( -9.5, -17.5, 7.22),  32.0),
        ((  9.5, -17.5, 7.22), -32.0),
    ):
        add_scale_figure(hp_scene, fl, yaw_deg=fyaw, color=(0.22, 0.30, 0.40))

    hp_scene.view_settings.exposure = 0.06
    hp_scene.cycles.samples = 36
    hp_scene.cycles.diffuse_bounces = 2
    # Completely unobstructed cinematic Galleria vista: inlaid modular floor wedges, weathered titanium
    # core pillar + floating concentric halo rings, backlit shopfront kiosks, sweeping curved mezzanine
    # balcony + Pillar 2A stairs & ops consoles, AND panoramic canted space windows looking out onto the ring!
    aim_camera(cam_hp, cam_hp_data, eye=(-11.6, -12.6, 3.2), target=(10.5, 11.5, 4.6), lens=21.0, clip_end=65000.0, roll_deg=0.0)
    p5 = os.path.join(OUT_DIR, "stnmod_5_galleria_interior.jpg")
    hp_scene.render.filepath = p5
    bpy.ops.render.render(write_still=True)
    renders["stnmod_5_galleria_interior.jpg"] = os.path.getsize(p5)
    print(f"[station_modular] Rendered stnmod_5_galleria_interior.jpg ({renders['stnmod_5_galleria_interior.jpg'] / 1024:.0f} KB) in {time.time() - t_s:.1f}s")

    # -----------------------------------------------------------------------
    # SHOT 3: stnmod_3_anchorage_refinery.jpg — Guild Ring-Refinery in Brannoch's Icy Rings!
    # -----------------------------------------------------------------------
    t_s = time.time()
    an_scene = station_scenes["anchorage_refinery"]
    bpy.context.window.scene = an_scene
    cam_an, cam_an_data = configure_cycles(an_scene, res_x=1280, res_y=720, samples=44)
    setup_space_world(an_scene, nebula_tint=(0.0040, 0.0020, 0.0012))
    build_brannoch_ringed_giant_backdrop(an_scene)

    # Dramatic industrial rim-lit sun through Brannoch's rings + moody amber albedo bounce + icy blue fill!
    add_light(an_scene, "BrannochSunKey",  "SUN", (-420, -480, 320), energy=5.8, color=(1.00, 0.86, 0.68), rot_deg=(50.0, 14.0, -38.0), angle_deg=0.55)
    add_light(an_scene, "BrannochBounce",  "SUN", ( 400,  460, -360), energy=1.6, color=(0.94, 0.58, 0.28), rot_deg=(-122.0, -16.0, 136.0), angle_deg=24.0)
    add_light(an_scene, "RingIceRim",      "SUN", (-380,  420,  220), energy=1.2, color=(0.50, 0.74, 1.00), rot_deg=(36.0, -28.0, 128.0), angle_deg=14.0)

    an_scene.view_settings.exposure = 0.08
    # Hero 3/4 view framing the asymmetric Guild Refinery: triple-deep drydock + cranes in foreground-left,
    # triple fusion reactor condenser stack + horizontal glowing molten radiator wings at center,
    # horizontal & vertical cryo-tanker booms on right, crescent crew arc sweeping back-left,
    # and banded gas giant Brannoch + sweeping icy rings filling the background!
    aim_camera(cam_an, cam_an_data, eye=(-245.0, -315.0, 114.0), target=(-8.0, -12.0, 4.0), lens=27.0, clip_end=65000.0, roll_deg=-7.0)
    p3 = os.path.join(OUT_DIR, "stnmod_3_anchorage_refinery.jpg")
    an_scene.render.filepath = p3
    bpy.ops.render.render(write_still=True)
    renders["stnmod_3_anchorage_refinery.jpg"] = os.path.getsize(p3)
    print(f"[station_modular] Rendered stnmod_3_anchorage_refinery.jpg ({renders['stnmod_3_anchorage_refinery.jpg'] / 1024:.0f} KB) in {time.time() - t_s:.1f}s")

    summary = {
        "elapsed_s": round(time.time() - t0, 2),
        "component_count": len(kit),
        "manifest": manifest_path,
        "stations": {
            sid: {
                "theme": m["theme"],
                "instance_count": m["instance_count"],
                "unique_components_used": m["unique_components_used"],
                "triangles_instanced_total": m["triangles_instanced_total"],
                "dimensions_m": m["dimensions_m"],
            }
            for sid, m in stations_meta.items()
        },
        "renders": renders,
    }
    print("=== PILLAR_2C_STATION_MODULAR_SUMMARY_START ===")
    print(json.dumps(summary, indent=2))
    print("=== PILLAR_2C_STATION_MODULAR_SUMMARY_END ===")


if __name__ == "__main__":
    main()

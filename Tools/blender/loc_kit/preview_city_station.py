"""Export & Beauty Render Driver for Pillar 2C Hero City & Orbital Space Station Kits.

Run via headless Blender:
    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/loc_kit/preview_city_station.py

Exports:
    SourceAssets/generated/loc_kit/city/<name>.glb + <name>_c.glb + city_kit.json
    SourceAssets/generated/loc_kit/station/<name>.glb + <name>_c.glb + station_kit.json

Renders 6 crisp studio beauty JPEGs (< 1 MB each):
    SourceAssets/generated/loc_kit/city/city_1_skyline_aerial.jpg
    SourceAssets/generated/loc_kit/city/city_2_hero_spire_plaza.jpg
    SourceAssets/generated/loc_kit/city/city_3_lobby_interior.jpg
    SourceAssets/generated/loc_kit/station/stn_1_orbit_hero.jpg
    SourceAssets/generated/loc_kit/station/stn_2_hangar_ring_closeup.jpg
    SourceAssets/generated/loc_kit/station/stn_3_galleria_interior.jpg
"""

from __future__ import annotations

import json
import math
import os
import random
import sys
import time
from typing import List, Tuple

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(SCRIPT_DIR)))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

import city as city_kit
import station as station_kit

CITY_OUT = os.path.join(PROJECT_ROOT, "SourceAssets", "generated", "loc_kit", "city")
STATION_OUT = os.path.join(PROJECT_ROOT, "SourceAssets", "generated", "loc_kit", "station")


# ---------------------------------------------------------------------------
# Shared Export & Rendering Utilities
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


def configure_eevee_render(res_x: int = 1600, res_y: int = 900, quality: int = 86) -> Tuple[bpy.types.Object, bpy.types.Camera]:
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = quality
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 32
    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = True

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0.0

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


def add_scale_figure(loc: Tuple[float, float, float], yaw_deg: float = 0.0, color: Tuple[float, float, float] = (0.14, 0.22, 0.34)) -> bpy.types.Object:
    """1.8 m stylized human scale silhouette for walkable interiors (render-only)."""
    bm = bmesh.new()
    parts = [
        ((-0.11, -0.18, 0.00), (0.11, -0.04, 0.86)),
        ((-0.11, 0.04, 0.00), (0.11, 0.18, 0.86)),
        ((-0.13, -0.22, 0.86), (0.13, 0.22, 1.48)),
        ((-0.07, -0.30, 0.88), (0.07, -0.22, 1.44)),
        ((-0.07, 0.22, 0.88), (0.07, 0.30, 1.44)),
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
        bsdf.inputs["Roughness"].default_value = 0.45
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
        scene.render.image_settings.quality = 72
        bpy.ops.render.render(write_still=True)
        size = os.path.getsize(path)
        scene.render.image_settings.quality = 86
    return size


# ---------------------------------------------------------------------------
# PART 1: Hero City Export + 3 MicroTech New Babbage Beauty Renders
# ---------------------------------------------------------------------------

def build_city_snowy_backdrop() -> List[bpy.types.Object]:
    """Render-only alpine snow-capped mountain range & icy tundra plain (no flat mist card artifacts)."""
    created: List[bpy.types.Object] = []

    # 1. Vast frozen snowy tundra & sculpted dramatic alpine peaks behind the skyline
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=72, y_segments=72, size=3600.0)
    rng = random.Random(42)
    for v in bm.verts:
        x, y = v.co.x, v.co.y
        if y > 320.0:
            dy = (y - 320.0) / 1350.0
            ridge = (
                310.0 * math.sin(x * 0.0026 + 0.55) ** 2
                + 210.0 * math.cos(x * 0.0058 - 0.35) ** 2
                + 135.0 * abs(math.sin(x * 0.0105 + y * 0.0038))
                + rng.uniform(-16.0, 16.0)
            )
            v.co.z = -7.5 + min(1.0, dy * 1.45) * (185.0 + ridge) * (0.42 + 0.58 * min(1.0, dy))
        elif y < -240.0:
            v.co.z = -7.6 + (2.4 if abs(x) > 540.0 else 0.0)
        else:
            v.co.z = -7.8
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    mesh = bpy.data.meshes.new("microtech_backdrop")
    bm.to_mesh(mesh)
    bm.free()

    # High-contrast alpine granite cliff + crisp snow ridge shader
    mat = bpy.data.materials.new("microtech_alpine_snow")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.72
    ramp.color_ramp.elements[0].color = (0.14, 0.20, 0.29, 1.0)  # Deep slate-blue polar mountain granite
    e_mid = ramp.color_ramp.elements.new(0.84)
    e_mid.color = (0.48, 0.56, 0.66, 1.0)  # Frosted scree slope
    ramp.color_ramp.elements[2].position = 0.91
    ramp.color_ramp.elements[2].color = (0.86, 0.91, 0.97, 1.0)  # Crisp snow ridge cap
    nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.74
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mesh.materials.append(mat)

    obj = bpy.data.objects.new("microtech_backdrop", mesh)
    bpy.context.scene.collection.objects.link(obj)
    created.append(obj)

    return created


def setup_city_world() -> None:
    scene = bpy.context.scene
    world = bpy.data.worlds.new("NewBabbageSky")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.94, 0.80, 0.64, 1.0)  # Golden polar horizon glow
    e_mid = ramp.color_ramp.elements.new(0.12)
    e_mid.color = (0.58, 0.74, 0.88, 1.0)  # Crisp arctic cyan mist
    ramp.color_ramp.elements[2].position = 0.45
    ramp.color_ramp.elements[2].color = (0.14, 0.30, 0.54, 1.0)  # Deep high-altitude cobalt sky
    nt.links.new(tex_coord.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.95
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    scene.world = world


def run_city_pipeline() -> dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(CITY_OUT, exist_ok=True)

    kit, demo_root, demo_meta = city_kit.build_city_kit()

    # Hide demo while exporting individual unit assets at origin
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

    # Unhide assembled skyline demo and export `city_skyline_demo.glb`
    for o in demo_objs:
        o.hide_viewport = False
        o.hide_render = False
    export_hierarchy_glb(demo_root, os.path.join(CITY_OUT, "city_skyline_demo.glb"))
    manifest_path = city_kit.write_city_manifest(CITY_OUT, kit, demo_meta)

    # Set up golden-hour polar lighting & alpine snow backdrop for crisp architectural contrast!
    setup_city_world()
    build_city_snowy_backdrop()
    add_light("PolarSun", "SUN", (280.0, -320.0, 180.0), energy=5.2, color=(1.0, 0.88, 0.72), rot_deg=(72.0, 14.0, -48.0), angle_deg=1.4)
    add_light("ArcticFill", "SUN", (-220.0, 220.0, 180.0), energy=0.95, color=(0.56, 0.78, 1.0), rot_deg=(48.0, -15.0, 135.0), angle_deg=16.0)

    cam_obj, cam_data = configure_eevee_render(1600, 900, quality=86)
    renders = {}

    # 1. `city_1_skyline_aerial.jpg` — Elevated snowy vista framing FULL Hero Spire crown + Plaza Dome + Viaduct + Mountains!
    bpy.context.scene.view_settings.exposure = -0.15
    aim_camera(cam_obj, cam_data, eye=(-132.0, -435.0, 185.0), target=(14.0, 15.0, 102.0), lens=25.0)
    p1 = os.path.join(CITY_OUT, "city_1_skyline_aerial.jpg")
    renders["city_1_skyline_aerial.jpg"] = render_to_jpeg(p1)

    # 2. `city_2_hero_spire_plaza.jpg` — Unobstructed dramatic low-angle plaza vista looking across Plaza Dome up FULL Hero Spire!
    bpy.context.scene.view_settings.exposure = -0.15
    aim_camera(cam_obj, cam_data, eye=(-54.0, -178.0, 28.0), target=(6.0, 20.0, 118.0), lens=21.0)
    p2 = os.path.join(CITY_OUT, "city_2_hero_spire_plaza.jpg")
    renders["city_2_hero_spire_plaza.jpg"] = render_to_jpeg(p2)

    # 3. `city_3_lobby_interior.jpg` — Inside walkable Hero Spire grand atrium lobby looking out glazed arches!
    # The hero spire in the demo is placed at (0, 25, 0) rotated -18 deg around Z.
    spire_loc = Vector((0.0, 25.0, 0.0))
    spire_rot = Euler((0.0, 0.0, math.radians(-18.0)), "XYZ").to_matrix()

    def in_spire(local_pt: Tuple[float, float, float]) -> Tuple[float, float, float]:
        w = spire_loc + spire_rot @ Vector(local_pt)
        return (w.x, w.y, w.z)

    # Carefully balanced architectural lobby lights (NO overexposure!) so dark marble, cedar slats & holo monolith pop!
    add_light("LobbyAtriumWarm", "POINT", in_spire((0.0, 6.0, 16.5)), energy=6500.0, color=(1.0, 0.84, 0.64), size=3.5)
    add_light("LobbyAtriumCyan", "POINT", in_spire((0.0, -4.0, 11.5)), energy=4200.0, color=(0.45, 0.88, 1.0), size=2.8)
    add_light("LobbyEntryBounce", "POINT", in_spire((-4.5, 14.0, 5.5)), energy=2400.0, color=(1.0, 0.90, 0.78), size=2.5)

    # Add 4 human scale figures strolling in the grand lobby
    for fl, fyaw in (((-4.8, -9.5, 0.0), 15.0), ((4.6, -12.5, 0.0), -35.0), ((-7.2, -3.5, 0.0), 65.0), ((12.5, -4.0, 8.35), -90.0)):
        add_scale_figure(in_spire(fl), yaw_deg=fyaw - 18.0, color=(0.14, 0.19, 0.26))

    bpy.context.scene.view_settings.exposure = -0.35
    aim_camera(cam_obj, cam_data, eye=in_spire((-7.4, 17.8, 3.0)), target=in_spire((0.6, -18.0, 6.4)), lens=20.0)
    p3 = os.path.join(CITY_OUT, "city_3_lobby_interior.jpg")
    renders["city_3_lobby_interior.jpg"] = render_to_jpeg(p3)

    return {
        "manifest": manifest_path,
        "assets": {k: {"tris": v[2]["triangles"], "col_tris": v[2]["collision_triangles"], "dims": v[2]["dimensions_m"]} for k, v in kit.items()},
        "demo": demo_meta,
        "renders": renders,
    }


# ---------------------------------------------------------------------------
# PART 2: Orbital Space Station Export + 3 Orbital Station Beauty Renders
# ---------------------------------------------------------------------------

def setup_space_world() -> None:
    scene = bpy.context.scene
    world = bpy.data.worlds.new("DeepOrbitSpace")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")

    # Crisp multi-scale procedural starfield on true velvet black deep space
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 340.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (1.0, 0.96, 0.90, 1.0)
    ramp.color_ramp.elements[1].position = 0.032
    ramp.color_ramp.elements[1].color = (0.0018, 0.0024, 0.0055, 1.0)

    nt.links.new(tex_coord.outputs["Generated"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    scene.world = world


def build_orbital_planet_backdrop() -> List[bpy.types.Object]:
    """Distant curved sunlit orbital planet with shadeless day-night terminator & luminous atmosphere limb!"""
    created: List[bpy.types.Object] = []

    # Placed 13,400 m away (radius 6,400 m) so its curved horizon arcs gracefully across the
    # lower-right of the orbital frame against deep star-studded black space (NEVER receives station shadow!).
    planet_r = 6400.0
    planet_center = (8200.0, 6200.0, -8600.0)

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=64, radius=planet_r)
    for f in bm.faces:
        f.smooth = True
    pmesh = bpy.data.meshes.new("orbital_planet")
    bm.to_mesh(pmesh)
    bm.free()

    # Pure Emission shader driven by procedural desert-ochre/slate terrain + spherical day-night terminator + Fresnel limb!
    pmat = bpy.data.materials.new("planet_surface_mat")
    pmat.use_nodes = True
    nt = pmat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 5.5
    noise.inputs["Detail"].default_value = 9.0
    noise.inputs["Roughness"].default_value = 0.62
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (0.14, 0.16, 0.22, 1.0)  # Deep basalt sea / canyon shadows
    e_mid = ramp.color_ramp.elements.new(0.54)
    e_mid.color = (0.58, 0.42, 0.28, 1.0)  # Sunlit terracotta & ochre continents
    ramp.color_ramp.elements[2].position = 0.76
    ramp.color_ramp.elements[2].color = (0.86, 0.80, 0.70, 1.0)  # Swirling pale cloud bands

    # Spherical day-night terminator (sun direction roughly from (-0.65, -0.45, +0.60))
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_sun = nt.nodes.new("ShaderNodeVectorMath")
    dot_sun.operation = "DOT_PRODUCT"
    dot_sun.inputs[1].default_value = (-0.62, -0.42, 0.66)
    term_ramp = nt.nodes.new("ShaderNodeValToRGB")
    term_ramp.color_ramp.elements[0].position = -0.18
    term_ramp.color_ramp.elements[0].color = (0.015, 0.022, 0.042, 1.0)  # Night side deep navy
    term_ramp.color_ramp.elements[1].position = 0.35
    term_ramp.color_ramp.elements[1].color = (1.0, 0.96, 0.90, 1.0)  # Full sunlit side

    lit_surf = nt.nodes.new("ShaderNodeMix")
    lit_surf.data_type = "RGBA"
    lit_surf.blend_type = "MULTIPLY"
    lit_surf.inputs["Factor"].default_value = 1.0

    # Atmospheric limb scatter (cyan-gold Rayleigh glow near planet horizon edge!)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.32
    atmo_ramp = nt.nodes.new("ShaderNodeValToRGB")
    atmo_ramp.color_ramp.elements[0].position = 0.42
    atmo_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    atmo_ramp.color_ramp.elements[1].position = 0.94
    atmo_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

    mix_atmo = nt.nodes.new("ShaderNodeMix")
    mix_atmo.data_type = "RGBA"
    mix_atmo.inputs["B"].default_value = (0.52, 0.78, 1.00, 1.0)  # Luminous azure-cyan orbital atmosphere limb!

    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(geom.outputs["Normal"], dot_sun.inputs[0])
    nt.links.new(dot_sun.outputs["Value"], term_ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], lit_surf.inputs["A"])
    nt.links.new(term_ramp.outputs["Color"], lit_surf.inputs["B"])
    nt.links.new(lw.outputs["Facing"], atmo_ramp.inputs["Fac"])
    nt.links.new(atmo_ramp.outputs["Color"], mix_atmo.inputs["Factor"])
    nt.links.new(lit_surf.outputs["Result"], mix_atmo.inputs["A"])
    nt.links.new(mix_atmo.outputs["Result"], emit.inputs["Color"])
    emit.inputs["Strength"].default_value = 1.15
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    pmesh.materials.append(pmat)

    pobj = bpy.data.objects.new("orbital_planet", pmesh)
    pobj.location = Vector(planet_center)
    if hasattr(pobj, "visible_shadow"):
        pobj.visible_shadow = False
    bpy.context.scene.collection.objects.link(pobj)
    created.append(pobj)

    return created


def run_station_pipeline() -> dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(STATION_OUT, exist_ok=True)

    kit, asm_root, asm_meta = station_kit.build_station_kit()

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

    for o in asm_objs:
        o.hide_viewport = False
        o.hide_render = False
    export_hierarchy_glb(asm_root, os.path.join(STATION_OUT, "stn_reststop_assembled.glb"))
    manifest_path = station_kit.write_station_manifest(STATION_OUT, kit, asm_meta)

    # Set up dramatic orbital lighting, crisp starfield & curved glowing planet limb!
    setup_space_world()
    build_orbital_planet_backdrop()
    add_light("OrbitalSunKey", "SUN", (-400.0, -500.0, 350.0), energy=6.5, color=(1.0, 0.94, 0.85), rot_deg=(54.0, 18.0, -32.0), angle_deg=0.55)
    add_light("PlanetAlbedoBounce", "SUN", (400.0, 500.0, -450.0), energy=1.45, color=(0.68, 0.82, 1.0), rot_deg=(-128.0, -15.0, 145.0), angle_deg=24.0)
    add_light("StarRimWarm", "SUN", (-420.0, 380.0, 220.0), energy=0.85, color=(0.95, 0.72, 0.48), rot_deg=(42.0, -28.0, 120.0), angle_deg=14.0)

    cam_obj, cam_data = configure_eevee_render(1600, 900, quality=86)
    bpy.context.scene.view_settings.exposure = 0.05
    renders = {}

    # 1. `stn_1_orbit_hero.jpg` — Full 3/4 orbital hero framing ALL sails, 4 arms & ventral cryo mast over curved planet limb!
    aim_camera(cam_obj, cam_data, eye=(-540.0, -560.0, 145.0), target=(10.0, 5.0, -8.0), lens=24.0, clip_end=60000.0, roll_deg=-11.0)
    p1 = os.path.join(STATION_OUT, "stn_1_orbit_hero.jpg")
    renders["stn_1_orbit_hero.jpg"] = render_to_jpeg(p1)

    # 2. `stn_2_hangar_ring_closeup.jpg` — Dramatic close-up of smooth core, deep recessed hangar bays, hab ring & swept V-sails!
    aim_camera(cam_obj, cam_data, eye=(-235.0, -225.0, 62.0), target=(-8.0, 12.0, 34.0), lens=29.0, clip_end=60000.0, roll_deg=-5.0)
    p2 = os.path.join(STATION_OUT, "stn_2_hangar_ring_closeup.jpg")
    renders["stn_2_hangar_ring_closeup.jpg"] = render_to_jpeg(p2)

    # 3. `stn_3_galleria_interior.jpg` — Inside walkable Galleria Atrium looking out angled viewports at hab ring & planet limb!
    # Calibrated interior lighting (NO blow-out!) so dark titanium, warm shopfronts, holo core & space vista outside all read crisply!
    add_light("GalleriaCoreCyan", "POINT", (0.0, 0.0, 10.5), energy=7500.0, color=(0.35, 0.86, 1.0), size=3.5)
    add_light("GalleriaConcourseWarm", "POINT", (-14.0, -14.0, 11.5), energy=6500.0, color=(1.0, 0.78, 0.50), size=3.5)
    add_light("GalleriaPromenadeWarm", "POINT", (16.0, 14.0, 10.5), energy=4500.0, color=(0.98, 0.84, 0.66), size=3.5)

    # Add human scale figures enjoying the orbital view & walking the mezzanine
    for fl, fyaw in (
        ((6.5, 22.0, 0.0), -15.0),
        ((-5.5, 19.5, 0.0), 25.0),
        ((15.5, 11.5, 0.0), -50.0),
        ((-17.5, -14.0, 7.75), 40.0),
        ((17.5, -14.5, 7.75), -40.0),
    ):
        add_scale_figure(fl, yaw_deg=fyaw, color=(0.24, 0.28, 0.34))

    bpy.context.scene.view_settings.exposure = -0.10
    aim_camera(cam_obj, cam_data, eye=(-18.5, -18.5, 3.6), target=(22.0, 32.0, 5.2), lens=20.0, clip_end=60000.0, roll_deg=0.0)
    p3 = os.path.join(STATION_OUT, "stn_3_galleria_interior.jpg")
    renders["stn_3_galleria_interior.jpg"] = render_to_jpeg(p3)

    return {
        "manifest": manifest_path,
        "assets": {k: {"tris": v[2]["triangles"], "col_tris": v[2]["collision_triangles"], "dims": v[2]["dimensions_m"]} for k, v in kit.items()},
        "demo": asm_meta,
        "renders": renders,
    }


def main() -> None:
    t0 = time.time()
    city_report = run_city_pipeline()
    t1 = time.time()
    station_report = run_station_pipeline()
    t2 = time.time()

    summary = {
        "elapsed_s": {"city": round(t1 - t0, 2), "station": round(t2 - t1, 2), "total": round(t2 - t0, 2)},
        "city": city_report,
        "station": station_report,
    }
    print("=== PILLAR_2C_SUMMARY_START ===")
    print(json.dumps(summary, indent=2))
    print("=== PILLAR_2C_SUMMARY_END ===")


if __name__ == "__main__":
    main()

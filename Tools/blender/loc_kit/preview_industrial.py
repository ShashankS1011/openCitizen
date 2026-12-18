"""Builds, exports, and renders Pass 2 AAA Cycles beauty previews for the Tier-2 Industrial Outpost Kit.

Usage (ALWAYS run on AWS Cloud Blender worker — NEVER local Mac Blender!):
    python3 Tools/cloud_blender.py blender Tools/blender/loc_kit/preview_industrial.py \
      --sync-in SourceAssets/generated/location_textures \
      --sync-out SourceAssets/generated/loc_kit/industrial

Outputs into SourceAssets/generated/loc_kit/industrial/:
  - 8 visual GLBs (<name>.glb) + 8 collision GLBs (<name>_c.glb)
  - industrial_kit.json (dimensions, sockets, walk_net, interior_bounds, lights, composed parts)
  - 5 photorealistic 1280x720 Cycles beauty JPEGs:
      1. ind_1_compound_aerial.jpg
      2. ind_2_derricks_silos_closeup.jpg
      3. ind_3_ops_building_exterior.jpg
      4. ind_4_ops_building_interior.jpg
      5. ind_5_kit_catalogue.jpg
"""

from __future__ import annotations

import math
import os
import random
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))
OUT_DIR = os.path.join(PROJECT_DIR, "SourceAssets", "generated", "loc_kit", "industrial")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import industrial as ind  # noqa: E402


# ---------------------------------------------------------------------------
# Cycles Renderer & Physical Golden-Hour Sky / Studio Lighting Helpers
# ---------------------------------------------------------------------------
def configure_cycles(scene: bpy.types.Scene, samples: int = 40) -> None:
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = 0.0


def clear_scene_objects(scene: bpy.types.Scene) -> None:
    for obj in list(scene.collection.objects):
        scene.collection.objects.unlink(obj)


def setup_golden_hour_sky(
    scene: bpy.types.Scene,
    sun_elev_deg: float = 21.0,
    sun_azim_deg: float = -36.0,
    sky_strength: float = 0.48,
    sun_energy: float = 5.4,
    sun_color: tuple[float, float, float] = (1.0, 0.90, 0.76),
) -> bpy.types.Object:
    """Physically-based Nishita atmospheric sky dome + crisp golden-hour directional sun."""
    world = bpy.data.worlds.new("GoldenHourWorld")
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = sky_strength

    used_nishita = False
    try:
        sky = nt.nodes.new("ShaderNodeTexSky")
        if hasattr(sky, "sky_type"):
            sky.sky_type = "NISHITA"
        if hasattr(sky, "sun_disc"):
            sky.sun_disc = False
        if hasattr(sky, "sun_elevation"):
            sky.sun_elevation = math.radians(sun_elev_deg)
        if hasattr(sky, "sun_rotation"):
            sky.sun_rotation = math.radians(sun_azim_deg + 180.0)
        if hasattr(sky, "air_density"):
            sky.air_density = 1.35
        if hasattr(sky, "dust_density"):
            sky.dust_density = 1.65
        if hasattr(sky, "ozone_density"):
            sky.ozone_density = 1.20
        nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
        used_nishita = True
    except Exception:
        pass

    if not used_nishita:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.76, 0.56, 0.40, 1.0)
        el = ramp.color_ramp.elements.new(0.18)
        el.color = (0.44, 0.52, 0.64, 1.0)
        ramp.color_ramp.elements[2].position = 0.58
        ramp.color_ramp.elements[2].color = (0.14, 0.25, 0.44, 1.0)
        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 1.15

    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    scene.world = world

    # Crisp golden-hour low-angle key sun casting long architectural shadows!
    sun_data = bpy.data.lights.new("GoldenSun", "SUN")
    sun_data.energy = sun_energy
    sun_data.angle = math.radians(1.1)
    sun_data.color = sun_color
    sun_obj = bpy.data.objects.new("GoldenSun", sun_data)
    sun_obj.rotation_euler = (
        math.radians(90.0 - sun_elev_deg),
        math.radians(8.0),
        math.radians(sun_azim_deg),
    )
    scene.collection.objects.link(sun_obj)
    return sun_obj


def setup_studio_world(scene: bpy.types.Scene) -> None:
    """High-contrast dark architectural studio cyclorama lighting (matches Tier-1 atomic catalogue bar)."""
    world = bpy.data.worlds.new("StudioWorld")
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.92
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.18, 0.21, 0.25, 1.0)
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = (0.09, 0.11, 0.14, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    scene.world = world

    # Warm architectural key sun + cool rim light
    key = bpy.data.lights.new("StudioKey", "SUN")
    key.energy = 4.4
    key.angle = math.radians(2.2)
    key.color = (1.0, 0.95, 0.88)
    kobj = bpy.data.objects.new("StudioKey", key)
    kobj.rotation_euler = (math.radians(52.0), math.radians(12.0), math.radians(-38.0))
    scene.collection.objects.link(kobj)

    rim = bpy.data.lights.new("StudioRim", "SUN")
    rim.energy = 1.6
    rim.angle = math.radians(5.0)
    rim.color = (0.68, 0.82, 1.0)
    robj = bpy.data.objects.new("StudioRim", rim)
    robj.rotation_euler = (math.radians(64.0), math.radians(-10.0), math.radians(142.0))
    scene.collection.objects.link(robj)


def add_point_light(
    scene: bpy.types.Scene,
    name: str,
    pos: tuple[float, float, float],
    rgb: tuple[float, float, float],
    energy: float,
    radius: float = 0.6,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, "POINT")
    ldata.color = rgb
    ldata.energy = energy
    ldata.shadow_soft_size = radius
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = pos
    scene.collection.objects.link(lobj)
    return lobj


def add_ceiling_area_light(
    scene: bpy.types.Scene,
    name: str,
    pos: tuple[float, float, float],
    rgb: tuple[float, float, float],
    energy: float,
    size_x: float = 2.2,
    size_y: float = 0.45,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, "AREA")
    ldata.shape = "RECTANGLE"
    ldata.size = size_x
    ldata.size_y = size_y
    ldata.color = rgb
    ldata.energy = energy
    if hasattr(ldata, "spread"):
        ldata.spread = math.radians(115.0)
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = pos
    lobj.rotation_euler = (0.0, 0.0, 0.0)
    if hasattr(lobj, "visible_glossy"):
        lobj.visible_glossy = False
    scene.collection.objects.link(lobj)
    return lobj


def set_camera(
    scene: bpy.types.Scene,
    eye: tuple[float, float, float],
    target: tuple[float, float, float],
    lens: float = 32.0,
) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.1
    cam_data.clip_end = 3000.0
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    cam_obj.location = Vector(eye)
    direction = Vector(target) - Vector(eye)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


# ---------------------------------------------------------------------------
# High-Detail Weathered Alpine-Basalt Highland Terrain & Sculpted Boulders
# (ZERO low-poly cone trees — pure photorealistic frontier highland & scree!)
# ---------------------------------------------------------------------------
def _make_highland_terrain_material() -> bpy.types.Material:
    mat = bpy.data.materials.get("HighlandTerrainMat")
    if mat:
        return mat
    mat = bpy.data.materials.new("HighlandTerrainMat")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Specular IOR Level"].default_value = 0.28

    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    # Macro highland earth/moss/gravel variation
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.045
    n_macro.inputs["Detail"].default_value = 12.0
    n_macro.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    # Mid-scale fractured rocky strata (Voronoi F1/Edge)
    vor_rock = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_rock.feature = "DISTANCE_TO_EDGE"
    vor_rock.inputs["Scale"].default_value = 0.24
    nt.links.new(tc.outputs["Object"], vor_rock.inputs["Vector"])

    # Micro scree/gravel grit
    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 1.45
    n_micro.inputs["Detail"].default_value = 14.0
    n_micro.inputs["Roughness"].default_value = 0.78
    nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])

    # Alpine highland palette: weathered dark basalt scree, muted moss, ochre mineral gravel
    ramp_g = nt.nodes.new("ShaderNodeValToRGB")
    ramp_g.color_ramp.elements[0].position = 0.20
    ramp_g.color_ramp.elements[0].color = (0.042, 0.045, 0.046, 1.0)
    e1 = ramp_g.color_ramp.elements.new(0.45)
    e1.color = (0.068, 0.078, 0.054, 1.0)
    e2 = ramp_g.color_ramp.elements.new(0.68)
    e2.color = (0.118, 0.104, 0.082, 1.0)
    ramp_g.color_ramp.elements[3].position = 0.85
    ramp_g.color_ramp.elements[3].color = (0.074, 0.076, 0.080, 1.0)
    nt.links.new(n_macro.outputs["Fac"], ramp_g.inputs["Fac"])

    # Exposed dark basalt rock on steeper slopes (Normal.Z < 0.90)
    slope_ramp = nt.nodes.new("ShaderNodeValToRGB")
    slope_ramp.color_ramp.elements[0].position = 0.76
    slope_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    slope_ramp.color_ramp.elements[1].position = 0.93
    slope_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(sep_n.outputs["Z"], slope_ramp.inputs["Fac"])

    mix_slope = nt.nodes.new("ShaderNodeMix")
    mix_slope.data_type = "RGBA"
    mix_slope.inputs[7].default_value = (0.056, 0.060, 0.066, 1.0)
    nt.links.new(slope_ramp.outputs["Color"], mix_slope.inputs["Factor"])
    nt.links.new(ramp_g.outputs["Color"], mix_slope.inputs[6])

    # Modulate crisp grit & rock crevice variation into color & roughness
    mix_grit = nt.nodes.new("ShaderNodeMix")
    mix_grit.data_type = "RGBA"
    mix_grit.blend_type = "MULTIPLY"
    mix_grit.inputs["Factor"].default_value = 0.45
    nt.links.new(mix_slope.outputs[2], mix_grit.inputs[6])
    nt.links.new(n_micro.outputs["Color"], mix_grit.inputs[7])
    nt.links.new(mix_grit.outputs[2], bsdf.inputs["Base Color"])

    rough_map = nt.nodes.new("ShaderNodeMapRange")
    rough_map.inputs["To Min"].default_value = 0.76
    rough_map.inputs["To Max"].default_value = 0.97
    nt.links.new(n_micro.outputs["Fac"], rough_map.inputs["Value"])
    nt.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

    # Strong multi-scale rocky crag & gravel bump normal relief
    bump0 = nt.nodes.new("ShaderNodeBump")
    bump0.inputs["Strength"].default_value = 0.58
    bump0.inputs["Distance"].default_value = 0.55
    nt.links.new(vor_rock.outputs["Distance"], bump0.inputs["Height"])

    bump1 = nt.nodes.new("ShaderNodeBump")
    bump1.inputs["Strength"].default_value = 0.55
    bump1.inputs["Distance"].default_value = 0.35
    nt.links.new(n_macro.outputs["Fac"], bump1.inputs["Height"])
    nt.links.new(bump0.outputs["Normal"], bump1.inputs["Normal"])

    bump2 = nt.nodes.new("ShaderNodeBump")
    bump2.inputs["Strength"].default_value = 0.65
    bump2.inputs["Distance"].default_value = 0.10
    nt.links.new(n_micro.outputs["Fac"], bump2.inputs["Height"])
    nt.links.new(bump1.outputs["Normal"], bump2.inputs["Normal"])
    nt.links.new(bump2.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_basalt_boulder_material() -> bpy.types.Material:
    mat = bpy.data.materials.get("BasaltBoulderMat")
    if mat:
        return mat
    mat = bpy.data.materials.new("BasaltBoulderMat")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 1.6
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.4
    noise.inputs["Detail"].default_value = 10.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.045, 0.048, 0.054, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.115, 0.112, 0.104, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.88

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.12
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_highland_terrain(scene: bpy.types.Scene, compound_mode: bool = True) -> None:
    """High-resolution ridged basalt highland terrain + sculpted craggy boulder outcrops (NO low-poly trees!)."""
    bm = bmesh.new()
    size = 560.0
    segs = 160
    bmesh.ops.create_grid(bm, x_segments=segs, y_segments=segs, size=size * 0.5)

    def terrain_z(x: float, y: float) -> float:
        if compound_mode:
            dx = max(0.0, max(-84.0 - x, x - 34.0))
            dy = max(0.0, max(-34.0 - y, y - 36.0))
        else:
            dx = max(0.0, max(-15.0 - x, x - 15.0))
            dy = max(0.0, max(-16.0 - y, y - 14.0))
        dist = math.hypot(dx, dy)
        blend = min(1.0, max(0.0, (dist - 3.0) / 36.0))
        blend = blend * blend * (3.0 - 2.0 * blend)

        # Ridged fractal alpine highland hills & distant craggy mountain backdrop
        h1 = 9.5 * math.sin(x * 0.017 + 0.5) * math.cos(y * 0.015 - 0.25)
        h2 = 4.2 * (1.0 - abs(math.sin(x * 0.038 - y * 0.031 + 0.4)))
        h3 = 1.6 * math.cos(x * 0.088 + y * 0.076)
        h4 = 0.45 * math.sin(x * 0.21 - y * 0.19)
        ridge = max(0.0, (y - 42.0) * 0.46) + max(0.0, (x - 46.0) * 0.28)
        front_dip = -min(4.8, max(0.0, (-38.0 - y) * 0.07))
        base_under = -1.15 + 0.35 * math.sin(x * 0.045) if compound_mode else -0.45
        return base_under * (1.0 - blend) + (h1 + h2 + h3 + h4 + ridge + front_dip - 1.4) * blend

    for v in bm.verts:
        v.co.z = terrain_z(v.co.x, v.co.y)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("HighlandTerrain")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    mesh.materials.append(_make_highland_terrain_material())
    scene.collection.objects.link(bpy.data.objects.new("HighlandTerrain", mesh))

    # High-poly sculpted displaced basalt rock outcrops & talus boulder clusters!
    rng = random.Random(42)
    rock_bm = bmesh.new()
    if compound_mode:
        clusters = [
            (37.5, -14.0, 5.2, 5), (42.0, 4.0, 4.4, 4), (38.0, 26.0, 5.5, 5),
            (-52.0, -24.0, 4.6, 5), (-72.0, -18.0, 4.2, 4), (-38.0, 46.0, 5.8, 5),
            (18.0, 46.0, 5.2, 5), (-8.0, 44.0, 4.4, 4), (-86.0, 28.0, 5.4, 4),
            (54.0, -34.0, 6.0, 4), (-18.0, -44.0, 3.4, 4), (48.0, 38.0, 6.2, 4),
        ]
    else:
        clusters = [
            (-19.0, 12.0, 3.2, 4), (21.0, 15.0, 3.6, 4), (-22.0, -6.0, 2.8, 3),
            (24.0, -8.0, 3.0, 3), (0.0, 26.0, 4.5, 4),
        ]

    for cx, cy, base_r, count in clusters:
        for bi in range(count):
            rx = cx + (0.0 if bi == 0 else rng.uniform(-base_r * 1.4, base_r * 1.4))
            ry = cy + (0.0 if bi == 0 else rng.uniform(-base_r * 1.4, base_r * 1.4))
            rr = base_r * (1.0 if bi == 0 else rng.uniform(0.32, 0.68))
            rz = terrain_z(rx, ry) - rr * 0.28
            sx = rng.uniform(1.1, 1.65)
            sy = rng.uniform(0.85, 1.35)
            sz = rng.uniform(0.42, 0.78)
            yaw = rng.uniform(0.0, math.tau)
            res = bmesh.ops.create_icosphere(rock_bm, subdivisions=3, radius=rr)
            # Displace vertices deterministically into craggy stratified basalt outcrops
            phase = rng.uniform(0.0, 10.0)
            rot_m = Matrix.Rotation(yaw, 4, "Z")
            for v in res["verts"]:
                p = v.co
                disp = (
                    0.18 * math.sin(p.x * 1.3 + phase) * math.cos(p.y * 1.1 - phase)
                    + 0.11 * math.cos(p.z * 2.4 + p.x * 0.9)
                    - 0.08 * abs(math.sin(p.y * 1.9 + p.z * 1.7))
                )
                v.co = p * (1.0 + disp)
                v.co.x *= sx
                v.co.y *= sy
                v.co.z *= sz
                v.co = (rot_m @ v.co) + Vector((rx, ry, rz))

    bmesh.ops.recalc_face_normals(rock_bm, faces=rock_bm.faces)
    rmesh = bpy.data.meshes.new("BasaltOutcrops")
    rock_bm.to_mesh(rmesh)
    rock_bm.free()
    for p in rmesh.polygons:
        p.use_smooth = True
    rmesh.materials.append(_make_basalt_boulder_material())
    scene.collection.objects.link(bpy.data.objects.new("BasaltOutcrops", rmesh))


def make_studio_floor(scene: bpy.types.Scene, z: float = -0.35) -> None:
    """Clean dark matte architectural studio floor with subtle concrete roughness variation."""
    bpy.ops.mesh.primitive_plane_add(size=480.0, location=(0.0, 0.0, z))
    floor = bpy.context.active_object
    mat = bpy.data.materials.new("StudioSlateFloor")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.14, 0.155, 0.175, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.72
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    floor.data.materials.append(mat)


def render_shot(scene: bpy.types.Scene, filename: str, samples: int = 40) -> str:
    path = os.path.join(OUT_DIR, filename)
    scene.cycles.samples = samples
    scene.render.filepath = path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    kb = os.path.getsize(path) / 1024.0
    print(f"[preview] rendered {filename} ({kb:.0f} KB) in {time.time() - t0:.1f}s", flush=True)
    return path


# ---------------------------------------------------------------------------
# Main Build, Export & 5-Shot AAA Cycles Beauty Render Pipeline
# ---------------------------------------------------------------------------
def main() -> None:
    t_start = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_cycles(scene, samples=40)

    result = ind.build_and_export_all(OUT_DIR, load_textures=True)
    objects = result["objects"]
    manifest = result["manifest"]

    # =========================================================================
    # SHOT 1: ind_1_compound_aerial.jpg (Full 111x64m Compound Golden-Hour Aerial!)
    # =========================================================================
    clear_scene_objects(scene)
    setup_golden_hour_sky(scene, sun_elev_deg=22.0, sun_azim_deg=-38.0, sky_strength=0.52, sun_energy=5.6)
    build_highland_terrain(scene, compound_mode=True)
    comp_obj = objects["ind_outpost_compound"]
    comp_obj.location = (0.0, 0.0, 0.0)
    scene.collection.objects.link(comp_obj)
    # Rich molten orange-red core bounce lights at the 3 hero derrick crucibles
    for i, dy in enumerate((-12.8, 3.6, 20.0)):
        add_point_light(scene, f"MoltenGlow_{i}", (22.0, dy - 1.2, 4.1), (1.0, 0.24, 0.02), energy=30000.0, radius=1.5)
    # Warm interior glow visible through Ops Building panoramic windows in aerial shot
    add_ceiling_area_light(scene, "AerialOpsGlow", (-14.5, -13.5, 4.35), (1.0, 0.90, 0.72), energy=2600.0, size_x=6.0, size_y=4.0)
    set_camera(scene, eye=(-72.0, -90.0, 52.0), target=(-15.0, 4.5, 8.0), lens=30.0)
    render_shot(scene, "ind_1_compound_aerial.jpg", samples=40)

    # =========================================================================
    # SHOT 2: ind_2_derricks_silos_closeup.jpg (Dramatic Low-Angle Hero Rigs & Silos!)
    # =========================================================================
    set_camera(scene, eye=(-5.2, -26.5, 6.2), target=(16.8, 4.5, 13.5), lens=26.0)
    render_shot(scene, "ind_2_derricks_silos_closeup.jpg", samples=44)

    # =========================================================================
    # SHOT 3: ind_3_ops_building_exterior.jpg (Tier-1 Composed Ops Center Exterior!)
    # =========================================================================
    clear_scene_objects(scene)
    setup_golden_hour_sky(scene, sun_elev_deg=20.0, sun_azim_deg=-46.0, sky_strength=0.55, sun_energy=5.5)
    build_highland_terrain(scene, compound_mode=False)
    # Ground Ops Building cleanly on our 24x24m Foundation Deck (zero floating edges, NO stick figure!)
    deck_obj = objects["ind_foundation_deck"]
    deck_obj.location = (0.0, -2.0, 0.0)
    scene.collection.objects.link(deck_obj)
    ops_obj = objects["ind_ops_building_walkable"]
    ops_obj.location = (0.0, 0.0, 0.0)
    scene.collection.objects.link(ops_obj)
    # Architectural porch & balanced interior ceiling area lights (reveals floor seams, bevels & holo glow!)
    add_ceiling_area_light(scene, "OpsPorchArea", (-2.0, -7.0, 3.85), (1.0, 0.92, 0.78), energy=420.0, size_x=2.8, size_y=0.45)
    add_ceiling_area_light(scene, "OpsIntArea1",  ( 2.0, -2.5, 4.30), (1.0, 0.92, 0.78), energy=420.0, size_x=2.4, size_y=0.45)
    add_ceiling_area_light(scene, "OpsIntArea2",  ( 5.5, -2.5, 4.30), (1.0, 0.92, 0.78), energy=420.0, size_x=2.4, size_y=0.45)
    add_ceiling_area_light(scene, "OpsIntArea3",  ( 2.0,  2.5, 4.30), (1.0, 0.92, 0.78), energy=420.0, size_x=2.4, size_y=0.45)
    add_ceiling_area_light(scene, "OpsIntArea4",  ( 5.5,  2.5, 4.30), (1.0, 0.92, 0.78), energy=420.0, size_x=2.4, size_y=0.45)
    add_point_light(scene, "OpsHoloBounce", (1.95, 0.15, 2.55), (0.10, 0.85, 1.0), energy=460.0, radius=0.8)
    set_camera(scene, eye=(15.5, -24.5, 4.8), target=(-0.6, -1.5, 4.6), lens=32.0)
    render_shot(scene, "ind_3_ops_building_exterior.jpg", samples=44)

    # =========================================================================
    # SHOT 4: ind_4_ops_building_interior.jpg (Walkable Control Hall + Hero Derrick View!)
    # =========================================================================
    scene.view_settings.exposure = -0.40
    add_ceiling_area_light(scene, "OpsIntAreaWest", (-3.2, 2.5, 4.30), (1.0, 0.92, 0.80), energy=360.0, size_x=2.2, size_y=0.45)
    # Place Hero Thermal Derrick outside East panoramic windows for authentic industrial skyline view!
    derrick_bg = objects["ind_derrick_tower"]
    derrick_bg.location = (25.5, 2.5, 0.2)
    derrick_bg.rotation_euler = (0.0, 0.0, math.radians(-22.0))
    scene.collection.objects.link(derrick_bg)
    add_point_light(scene, "BgDerrickMolten", (24.5, 1.3, 3.0), (1.0, 0.24, 0.02), energy=26000.0, radius=1.4)

    # Clean unobstructed interior framing inside Control Hall (clear of glass vestibule door rails!)
    set_camera(scene, eye=(-1.05, -1.35, 2.82), target=(4.2, 1.05, 2.38), lens=22.0)
    render_shot(scene, "ind_4_ops_building_interior.jpg", samples=52)
    derrick_bg.rotation_euler = (0.0, 0.0, 0.0)
    scene.view_settings.exposure = 0.0

    # =========================================================================
    # SHOT 5: ind_5_kit_catalogue.jpg (Clean Dark Architectural Studio Line-Up!)
    # =========================================================================
    clear_scene_objects(scene)
    setup_studio_world(scene)
    make_studio_floor(scene, z=-0.35)

    placements = [
        ("ind_derrick_tower",         (-34.0,  16.0, 0.0), -22.0),
        ("ind_vertical_silo_cluster", (-14.0,  16.0, 0.0), -14.0),
        ("ind_pressure_dome_silo",    (  6.5,  16.0, 0.0),  14.0),
        ("ind_landing_pad_medium",    ( 36.5,  18.0, 0.0),   0.0),
        ("ind_ops_building_walkable", (-26.0, -14.0, 0.0), -18.0),
        ("ind_cargo_yard_pad",        (  1.5, -14.0, 0.0), -10.0),
        ("ind_foundation_deck",       ( 28.5, -16.0, 0.0),   0.0),
    ]
    for name, loc, yaw in placements:
        obj = objects[name]
        obj.location = loc
        obj.rotation_euler = (0.0, 0.0, math.radians(yaw))
        scene.collection.objects.link(obj)
    add_point_light(scene, "CatMolten", (-34.5, 14.8, 3.0), (1.0, 0.24, 0.02), energy=26000.0, radius=1.3)
    add_ceiling_area_light(scene, "CatOpsGlow", (-25.0, -14.0, 4.35), (1.0, 0.90, 0.75), energy=1400.0, size_x=5.0, size_y=4.0)

    set_camera(scene, eye=(2.0, -83.0, 43.0), target=(2.0, 6.5, 10.5), lens=32.0)
    render_shot(scene, "ind_5_kit_catalogue.jpg", samples=40)

    print(
        f"[preview] ALL DONE in {time.time() - t_start:.1f}s | "
        f"exported {len(manifest['modules'])} GLBs + collision GLBs + 5 AAA beauty renders to {OUT_DIR}",
        flush=True,
    )


if __name__ == "__main__":
    main()

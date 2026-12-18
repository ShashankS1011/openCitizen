"""High-Concept Sci-Fi Homesteads & Coastal Hydro-Village v3 (`homestead_v3`) 5-Shot OptiX Showcase.

Composes & renders 5 breathtaking 1600x900 96-sample Cycles OptiX GPU + OpenImageDenoise shots
into `SourceAssets/generated/loc_kit/homestead_v3/`:

  1. hs3_1_frontier_homestead_golden_vista.jpg  — Golden-hour highland Frontier Homestead & Agri-Arcology
  2. hs3_2_homestead_eyelevel_courtyard.jpg     — Eye-level (z=1.75m) shaded pergola courtyard -> dome & Wyvern
  3. hs3_3_coastal_hydro_village_hero.jpg       — Bright sunlit Pelagos Coastal Hydro-Village hero vista
  4. hs3_4_coastal_village_twilight_cove.jpg    — Magical blue-hour Pelagos twilight cove w/ warm & cyan glow
  5. hs3_5_homestead_living_interior.jpg        — Navigable curved-ribbed Homestead Living & Agri-Lab interior

Integrates:
  - ALL 14 unified-carapace sculptural modules from `homestead_v3_kit.py`
  - Lived-in props & foliage from `micro_kit_frontier.py` (bonsai tree, catenary awnings, crates,
    workbenches, moisture vaporators, civic benches, cable reels, water cisterns)
  - Cultural hardware from `micro_kit_variants.py` (`core_luxury` + `frontier_salvage`),
    harmonized into each settlement's unified material palette (ZERO clashing styles!)
  - Real sculpted 171k-tri Wyvern V4.5 (`SourceAssets/generated/ship_v4/ship.glb`)

ALWAYS run on live NVIDIA L4 GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_homestead_v3.py \\
      --sync-out SourceAssets/generated/loc_kit/homestead_v3
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
import time
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import homestead_v3_kit as hs3  # noqa: E402
from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import micro_kit_variants as mkv  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402

OUT_DIR = hs3.HS3_OUT_DIR
WYVERN_GLB = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v4", "ship.glb")


# ===========================================================================
# 1. Scene Lifecycle, OptiX Render Config, Camera & Atmospheric Lighting
# ===========================================================================
def clear_scene_keep_meshes(scene: bpy.types.Scene) -> None:
    """Clears scene objects, collections, lights & cameras while preserving cached mesh datablocks."""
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


def configure_optix_render(
    scene: bpy.types.Scene,
    *,
    samples: int = 96,
    width: int = 1600,
    height: int = 900,
    exposure: float = 0.0,
) -> dict[str, Any]:
    """Configures Cycles OPTIX RT-core raytracing + GPU OpenImageDenoise (NEVER OPTIX denoiser!)."""
    info = pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = True
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.view_settings.exposure = float(exposure)
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    return info


def set_camera(
    scene: bpy.types.Scene,
    eye: tuple[float, float, float],
    target: tuple[float, float, float],
    *,
    lens: float = 26.0,
    dof_fstop: float | None = None,
) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("HS3_Cam")
    cam_data.lens = float(lens)
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.08
    cam_data.clip_end = 3000.0
    if dof_fstop is not None:
        cam_data.dof.use_dof = True
        cam_data.dof.focus_distance = (Vector(target) - Vector(eye)).length
        cam_data.dof.aperture_fstop = float(dof_fstop)
    cam_obj = bpy.data.objects.new("HS3_Cam", cam_data)
    cam_obj.location = Vector(eye)
    cam_obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


def add_light(
    col: bpy.types.Collection,
    name: str,
    ltype: str,
    loc: tuple[float, float, float],
    energy: float,
    *,
    color: tuple[float, float, float] = (1.0, 1.0, 1.0),
    target: tuple[float, float, float] | None = None,
    size: float = 1.0,
    size_y: float | None = None,
    angle_deg: float = 1.2,
    spot_deg: float = 72.0,
    spot_blend: float = 0.45,
    visible_glossy: bool = True,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, type=ltype)
    ldata.energy = float(energy)
    ldata.color = color
    if ltype == "AREA":
        if size_y is not None:
            ldata.shape = "RECTANGLE"
            ldata.size = float(size)
            ldata.size_y = float(size_y)
        else:
            ldata.size = float(size)
    elif ltype == "POINT":
        ldata.shadow_soft_size = float(size)
    elif ltype == "SPOT":
        ldata.shadow_soft_size = float(size)
        ldata.spot_size = math.radians(spot_deg)
        ldata.spot_blend = float(spot_blend)
    elif ltype == "SUN":
        ldata.angle = math.radians(angle_deg)
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = Vector(loc)
    if target is not None:
        lobj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if not visible_glossy:
        try:
            lobj.visible_glossy = False
            lobj.visible_transmission = False
        except Exception:
            pass
    col.objects.link(lobj)
    return lobj


def set_sky_world(
    scene: bpy.types.Scene,
    *,
    horizon_col: tuple[float, float, float],
    mid_sky_col: tuple[float, float, float],
    zenith_col: tuple[float, float, float],
    ground_col: tuple[float, float, float],
    strength: float = 1.0,
    sun_dir: tuple[float, float, float] | None = None,
    sun_glow_col: tuple[float, float, float] = (1.0, 0.72, 0.36),
    sun_glow_strength: float = 0.0,
    mist_density: float = 0.0,
    mist_color: tuple[float, float, float] = (0.85, 0.88, 0.94),
    mist_anisotropy: float = 0.62,
) -> None:
    """Builds a rich multi-stop atmospheric sky gradient + optional solar horizon bloom & mist."""
    world = bpy.data.worlds.new("HS3_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = float(strength)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.05
    mr.inputs["From Max"].default_value = 0.52
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "B_SPLINE"
    ramp.color_ramp.elements[0].position = 0.00
    ramp.color_ramp.elements[0].color = (*ground_col, 1.0)
    e_hor = ramp.color_ramp.elements.new(0.11)
    e_hor.color = (*horizon_col, 1.0)
    e_mid = ramp.color_ramp.elements.new(0.36)
    e_mid.color = (*mid_sky_col, 1.0)
    ramp.color_ramp.elements[1].position = 0.96
    ramp.color_ramp.elements[1].color = (*zenith_col, 1.0)
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])

    sky_col = ramp.outputs["Color"]

    # Optional directional sun-haze glow along the sky horizon
    if sun_dir is not None and sun_glow_strength > 1e-4:
        sd = Vector(sun_dir).normalized()
        vdot = nt.nodes.new("ShaderNodeVectorMath")
        vdot.operation = "DOT_PRODUCT"
        vdot.inputs[1].default_value = (sd.x, sd.y, sd.z)
        nt.links.new(tc.outputs["Generated"], vdot.inputs[0])
        g_map = nt.nodes.new("ShaderNodeMapRange")
        g_map.clamp = True
        g_map.inputs["From Min"].default_value = 0.62
        g_map.inputs["From Max"].default_value = 1.00
        g_map.inputs["To Min"].default_value = 0.0
        g_map.inputs["To Max"].default_value = 1.0
        nt.links.new(vdot.outputs["Value"], g_map.inputs["Value"])
        g_pow = nt.nodes.new("ShaderNodeMath")
        g_pow.operation = "POWER"
        g_pow.inputs[1].default_value = 3.2
        nt.links.new(g_map.outputs["Result"], g_pow.inputs[0])
        g_mul = nt.nodes.new("ShaderNodeMath")
        g_mul.operation = "MULTIPLY"
        g_mul.inputs[1].default_value = float(sun_glow_strength)
        nt.links.new(g_pow.outputs["Value"], g_mul.inputs[0])
        sky_col = pbr._mix_rgba(nt, "ADD", g_mul.outputs["Value"], sky_col, sun_glow_col, clamp_result=False)

    nt.links.new(sky_col, bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Large homogeneous atmospheric mist box (never clips inside camera frustum!)
    if mist_density > 1e-6:
        scene.cycles.volume_bounces = 0
        scene.cycles.volume_step_rate = 5.0
        scene.cycles.volume_max_steps = 16
        vmat = bpy.data.materials.new("HS3_AtmoMist")
        vmat.use_nodes = True
        mnt = vmat.node_tree
        mnt.nodes.clear()
        mout = mnt.nodes.new("ShaderNodeOutputMaterial")
        vol = mnt.nodes.new("ShaderNodeVolumeScatter")
        vol.inputs["Color"].default_value = (*mist_color, 1.0)
        vol.inputs["Density"].default_value = float(mist_density)
        vol.inputs["Anisotropy"].default_value = float(mist_anisotropy)
        mnt.links.new(vol.outputs["Volume"], mout.inputs["Volume"])
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=640.0)
        vmesh = bpy.data.meshes.new("HS3_MistBox")
        bm.to_mesh(vmesh)
        bm.free()
        vmesh.materials.append(vmat)
        vobj = bpy.data.objects.new("HS3_MistBox", vmesh)
        vobj.location = Vector((0.0, 20.0, 110.0))
        scene.collection.objects.link(vobj)


# ===========================================================================
# 2. Real Sculpted 171k-Tri Wyvern V4.5 Importer (Zero Blocky Placeholders!)
# ===========================================================================
def place_wyvern_ship(
    col: bpy.types.Collection,
    pad_top_center: tuple[float, float, float],
    *,
    yaw_deg: float = -145.0,
    target_length_m: float = 14.5,
    mats: dict[str, bpy.types.Material],
) -> list[bpy.types.Object]:
    """Imports our real 171k-tri sculpted Wyvern V4.5 (`ship_v4/ship.glb`) and grounds it cleanly on the pad."""
    if not os.path.exists(WYVERN_GLB):
        print(f"[preview_homestead_v3] WARNING: Wyvern GLB missing at {WYVERN_GLB}", flush=True)
        return []
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=WYVERN_GLB)
    imported = [o for o in bpy.data.objects if o not in before]
    if not imported:
        return []
    bpy.context.view_layer.update()
    mesh_objs = [o for o in imported if o.type == "MESH"]
    if not mesh_objs:
        return imported

    # Rebind imported UE5 splat slots to crisp Cycles aerospace PBR matching the scene
    mat_hull = mats["hs3_shell_pearl"]
    mat_dark = mats["hs3_gunmetal_forged"]
    mat_ti = mats["hs3_titanium_satin"]
    mat_trim = mats["hs3_accent_livery"]
    mat_glass = mats["hs3_glass_visor"]
    mat_glow = mats["hs3_emissive_hydro_cyan"]
    for o in mesh_objs:
        for slot in o.material_slots:
            mname = (slot.material.name if slot.material else "").lower()
            slot.link = "OBJECT"
            if any(k in mname for k in ("glass", "canopy", "cockpit", "visor")):
                slot.material = mat_glass
            elif any(k in mname for k in ("emiss", "glow", "thrust", "engine_core", "light", "nav")):
                slot.material = mat_glow
            elif any(k in mname for k in ("accent", "stripe", "trim", "orange", "red")):
                slot.material = mat_trim
            elif any(k in mname for k in ("dark", "gear", "gun", "vent", "int", "mech")):
                slot.material = mat_dark
            elif any(k in mname for k in ("metal", "frame", "wing", "steel", "titanium")):
                slot.material = mat_ti
            else:
                slot.material = mat_hull

    pts = [o.matrix_world @ Vector(c) for o in mesh_objs for c in o.bound_box]
    bmin = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    bmax = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ext = bmax - bmin
    sc = target_length_m / max(ext.x, ext.y, 1e-3)

    root = bpy.data.objects.new(f"WyvernV45_{pad_top_center[0]:.0f}_{pad_top_center[1]:.0f}", None)
    col.objects.link(root)
    cx = 0.5 * (bmin.x + bmax.x)
    cy = 0.5 * (bmin.y + bmax.y)
    z_bot = bmin.z
    for o in imported:
        for old_c in list(o.users_collection):
            old_c.objects.unlink(o)
        col.objects.link(o)
        if o.parent is None:
            o.parent = root
            o.location = Vector((o.location.x - cx, o.location.y - cy, o.location.z - z_bot))

    root.scale = Vector((sc, sc, sc))
    root.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    root.location = Vector((pad_top_center[0], pad_top_center[1], pad_top_center[2] + 0.015))
    bpy.context.view_layer.update()
    print(f"[preview_homestead_v3] Landed Wyvern V4.5 ({len(mesh_objs)} meshes, sc={sc:.3f}) at {pad_top_center}", flush=True)
    return [root] + imported


# ===========================================================================
# 3. Sculpted Highland Plateau Terrain & Photoreal Turquoise Coastal Ocean
# ===========================================================================
def _smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 <= e0:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def _ridged_fbm(x: float, y: float) -> float:
    """Deterministic multi-octave craggy ridged geological noise in [0..1] (zero blobby sine hills!)."""
    v1 = 1.0 - abs(math.sin(x * 0.026 + y * 0.019 + math.cos(x * 0.011 - y * 0.015) * 1.4))
    v2 = 1.0 - abs(math.sin(x * 0.061 - y * 0.048 + 1.7 + v1 * 1.1))
    v3 = 1.0 - abs(math.cos(x * 0.135 + y * 0.118 - 0.9))
    v4 = 1.0 - abs(math.sin(x * 0.28 - y * 0.24 + 2.3))
    return (v1 ** 1.6) * 0.52 + (v2 ** 1.5) * 0.28 + (v3 ** 1.4) * 0.13 + v4 * 0.07


def highland_height(x: float, y: float) -> float:
    """Sculpted rocky highland plateau (Z=0.0 flat homestead terrace) ringed by craggy stratified ridges."""
    n1 = math.sin(x * 0.042 + y * 0.031) * math.cos(x * 0.025 - y * 0.045)
    n2 = math.sin(x * 0.11 - y * 0.095 + 1.1) * 0.45 + math.cos(x * 0.082 + y * 0.12) * 0.35
    r_crag = _ridged_fbm(x, y)

    # Keep central homestead plateau & pad footprint dead-flat at Z = 0.0m (ZERO floating props!)
    dx = max(0.0, abs(x - 1.5) - 34.0)
    dy = max(0.0, abs(y - 4.0) - 27.0)
    d_plat = math.hypot(dx, dy)
    if d_plat <= 0.01:
        return 0.0

    # Gentle natural rocky apron transitioning smoothly off the graded plateau
    t_apron = _smoothstep(0.0, 24.0, d_plat)
    z = t_apron * (0.8 + n1 * 1.6 + n2 * 0.65 + (r_crag - 0.4) * 2.2)

    # Craggy distant stratified highland mountain ridges (Y > +54..+195m) with open sky silhouette contrast!
    if y > 52.0:
        tm = _smoothstep(52.0, 180.0, y)
        # Dramatic notched craggy mountain spine with stepped sandstone strata shelves (lower central saddle!)
        saddle = 0.58 + 0.42 * min(1.0, abs(x + 2.0) / 72.0)
        raw_h = tm * (46.0 * saddle * (0.42 + 0.95 * r_crag) + 8.0 * _ridged_fbm(x * 1.9 + 12.0, y * 1.7))
        # Stratified mesa terrace steps
        strata_step = math.floor(raw_h / 5.5) * 0.45 + math.sin(raw_h * 0.65) * 0.95
        z = max(z, raw_h + strata_step + n2 * 1.4)

    # Flanking distant rocky highland bluffs
    if abs(x) > 54.0:
        ts = _smoothstep(54.0, 145.0, abs(x))
        flank = ts * (24.0 * (0.45 + 0.85 * r_crag) + 5.5 * abs(math.sin(y * 0.032)))
        z = max(z, flank + n2 * 1.2)

    # Slight valley drop behind camera (Y < -38m)
    if y < -38.0:
        td = _smoothstep(-38.0, -95.0, y)
        z -= td * 6.0

    return float(z)


def build_highland_terrain_material(name: str = "HS3_HighlandMesaMat") -> bpy.types.Material:
    """Real scanned `red_cliff_rock` + `desert_dirt` blended with warm alpine-steppe ochre/olive grass."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mats = pbr.list_available_materials()
    rock_maps = mats["red_cliff_rock"]["maps"]
    dirt_maps = mats["desert_dirt"]["maps"]

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.32
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    mp_r = nt.nodes.new("ShaderNodeMapping")
    mp_r.inputs["Scale"].default_value = (0.085, 0.085, 0.12)
    nt.links.new(geom.outputs["Position"], mp_r.inputs["Vector"])

    mp_d = nt.nodes.new("ShaderNodeMapping")
    mp_d.inputs["Scale"].default_value = (0.14, 0.14, 0.14)
    nt.links.new(geom.outputs["Position"], mp_d.inputs["Vector"])

    def _tex(mdict, key, cs, vec):
        rel = mdict.get(key)
        if not rel or not (pbr.PBR_LIB_DIR / rel).exists():
            return None
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = pbr._load_image_cached(pbr.PBR_LIB_DIR / rel, colorspace=cs)
        n.projection = "BOX"
        n.projection_blend = 0.28
        nt.links.new(vec, n.inputs["Vector"])
        return n

    r_col = _tex(rock_maps, "col", "sRGB", mp_r.outputs["Vector"])
    r_rough = _tex(rock_maps, "rough", "Non-Color", mp_r.outputs["Vector"])
    r_disp = _tex(rock_maps, "disp", "Non-Color", mp_r.outputs["Vector"])
    d_col = _tex(dirt_maps, "col", "sRGB", mp_d.outputs["Vector"])
    d_rough = _tex(dirt_maps, "rough", "Non-Color", mp_d.outputs["Vector"])
    d_disp = _tex(dirt_maps, "disp", "Non-Color", mp_d.outputs["Vector"])

    # Slope & noise mask: steep cliffs = warm slate-ochre rock; plateau = dry highland earth + muted sage-olive turf
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    flat_mask = pbr._map_range(nt, sep_n.outputs["Z"], 0.68, 0.92, 0.0, 1.0, interp="SMOOTHSTEP")

    n_mac = nt.nodes.new("ShaderNodeTexNoise")
    n_mac.inputs["Scale"].default_value = 0.045
    n_mac.inputs["Detail"].default_value = 6.0
    n_mac.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], n_mac.inputs["Vector"])

    rock_c = pbr._mix_rgba(nt, "MULTIPLY", 1.0, r_col.outputs["Color"] if r_col else (0.45, 0.36, 0.28), (0.76, 0.62, 0.50))
    dirt_c = pbr._mix_rgba(nt, "MULTIPLY", 1.0, d_col.outputs["Color"] if d_col else (0.58, 0.48, 0.35), (0.86, 0.72, 0.56))
    # Subtle patches of warm muted highland sage-olive scrub grass across flat plateau edges!
    grass_mask = pbr._map_range(nt, n_mac.outputs["Fac"], 0.48, 0.76, 0.0, 0.62, interp="SMOOTHSTEP")
    plateau_c = pbr._mix_rgba(nt, "MIX", grass_mask, dirt_c, (0.28, 0.33, 0.19))

    col_final = pbr._mix_rgba(nt, "MIX", flat_mask, rock_c, plateau_c)
    nt.links.new(col_final, bsdf.inputs["Base Color"])

    r_val = pbr._mix_float(nt, flat_mask, r_rough.outputs["Color"] if r_rough else 0.85,
                           d_rough.outputs["Color"] if d_rough else 0.90)
    nt.links.new(pbr._map_range(nt, r_val, 0.0, 1.0, 0.74, 0.96), bsdf.inputs["Roughness"])

    if r_disp and d_disp:
        h_mix = pbr._mix_float(nt, flat_mask, r_disp.outputs["Color"], d_disp.outputs["Color"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.85
        bump.inputs["Distance"].default_value = 0.14
        nt.links.new(h_mix, bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_heightfield_mesh(
    col: bpy.types.Collection,
    name: str,
    height_fn,
    mat: bpy.types.Material,
    *,
    x_range: tuple[float, float] = (-150.0, 150.0),
    y_range: tuple[float, float] = (-95.0, 195.0),
    nx: int = 148,
    ny: int = 148,
) -> bpy.types.Object:
    bm = bmesh.new()
    grid = []
    for iy in range(ny + 1):
        ty = iy / ny
        y = y_range[0] + (y_range[1] - y_range[0]) * ty
        row = []
        for ix in range(nx + 1):
            tx = ix / nx
            x = x_range[0] + (x_range[1] - x_range[0]) * tx
            row.append(bm.verts.new((x, y, height_fn(x, y))))
        grid.append(row)
    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.shade_smooth()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def scatter_highland_boulders(
    col: bpy.types.Collection,
    positions: list[tuple[float, float, float, float]],
    mat: bpy.types.Material,
    seed: int = 42,
) -> None:
    """Adds sculpted faceted-organic rock outcrops firmly embedded in the terrain/coastline."""
    rng = random.Random(seed)
    bm = bmesh.new()
    for idx, (bx, by, bz, rad) in enumerate(positions):
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rad)
        vs = res["verts"]
        sx = rng.uniform(0.85, 1.45)
        sy = rng.uniform(0.85, 1.45)
        sz = rng.uniform(0.55, 0.95)
        yaw = rng.uniform(0.0, math.pi * 2.0)
        cy, syw = math.cos(yaw), math.sin(yaw)
        for v in vs:
            p = v.co
            d = 1.0 + 0.24 * math.sin(p.x * 2.8 + idx) * math.cos(p.y * 3.1 - idx * 0.7) + 0.14 * math.sin(p.z * 4.2 + idx * 1.9)
            lx, ly, lz = p.x * sx * d, p.y * sy * d, p.z * sz * d
            v.co = Vector((bx + lx * cy - ly * syw, by + lx * syw + ly * cy, bz + lz))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"HS3_Boulders_{seed}")
    bm.to_mesh(mesh)
    bm.free()
    mesh.shade_smooth()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(mesh.name, mesh)
    col.objects.link(obj)


def build_pelagos_ocean_and_headlands(
    col: bpy.types.Collection,
    *,
    twilight: bool = False,
) -> None:
    """Builds a photoreal sculpted turquoise coastal ocean surface + dramatic basalt/limestone headlands."""
    # 1. Shimmering Sculpted Multi-Wave Ocean Surface (Z = 0.0m, 460m x 460m, 160x160 grid!)
    bm = bmesh.new()
    sub = 156
    size = 460.0
    half = size * 0.5
    step = size / sub
    grid = []
    for iy in range(sub + 1):
        y = -half + iy * step + 40.0
        row = []
        for ix in range(sub + 1):
            x = -half + ix * step
            swell = (
                0.26 * math.sin(x * 0.11 + y * 0.16)
                + 0.18 * math.cos(x * 0.07 - y * 0.19 + 0.8)
                + 0.08 * math.sin(x * 0.31 + y * 0.27)
                + 0.04 * math.cos(x * 0.58 - y * 0.44)
            )
            row.append(bm.verts.new((x, y, swell)))
        grid.append(row)
    for iy in range(sub):
        for ix in range(sub):
            bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    wmesh = bpy.data.meshes.new("HS3_PelagosOcean")
    bm.to_mesh(wmesh)
    bm.free()
    wmesh.shade_smooth()

    mname = f"HS3_PelagosOceanMat_{'twi' if twilight else 'day'}"
    wmat = bpy.data.materials.get(mname)
    if wmat is None:
        wmat = bpy.data.materials.new(mname)
        wmat.use_nodes = True
        nt = wmat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["IOR"].default_value = 1.333
        bsdf.inputs["Metallic"].default_value = 0.0
        if bsdf.inputs.get("Specular IOR Level") is not None:
            bsdf.inputs["Specular IOR Level"].default_value = 0.62
        if bsdf.inputs.get("Coat Weight") is not None:
            bsdf.inputs["Coat Weight"].default_value = 0.85
            bsdf.inputs["Coat Roughness"].default_value = 0.03
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        # Macro ocean swells + fine wind capillary ripples
        n1 = nt.nodes.new("ShaderNodeTexNoise")
        n1.inputs["Scale"].default_value = 0.18
        n1.inputs["Detail"].default_value = 8.0
        n1.inputs["Roughness"].default_value = 0.56
        nt.links.new(geom.outputs["Position"], n1.inputs["Vector"])

        n2 = nt.nodes.new("ShaderNodeTexNoise")
        n2.inputs["Scale"].default_value = 1.65
        n2.inputs["Detail"].default_value = 7.0
        n2.inputs["Roughness"].default_value = 0.62
        nt.links.new(geom.outputs["Position"], n2.inputs["Vector"])

        n3 = nt.nodes.new("ShaderNodeTexWave")
        n3.wave_type = "BANDS"
        n3.bands_direction = "Y"
        n3.inputs["Scale"].default_value = 0.45
        n3.inputs["Distortion"].default_value = 5.5
        n3.inputs["Detail"].default_value = 4.0
        nt.links.new(geom.outputs["Position"], n3.inputs["Vector"])

        h_swell = pbr._mix_float(nt, 0.35, n1.outputs["Fac"], n3.outputs["Fac"])
        h_all = pbr._mix_float(nt, 0.36, h_swell, n2.outputs["Fac"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.34 if not twilight else 0.28
        bump.inputs["Distance"].default_value = 0.14
        nt.links.new(h_all, bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        # Rich turquoise coastal shallows near the village -> deep sapphire-teal offshore!
        if twilight:
            c_deep = (0.004, 0.028, 0.055)
            c_shal = (0.012, 0.095, 0.125)
            base_r = 0.055
        else:
            c_deep = (0.006, 0.075, 0.125)
            c_shal = (0.025, 0.245, 0.265)
            base_r = 0.065
        water_col = pbr._mix_rgba(nt, "MIX", n1.outputs["Fac"], c_deep, c_shal)
        # Subtle sea-foam specular breakup on highest chop crests
        foam_mask = pbr._map_range(nt, h_all, 0.74, 0.88, 0.0, 0.38 if not twilight else 0.16, interp="SMOOTHSTEP")
        water_col = pbr._mix_rgba(nt, "MIX", foam_mask, water_col, (0.76, 0.88, 0.92))
        nt.links.new(water_col, bsdf.inputs["Base Color"])
        nt.links.new(pbr._mix_float(nt, foam_mask, base_r, 0.42), bsdf.inputs["Roughness"])

    wmesh.materials.append(wmat)
    wobj = bpy.data.objects.new("HS3_PelagosOcean", wmesh)
    col.objects.link(wobj)

    # 2. Underwater Seafloor Bed at Z = -9.5m (for clean deep-water absorption)
    bm_f = bmesh.new()
    bmesh.ops.create_grid(bm_f, x_segments=4, y_segments=4, size=230.0)
    for v in bm_f.verts:
        v.co.z = -9.5
    fmesh = bpy.data.meshes.new("HS3_Seafloor")
    bm_f.to_mesh(fmesh)
    bm_f.free()
    fmat = pbr.get_layered_material("HS3_SeafloorMat", "cliff_rock", tint=(0.08, 0.16, 0.18), climate="none", climate_amount=0.0)
    fmesh.materials.append(fmat)
    fobj = bpy.data.objects.new("HS3_Seafloor", fmesh)
    col.objects.link(fobj)

    # 3. Sculpted Craggy Basalt Coastal Headland Cliffs & Distant Misty Archipelago Islands!
    def coastal_cliff_height(x: float, y: float) -> float:
        r_crag = _ridged_fbm(x * 1.15, y * 1.15)
        n2 = math.sin(x * 0.11 - y * 0.095 + 1.4) * 0.45 + math.cos(x * 0.08 + y * 0.13) * 0.35
        z = -9.5

        # West Craggy Basalt Lighthouse Promontory centered around (-31, 31) rising cleanly to Z = +6.2..+15m!
        d_west = math.hypot((x + 30.0) * 0.92, (y - 31.0) * 0.96)
        if d_west < 26.0:
            tw = 1.0 - _smoothstep(5.0, 25.0, d_west)
            z_w = -9.5 + tw * (15.5 + r_crag * 7.5 + n2 * 1.4)
            # Flat basalt anchor ledge directly under the 26m Lighthouse at (-26.5, 29.0) -> Z = 6.2m!
            d_lh = math.hypot(x + 26.5, y - 29.0)
            if d_lh < 9.5:
                tl = 1.0 - _smoothstep(5.0, 9.5, d_lh)
                z_w = z_w * (1.0 - tl) + 6.2 * tl
            z = max(z, z_w)

        # East Craggy Sea-Rock Promontory under Coastal Solar-Sail at (+38, 30) -> Z = +4.5..+12m!
        d_east = math.hypot((x - 39.0) * 0.90, (y - 30.0) * 0.95)
        if d_east < 24.0:
            te = 1.0 - _smoothstep(5.0, 23.0, d_east)
            z_e = -9.5 + te * (13.8 + r_crag * 6.5 + n2 * 1.3)
            d_sol = math.hypot(x - 36.5, y - 28.0)
            if d_sol < 7.5:
                ts = 1.0 - _smoothstep(3.8, 7.5, d_sol)
                z_e = z_e * (1.0 - ts) + 4.5 * ts
            z = max(z, z_e)

        # Distant Dramatic Craggy Archipelago Sea-Islands framing an OPEN turquoise ocean strait!
        if y > 78.0:
            # Two distinct sculpted basalt island massifs on far-left (X ~ -55) & far-right (X ~ +65),
            # leaving a wide shimmering ocean horizon open right behind the village & lighthouse!
            d_isl_w = math.hypot((x + 62.0) * 0.72, (y - 135.0) * 0.90)
            if d_isl_w < 58.0:
                tiw = 1.0 - _smoothstep(8.0, 56.0, d_isl_w)
                z = max(z, -6.0 + tiw * (36.0 * (0.45 + 0.95 * r_crag) + n2 * 1.8))
            d_isl_e = math.hypot((x - 68.0) * 0.70, (y - 142.0) * 0.88)
            if d_isl_e < 62.0:
                tie = 1.0 - _smoothstep(8.0, 60.0, d_isl_e)
                z = max(z, -6.0 + tie * (38.0 * (0.45 + 0.95 * r_crag) + n2 * 1.8))
            # Low distant misty sea-skerry ridge far on horizon (Y > 158m)
            d_isl_c = math.hypot((x - 2.0) * 0.55, (y - 175.0) * 1.25)
            if d_isl_c < 38.0:
                tic = 1.0 - _smoothstep(6.0, 36.0, d_isl_c)
                z = max(z, -6.0 + tic * (20.0 * (0.40 + 0.95 * r_crag)))

        return float(z)

    cliff_mat = pbr.get_layered_material(
        "HS3_CoastalHeadlandCliff", "cliff_rock",
        tint=(0.24, 0.27, 0.30), climate="temperate", climate_amount=0.22,
        wealth=0.45, wear=0.62, uv_scale=0.18, triplanar=True, bump_strength=1.25,
    )
    build_heightfield_mesh(
        col, "HS3_CoastalHeadlands", coastal_cliff_height, cliff_mat,
        x_range=(-165.0, 165.0), y_range=(-40.0, 195.0), nx=136, ny=120,
    )
    # Sculpted coastal sea-stacks jutting dramatically from the cove
    scatter_highland_boulders(
        col,
        [
            (-36.0, 14.0, 0.5, 4.2), (-33.0, 22.0, 2.2, 3.8), (-22.0, 34.0, 1.5, 4.6),
            (38.0, 14.0, 0.2, 4.0), (44.0, 24.0, 2.0, 4.5), (-48.0, -8.0, 1.0, 5.2),
            (52.0, -14.0, 0.8, 5.6), (-10.0, 46.0, 1.2, 4.8), (24.0, 42.0, 1.4, 5.0),
        ],
        cliff_mat, seed=108,
    )


# ===========================================================================
# 4. Shared Asset Cache Loader (`homestead_v3` + `micro_kit_frontier` + `micro_kit_variants`)
# ===========================================================================
FRONTIER_MKF_PARTS = [
    "mkf_sculpted_planter_tree",
    "mkf_catenary_awning_4m",
    "mkf_strapped_cargo_cluster",
    "mkf_tool_workbench_4m",
    "mkf_atmo_condenser_fin_unit",
    "mkf_aeroponic_foliage_cluster",
    "mkf_water_cistern_pod",
    "mkf_cable_reel_and_hoses",
    "mkf_civic_planter_bench_4m",
    "mkf_glass_balustrade_4m",
    "mkf_cantina_bar_module_4m",
]

VARIANT_PARTS = [
    "mk_floodlight_bank__frontier_salvage",
    "mk_comms_dish_assembly__frontier_salvage",
    "mk_floodlight_bank__core_luxury",
    "mk_comms_dish_assembly__core_luxury",
    "mk_int_tactical_console__core_luxury",
]


def build_all_asset_caches(export_glbs: bool = True) -> dict[str, Any]:
    """Builds and caches all 14 homestead_v3 modules + selected micro_kit_frontier + micro_kit_variants."""
    hs3_cache, _, manifest = hs3.build_hs3_kit_cache(
        export_dir=OUT_DIR if export_glbs else None,
        verbose=True,
    )
    mats_frontier = hs3.build_hs3_materials("frontier", twilight=False)
    mats_coastal_day = hs3.build_hs3_materials("coastal", twilight=False)
    mats_coastal_twi = hs3.build_hs3_materials("coastal", twilight=True)
    mats_interior = hs3.build_hs3_materials("interior", twilight=False)

    # Build needed `micro_kit_frontier` props using unified material bank
    mkf_cache = mkf.build_micro_kit_frontier_cache(
        mats_frontier, part_ids=FRONTIER_MKF_PARTS, export_dir=None, verbose=False,
    )

    # Build needed `micro_kit_variants` (`core_luxury` + `frontier_salvage`)
    mkv_cache: dict[str, bpy.types.Mesh] = {}
    culture_mats = {
        "core_luxury": mkv.build_variant_materials("core_luxury"),
        "frontier_salvage": mkv.build_variant_materials("frontier_salvage"),
    }
    for vid in VARIANT_PARTS:
        spec = mkv.VARIANT_BY_ID[vid]
        vb = mkv.VariantBuilder(vid)
        spec["builder"](vb)
        mkv_cache[vid] = vb.finish(culture_mats[spec["culture"]])

    print(
        f"[preview_homestead_v3] Asset caches ready: {len(hs3_cache)} hs3 modules "
        f"({manifest['total_unique_tris']:,d} unique tris) + {len(mkf_cache)} mkf props + {len(mkv_cache)} mkv variants",
        flush=True,
    )
    return {
        "hs3": hs3_cache,
        "mkf": mkf_cache,
        "mkv": mkv_cache,
        "manifest": manifest,
        "mats": {
            "frontier": mats_frontier,
            "coastal_day": mats_coastal_day,
            "coastal_twi": mats_coastal_twi,
            "interior": mats_interior,
        },
    }


def _place_variant_harmonized(
    col: bpy.types.Collection,
    mesh: bpy.types.Mesh,
    name: str,
    loc: tuple[float, float, float],
    *,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float = 1.0,
    mat_bank: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    """Places a micro_kit_variants mesh and harmonizes its core hull/frame slots with the settlement palette."""
    obj = hs3.stamp_hs3(col, mesh, name, loc, rot_deg=rot_deg, scale=scale, mat_bank=mat_bank)
    return obj


# ===========================================================================
# 5. Scene A — Frontier Planetary Homestead & Agri-Arcology (Shots 1 & 2)
# ===========================================================================
def compose_frontier_homestead(scene: bpy.types.Scene, bank: dict[str, Any]) -> bpy.types.Collection:
    clear_scene_keep_meshes(scene)
    col = bpy.data.collections.new("FrontierHomestead")
    scene.collection.children.link(col)

    H = bank["hs3"]
    F = bank["mkf"]
    V = bank["mkv"]
    mats = bank["mats"]["frontier"]

    # 1. Sculpted rocky highland plateau & distant sunset mountain ridges
    terr_mat = build_highland_terrain_material()
    build_heightfield_mesh(
        col, "HS3_HighlandPlateau", highland_height, terr_mat,
        x_range=(-155.0, 155.0), y_range=(-85.0, 195.0), nx=150, ny=150,
    )
    scatter_highland_boulders(
        col,
        [
            (-36.0, -14.0, -0.3, 2.6), (-32.0, 22.0, -0.2, 3.2), (34.0, 18.0, -0.2, 2.8),
            (37.0, -4.0, -0.3, 2.4), (-26.0, -24.0, -0.4, 2.2), (12.0, -26.0, -0.3, 1.9),
            (-42.0, 6.0, 0.4, 3.8), (42.0, 6.0, 0.3, 3.6), (-6.0, 34.0, 0.2, 3.4),
            (26.0, 30.0, 0.1, 3.2),
        ],
        terr_mat, seed=77,
    )

    # Hand-crafted beveled sandstone courtyard terrace w/ dark composite edge curb at Z = 0.02m!
    bm_p = bmesh.new()
    bmesh.ops.create_cube(bm_p, size=1.0)
    for v in bm_p.verts:
        v.co.x *= 22.0
        v.co.y *= 16.0
        v.co.z = (v.co.z + 0.5) * 0.22 - 0.18
    bmesh.ops.bevel(bm_p, geom=list(bm_p.edges), offset=0.14, segments=2, affect="EDGES")
    pmesh = bpy.data.meshes.new("HS3_CourtyardPlinth")
    bm_p.to_mesh(pmesh)
    bm_p.free()
    pmesh.materials.append(mats["mkf_sandstone"])
    pobj = bpy.data.objects.new("HS3_CourtyardPlinth", pmesh)
    pobj.location = Vector((-1.0, -3.5, 0.0))
    col.objects.link(pobj)

    bm_c = bmesh.new()
    bmesh.ops.create_cube(bm_c, size=1.0)
    for v in bm_c.verts:
        v.co.x *= 22.6
        v.co.y *= 16.6
        v.co.z = (v.co.z + 0.5) * 0.16 - 0.14
    bmesh.ops.bevel(bm_c, geom=list(bm_c.edges), offset=0.06, segments=2, affect="EDGES")
    cmesh = bpy.data.meshes.new("HS3_CourtyardCurb")
    bm_c.to_mesh(cmesh)
    bm_c.free()
    cmesh.materials.append(mats["hs3_shell_slate"])
    cobj = bpy.data.objects.new("HS3_CourtyardCurb", cmesh)
    cobj.location = Vector((-1.0, -3.5, 0.0))
    col.objects.link(cobj)

    # 2. Unified Frontier Compound Architecture (ALL matching warm off-white composite + brushed titanium!)
    # Primary Family Drop-Hab Monolith (West-North of courtyard)
    hs3.stamp_hs3(col, H["hs3_drop_hab_monolith_12m"], "DropHab_Primary", (-14.8, 7.5, 0.0), rot_deg=(0, 0, -10), mat_bank=mats)
    # Secondary Guest / Workshop Drop-Hab Monolith (West flank)
    hs3.stamp_hs3(col, H["hs3_drop_hab_monolith_12m"], "DropHab_West", (-23.8, -5.8, 0.0), rot_deg=(0, 0, 26), mat_bank=mats)
    # Glowing 14m Geodesic Agri-Dome (East-North of courtyard)
    hs3.stamp_hs3(col, H["hs3_geodesic_agri_dome_14m"], "AgriDome_Main", (8.8, 11.2, 0.0), rot_deg=(0, 0, -14), mat_bank=mats)
    # Pressurized Glass & Ribbed Connector Tunnel linking Drop-Hab directly into the Bio-Dome!
    hs3.stamp_hs3(col, H["hs3_pressurized_link_tunnel_8m"], "LinkTunnel_Main", (-2.6, 9.6, 0.0), rot_deg=(0, 0, 12), mat_bank=mats)

    # Wind-Sculpted Composite Granaries (unified frontier silhouette on rear terrace)
    hs3.stamp_hs3(col, H["hs3_wind_sculpted_granary_10m"], "Granary_Main", (-18.5, 20.5, 0.0), rot_deg=(0, 0, -24), mat_bank=mats)
    hs3.stamp_hs3(col, H["hs3_wind_sculpted_granary_10m"], "Granary_Aux", (-26.2, 16.2, 0.0), rot_deg=(0, 0, 18), scale=0.80, mat_bank=mats)

    # Iconic Tall Sci-Fi Frontier Landmarks (Moisture Spires & Solar-Sail Wing Towers)
    hs3.stamp_hs3(col, H["hs3_atmo_moisture_spire_18m"], "MoistureSpire_East", (20.2, 19.2, 0.0), rot_deg=(0, 0, -18), mat_bank=mats)
    hs3.stamp_hs3(col, H["hs3_atmo_moisture_spire_18m"], "MoistureSpire_North", (-7.8, 25.5, 0.0), rot_deg=(0, 0, 15), scale=0.88, mat_bank=mats)
    hs3.stamp_hs3(col, H["hs3_solar_sail_wing_tower_16m"], "SolarSail_East", (24.5, 7.2, 0.0), rot_deg=(0, 0, -34), mat_bank=mats)
    hs3.stamp_hs3(col, H["hs3_solar_sail_wing_tower_16m"], "SolarSail_West", (-30.5, 8.8, 0.0), rot_deg=(0, 0, 26), scale=0.92, mat_bank=mats)

    # Shaded Homestead Courtyard Pergola right in front of the hab & bio-dome!
    hs3.stamp_hs3(col, H["hs3_homestead_courtyard_pergola_10m"], "CourtyardPergola", (-1.5, -4.2, 0.04), rot_deg=(0, 0, -8), mat_bank=mats)

    # Rugged 22m Octagonal Frontier Landing Pad (ZERO 'H'!) + Real Sculpted 171k-Tri Wyvern V4.5!
    pad_pos = (21.8, -10.8, 0.0)
    hs3.stamp_hs3(col, H["hs3_frontier_pad_apron_22m"], "FrontierPad_01", pad_pos, rot_deg=(0, 0, 24), mat_bank=mats)
    place_wyvern_ship(col, (pad_pos[0], pad_pos[1], pad_pos[2] + 0.85), yaw_deg=-142.0, target_length_m=14.6, mats=mats)

    # 3. Lived-In Human Detail from `micro_kit_frontier.py` & `micro_kit_variants.py` (Unified Palette!)
    # Gnarled courtyard bonsai trees flanking the shaded pergola!
    hs3.stamp_hs3(col, F["mkf_sculpted_planter_tree"], "CourtyardBonsai_W", (-6.2, -5.8, 0.04), rot_deg=(0, 0, 25), scale=1.18, mat_bank=mats)
    hs3.stamp_hs3(col, F["mkf_sculpted_planter_tree"], "CourtyardBonsai_E", (5.8, -3.2, 0.04), rot_deg=(0, 0, -40), scale=1.08, mat_bank=mats)
    # Atmospheric moisture vaporators, strapped cargo crates, frontier workbench, cable reel & water cistern!
    hs3.stamp_hs3(col, F["mkf_atmo_condenser_fin_unit"], "Vaporator_Court", (-9.4, -2.6, 0.04), rot_deg=(0, 0, 12), mat_bank=mats)
    hs3.stamp_hs3(col, F["mkf_atmo_condenser_fin_unit"], "Vaporator_Pad", (10.2, -9.8, 0.0), rot_deg=(0, 0, -32), mat_bank=mats)
    hs3.stamp_hs3(col, F["mkf_strapped_cargo_cluster"], "Cargo_CourtW", (-3.2, -8.4, 0.04), rot_deg=(0, 0, 18), mat_bank=mats)
    hs3.stamp_hs3(col, F["mkf_strapped_cargo_cluster"], "Cargo_PadEdge", (9.2, -7.2, 0.04), rot_deg=(0, 0, -22), mat_bank=mats)
    hs3.stamp_hs3(col, F["mkf_tool_workbench_4m"], "Workbench_Court", (-9.8, -7.5, 0.04), rot_deg=(0, 0, 72), mat_bank=mats)
    hs3.stamp_hs3(col, F["mkf_cable_reel_and_hoses"], "CableReel_Pad", (10.6, -12.6, 0.0), rot_deg=(0, 0, 35), mat_bank=mats)
    hs3.stamp_hs3(col, F["mkf_water_cistern_pod"], "Cistern_DomeSide", (17.2, 10.5, 0.0), rot_deg=(0, 0, -15), mat_bank=mats)
    hs3.stamp_hs3(col, F["mkf_catenary_awning_4m"], "WorkAwning_West", (-13.2, -1.8, 0.0), rot_deg=(0, 0, -28), mat_bank=mats)
    hs3.stamp_hs3(col, F["mkf_aeroponic_foliage_cluster"], "CourtHerbPod", (3.6, -1.0, 0.04), rot_deg=(0, 0, 10), mat_bank=mats)
    # Frontier Salvage variant floodlight & comms dish harmonized cleanly into settlement palette!
    _place_variant_harmonized(col, V["mk_floodlight_bank__frontier_salvage"], "PadFlood_Salvage", (11.8, -16.8, 0.0), rot_deg=(0, 0, 42), mat_bank=mats)
    _place_variant_harmonized(col, V["mk_comms_dish_assembly__frontier_salvage"], "CommsDish_Hab", (-18.2, 11.4, 0.0), rot_deg=(0, 0, -25), mat_bank=mats)

    # 4. Golden-Hour Dramatic Frontier Lighting & Atmospheric Sky
    set_sky_world(
        scene,
        horizon_col=(1.00, 0.62, 0.28),
        mid_sky_col=(0.24, 0.42, 0.68),
        zenith_col=(0.045, 0.14, 0.34),
        ground_col=(0.18, 0.13, 0.09),
        strength=0.82,
        sun_dir=(-0.65, 0.72, 0.24),
        sun_glow_col=(1.00, 0.72, 0.36),
        sun_glow_strength=1.45,
        mist_density=0.00085,
        mist_color=(0.98, 0.80, 0.60),
        mist_anisotropy=0.66,
    )
    # Low warm golden-hour key sun raking diagonally across the curved composite carapaces & mountain ridges!
    add_light(col, "FrontierSun", "SUN", (-60, 50, 26), energy=6.4, color=(1.0, 0.82, 0.56),
              target=(0, 0, 0), angle_deg=1.35)
    # Glowing emerald-warm full-spectrum interior illumination inside the Geodesic Agri-Dome!
    add_light(col, "DomeGrowCore", "POINT", (8.8, 11.2, 5.2), energy=2600.0, color=(0.76, 1.00, 0.78), size=1.4, visible_glossy=False)
    add_light(col, "DomeWarmFloor", "POINT", (8.8, 11.2, 2.4), energy=1400.0, color=(1.00, 0.86, 0.54), size=1.1, visible_glossy=False)
    # Warm shaded courtyard lantern glow under the pergola
    add_light(col, "PergolaWarm1", "POINT", (-1.5, -4.2, 2.55), energy=950.0, color=(1.00, 0.74, 0.38), size=0.65, visible_glossy=False)
    add_light(col, "PergolaWarm2", "POINT", (-5.5, -4.8, 2.15), energy=520.0, color=(1.00, 0.72, 0.36), size=0.50, visible_glossy=False)
    # Subtle crisp rim highlight on the docked Wyvern V4.5 pad
    add_light(col, "PadKeySpot", "SPOT", (10.0, -24.0, 14.0), energy=22000.0, color=(0.86, 0.94, 1.0),
              target=(21.8, -10.8, 1.5), size=1.2, spot_deg=76.0)
    return col


# ===========================================================================
# 6. Scene B — Pelagos Coastal Hydro-Village (Shots 3 & 4: Daylight + Twilight)
# ===========================================================================
def compose_coastal_hydro_village(
    scene: bpy.types.Scene,
    bank: dict[str, Any],
    *,
    twilight: bool = False,
) -> bpy.types.Collection:
    clear_scene_keep_meshes(scene)
    col = bpy.data.collections.new(f"PelagosHydroVillage_{'Twi' if twilight else 'Day'}")
    scene.collection.children.link(col)

    H = bank["hs3"]
    F = bank["mkf"]
    V = bank["mkv"]
    mats = bank["mats"]["coastal_twi" if twilight else "coastal_day"]

    # 1. Sculpted turquoise ocean surface + dramatic coastal headlands & sea stacks
    build_pelagos_ocean_and_headlands(col, twilight=twilight)

    # 2. Unified Pelagos Marine-Aerospace Hydro-Village (ZERO modern cottages!)
    # Sweeping crescent of 5 Pearlescent Cantilevered Hydro-Pier Wave-Pods above the waves (Z = +3.6m)
    hs3.stamp_hs3(col, H["hs3_hydro_pier_pod_14m"], "HydroPod_Center", (0.0, 5.5, 3.6), rot_deg=(0, 0, 0), mat_bank=mats)
    hs3.stamp_hs3(col, H["hs3_hydro_pier_pod_14m"], "HydroPod_West", (-16.8, 11.2, 3.6), rot_deg=(0, 0, -24), mat_bank=mats)
    hs3.stamp_hs3(col, H["hs3_hydro_pier_pod_14m"], "HydroPod_East", (16.8, 10.6, 3.6), rot_deg=(0, 0, 22), mat_bank=mats)
    hs3.stamp_hs3(col, H["hs3_hydro_pier_pod_14m"], "HydroPod_FarWest", (-30.5, 21.5, 4.8), rot_deg=(0, 0, -38), scale=0.92, mat_bank=mats)
    hs3.stamp_hs3(col, H["hs3_hydro_pier_pod_14m"], "HydroPod_FarEast", (30.5, 20.5, 3.8), rot_deg=(0, 0, 32), scale=0.94, mat_bank=mats)

    # Sweeping Covered Curved Wave-Break Walkways connecting the hydro-pods over the ocean swells!
    hs3.stamp_hs3(col, H["hs3_coastal_wavebreak_walkway_12m"], "WaveWalk_W", (-8.5, 11.4, 3.6), rot_deg=(0, 0, -18), mat_bank=mats)
    hs3.stamp_hs3(col, H["hs3_coastal_wavebreak_walkway_12m"], "WaveWalk_E", (8.5, 11.0, 3.6), rot_deg=(0, 0, 16), mat_bank=mats)
    hs3.stamp_hs3(col, H["hs3_coastal_wavebreak_walkway_12m"], "WaveWalk_Pier", (22.0, 4.2, 3.4), rot_deg=(0, 0, -52), mat_bank=mats)

    # Two Half-Submerged 12m Sculptural Titanium Tidal-Turbine Rings (Z = 0.0 = exact waterline, clear open water!)
    hs3.stamp_hs3(col, H["hs3_tidal_turbine_ring_12m"], "TidalRing_East", (17.2, -19.5, 0.0), rot_deg=(0, 0, -18), mat_bank=mats)
    hs3.stamp_hs3(col, H["hs3_tidal_turbine_ring_12m"], "TidalRing_West", (-21.0, -9.2, 0.0), rot_deg=(0, 0, 26), mat_bank=mats)

    # Floating Hexagonal Aquaculture Kelp/Fish-Farm Research Quay w/ Illuminated Underwater Pens!
    hs3.stamp_hs3(col, H["hs3_aquaculture_dock_16m"], "AquacultureDock", (-2.8, -12.8, 0.55), rot_deg=(0, 0, 14), mat_bank=mats)

    # Monumental 26m Sweeping Coastal Lighthouse Beacon Spire anchored on the West Headland!
    hs3.stamp_hs3(col, H["hs3_coastal_lighthouse_beacon_26m"], "CoastalLighthouse_26m", (-26.5, 29.0, 6.2), rot_deg=(0, 0, -18), mat_bank=mats)

    # Coastal Geodesic Hydro-Dome on Rear Cove Sea-Terrace + Coastal Solar-Sail Wing Tower on East Headland!
    hs3.stamp_hs3(col, H["hs3_geodesic_agri_dome_14m"], "CoastalBioDome", (11.5, 25.5, 3.6), rot_deg=(0, 0, 8), mat_bank=mats)
    # Add deep foundation skirt under coastal biodome so it rests solidly in the cove
    bm_sk = bmesh.new()
    bmesh.ops.create_cone(bm_sk, cap_ends=True, cap_tris=False, segments=24, radius1=9.2, radius2=8.1, depth=10.0)
    sk_m = bpy.data.meshes.new("CoastalBioDomeSkirt")
    bm_sk.to_mesh(sk_m)
    bm_sk.free()
    sk_m.materials.append(mats["hs3_shell_slate"])
    sk_o = bpy.data.objects.new("CoastalBioDomeSkirt", sk_m)
    sk_o.location = Vector((11.5, 25.5, -1.4))
    col.objects.link(sk_o)

    hs3.stamp_hs3(col, H["hs3_solar_sail_wing_tower_16m"], "CoastalSolarSail", (36.5, 28.0, 4.5), rot_deg=(0, 0, -40), mat_bank=mats)

    # Offshore Cantilevered Sea-Pad + 4 Deep Marine Tide-Pylons + Real 171k-Tri Wyvern V4.5!
    sea_pad_pos = (30.5, -3.5, 2.8)
    hs3.stamp_hs3(col, H["hs3_frontier_pad_apron_22m"], "CoastalSeaPad", sea_pad_pos, rot_deg=(0, 0, -24), mat_bank=mats)
    # Deep sea-pad marine support caissons plunging down to Z = -10.5m underwater!
    bm_cp = bmesh.new()
    for sx in (-7.2, 7.2):
        for sy in (-7.2, 7.2):
            m = Matrix.Translation(Vector((sea_pad_pos[0] + sx, sea_pad_pos[1] + sy, -4.5)))
            bmesh.ops.create_cone(bm_cp, cap_ends=True, cap_tris=False, segments=16, radius1=1.45, radius2=1.05, depth=12.0, matrix=m)
    cp_m = bpy.data.meshes.new("SeaPadPylons")
    bm_cp.to_mesh(cp_m)
    bm_cp.free()
    cp_m.shade_smooth()
    cp_m.materials.append(mats["hs3_titanium_satin"])
    col.objects.link(bpy.data.objects.new("SeaPadPylons", cp_m))

    place_wyvern_ship(col, (sea_pad_pos[0], sea_pad_pos[1], sea_pad_pos[2] + 0.85), yaw_deg=-138.0, target_length_m=14.6, mats=mats)

    # 3. Unified Coastal Lived-In Props (`micro_kit_frontier` + `core_luxury` variants!)
    hs3.stamp_hs3(col, F["mkf_civic_planter_bench_4m"], "CoastalBench_Center", (0.0, 1.4, 4.10), rot_deg=(0, 0, 0), mat_bank=mats)
    hs3.stamp_hs3(col, F["mkf_strapped_cargo_cluster"], "AquacultureCrates", (2.6, -15.4, 1.03), rot_deg=(0, 0, -25), mat_bank=mats)
    hs3.stamp_hs3(col, F["mkf_cable_reel_and_hoses"], "DockHoseReel", (-7.4, -14.8, 1.03), rot_deg=(0, 0, 40), mat_bank=mats)
    hs3.stamp_hs3(col, F["mkf_sculpted_planter_tree"], "PromenadeTree_W", (-13.5, 9.2, 4.08), rot_deg=(0, 0, 15), scale=0.88, mat_bank=mats)
    _place_variant_harmonized(col, V["mk_comms_dish_assembly__core_luxury"], "LuxuryRadome_Pod", (16.8, 13.8, 9.2), rot_deg=(0, 0, -35), scale=0.85, mat_bank=mats)
    _place_variant_harmonized(col, V["mk_floodlight_bank__core_luxury"], "LuxuryUplight_Pad", (22.5, -10.5, 3.65), rot_deg=(0, 0, 35), mat_bank=mats)

    # 4. Lighting: Bright Late-Afternoon Coastal Daylight (Shot 3) OR Magical Blue-Hour Twilight Cove (Shot 4)
    if not twilight:
        # Shot 3: Crisp luminous sunlit turquoise coastal afternoon!
        set_sky_world(
            scene,
            horizon_col=(0.86, 0.93, 0.99),
            mid_sky_col=(0.24, 0.56, 0.88),
            zenith_col=(0.055, 0.24, 0.58),
            ground_col=(0.03, 0.14, 0.20),
            strength=1.08,
            sun_dir=(-0.55, 0.62, 0.56),
            sun_glow_col=(1.00, 0.92, 0.78),
            sun_glow_strength=0.85,
            mist_density=0.00055,
            mist_color=(0.76, 0.89, 0.96),
            mist_anisotropy=0.62,
        )
        add_light(col, "PelagosDaySun", "SUN", (-50, 42, 58), energy=6.8, color=(1.00, 0.94, 0.84),
                  target=(0, 0, 0), angle_deg=1.15)
        # Subtle turquoise underwater luminescence under aquaculture pens & tidal rings
        add_light(col, "AquaGlowW", "POINT", (-6.2, -12.8, -0.45), energy=2800.0, color=(0.06, 0.94, 1.0), size=1.4)
        add_light(col, "AquaGlowE", "POINT", (0.6, -12.8, -0.45), energy=2800.0, color=(0.06, 0.94, 1.0), size=1.4)
        add_light(col, "TidalGlowE", "POINT", (19.5, -12.0, 0.8), energy=3200.0, color=(0.08, 0.94, 1.0), size=1.6)
        add_light(col, "TidalGlowW", "POINT", (-20.5, -8.5, 0.8), energy=3200.0, color=(0.08, 0.94, 1.0), size=1.6)
        add_light(col, "BioDomeDay", "POINT", (11.5, 25.5, 7.6), energy=2400.0, color=(0.78, 1.0, 0.84), size=1.4, visible_glossy=False)
    else:
        # Shot 4: Magical Blue-Hour Coastal Twilight Cove!
        set_sky_world(
            scene,
            horizon_col=(0.88, 0.42, 0.24),
            mid_sky_col=(0.08, 0.16, 0.36),
            zenith_col=(0.012, 0.032, 0.11),
            ground_col=(0.008, 0.025, 0.05),
            strength=0.42,
            sun_dir=(-0.72, 0.66, 0.12),
            sun_glow_col=(1.00, 0.52, 0.22),
            sun_glow_strength=1.35,
            mist_density=0.00125,
            mist_color=(0.38, 0.58, 0.78),
            mist_anisotropy=0.68,
        )
        # Low twilight rim sun skimming horizon clouds & pearlescent pod silhouettes
        add_light(col, "PelagosTwiSun", "SUN", (-75, 55, 11), energy=1.65, color=(1.00, 0.58, 0.30),
                  target=(0, 0, 0), angle_deg=2.2)

        # Warm golden hearth glow pouring out of every hydro-pod panoramic window & veranda!
        # (visible_glossy=False prevents fake white orb reflections on the ocean, letting real windows reflect!)
        for idx, (px, py, pz) in enumerate((
            (0.0, 2.2, 6.2), (-15.5, 8.2, 6.2), (15.5, 7.6, 6.2),
            (-28.5, 18.2, 7.4), (28.5, 17.5, 6.4),
        )):
            add_light(col, f"PodHearth_{idx}", "POINT", (px, py, pz), energy=4400.0,
                      color=(1.00, 0.68, 0.28), size=1.4, visible_glossy=False)
        # Warm walkway deck lantern pools
        add_light(col, "WalkWarmW", "POINT", (-8.5, 10.6, 5.8), energy=2200.0, color=(1.00, 0.70, 0.32), size=0.9, visible_glossy=False)
        add_light(col, "WalkWarmE", "POINT", (8.5, 10.2, 5.8), energy=2200.0, color=(1.00, 0.70, 0.32), size=0.9, visible_glossy=False)
        add_light(col, "BioDomeTwi", "POINT", (11.5, 25.5, 7.4), energy=3600.0, color=(0.56, 1.00, 0.68), size=1.5, visible_glossy=False)

        # Vivid cyan underwater aquaculture light-wells & tidal turbine glows reflecting on dark ocean swells!
        add_light(col, "TwiAquaW", "POINT", (-6.2, -12.8, 0.15), energy=8500.0, color=(0.06, 0.94, 1.00), size=1.8, visible_glossy=False)
        add_light(col, "TwiAquaE", "POINT", (0.6, -12.8, 0.15), energy=8500.0, color=(0.06, 0.94, 1.00), size=1.8, visible_glossy=False)
        add_light(col, "TwiTidalE", "POINT", (17.2, -19.5, 1.2), energy=9500.0, color=(0.08, 0.94, 1.00), size=1.8, visible_glossy=False)
        add_light(col, "TwiTidalW", "POINT", (-21.0, -9.2, 1.2), energy=9500.0, color=(0.08, 0.94, 1.00), size=1.8, visible_glossy=False)

        # Blazing 26m Coastal Lighthouse Beacon Crown + sweeping volumetric searchlight beam across cove!
        lh_crown = (-26.0, 29.0, 29.8)
        add_light(col, "LighthouseCrownCyan", "POINT", lh_crown, energy=42000.0, color=(0.14, 0.94, 1.00), size=1.6, visible_glossy=False)
        add_light(col, "LighthouseBeam1", "SPOT", lh_crown, energy=180000.0, color=(0.24, 0.94, 1.00),
                  target=(18.0, -8.0, 4.0), size=0.9, spot_deg=26.0, spot_blend=0.55)
        add_light(col, "LighthouseBeam2", "SPOT", lh_crown, energy=140000.0, color=(1.00, 0.76, 0.36),
                  target=(-10.0, -18.0, 1.0), size=0.9, spot_deg=28.0, spot_blend=0.55)
        # Subtle pad deck lights framing the Wyvern V4.5 at twilight
        add_light(col, "SeaPadTwiSpot", "SPOT", (19.0, -16.0, 14.0), energy=22000.0, color=(0.64, 0.88, 1.0),
                  target=(30.5, -3.5, 4.2), size=1.2, spot_deg=72.0)
    return col


# ===========================================================================
# 7. Scene C — Navigable Sci-Fi Homestead Living & Agri-Lab Interior (Shot 5)
# ===========================================================================
def compose_homestead_interior(scene: bpy.types.Scene, bank: dict[str, Any]) -> bpy.types.Collection:
    clear_scene_keep_meshes(scene)
    col = bpy.data.collections.new("HomesteadInterior")
    scene.collection.children.link(col)

    H = bank["hs3"]
    F = bank["mkf"]
    mats_int = bank["mats"]["interior"]
    mats_ext = bank["mats"]["frontier"]

    # 1. Navigable Curved-Ribbed Sci-Fi Homestead Interior Shell at origin (panoramic viewport faces +Y!)
    hs3.stamp_hs3(col, H["hs3_homestead_interior_shell_12m"], "HomesteadInteriorShell", (0.0, 0.0, 0.0), mat_bank=mats_int)

    # Extra lived-in interior botanical cluster in the sunlit front-left corner beside the panoramic viewport
    hs3.stamp_hs3(col, F["mkf_aeroponic_foliage_cluster"], "IntCornerHydroPod", (-4.35, 2.75, 0.02), rot_deg=(0, 0, 28), scale=0.82, mat_bank=mats_int)

    # 2. Full Real Exterior Frontier Vista Framed Directly Through the Sweeping Panoramic Curved Window (+Y)!
    # Terrain lowered slightly at Z = -1.35m (as if this interior is the elevated drop-hab at Z = +1.35m!)
    terr_mat = build_highland_terrain_material()
    build_heightfield_mesh(
        col, "HS3_IntVistaTerrain", lambda x, y: highland_height(x, y - 16.0) - 1.35, terr_mat,
        x_range=(-140.0, 140.0), y_range=(6.0, 195.0), nx=120, ny=120,
    )
    # Rugged Frontier Landing Pad + Real Sculpted 171k-Tri Wyvern V4.5 parked squarely in the window view!
    ext_pad = (5.2, 23.5, -1.35)
    hs3.stamp_hs3(col, H["hs3_frontier_pad_apron_22m"], "ExtPad", ext_pad, rot_deg=(0, 0, 18), mat_bank=mats_ext)
    place_wyvern_ship(col, (ext_pad[0], ext_pad[1], ext_pad[2] + 0.85), yaw_deg=-128.0, target_length_m=14.8, mats=mats_ext)

    # Exterior Bio-Dome, Atmospheric Moisture Spire, Solar-Sail Wing Tower & Courtyard Bonsai visible outside!
    hs3.stamp_hs3(col, H["hs3_geodesic_agri_dome_14m"], "ExtBioDome", (-13.5, 27.5, -1.35), rot_deg=(0, 0, -20), mat_bank=mats_ext)
    hs3.stamp_hs3(col, H["hs3_atmo_moisture_spire_18m"], "ExtMoistureSpire", (-2.8, 38.5, -1.35), rot_deg=(0, 0, 12), mat_bank=mats_ext)
    hs3.stamp_hs3(col, H["hs3_solar_sail_wing_tower_16m"], "ExtSolarSail", (18.5, 36.0, -1.35), rot_deg=(0, 0, -28), mat_bank=mats_ext)
    hs3.stamp_hs3(col, F["mkf_sculpted_planter_tree"], "ExtWindowBonsai", (-4.6, 12.2, -1.35), rot_deg=(0, 0, 22), scale=1.25, mat_bank=mats_ext)

    # 3. Warm Cozy Interior Practical Lighting + Golden Sunset Sunlight Streaming Through Panoramic Window!
    set_sky_world(
        scene,
        horizon_col=(1.00, 0.60, 0.26),
        mid_sky_col=(0.24, 0.42, 0.68),
        zenith_col=(0.045, 0.14, 0.34),
        ground_col=(0.18, 0.13, 0.09),
        strength=0.90,
        sun_dir=(-0.38, 0.88, 0.26),
        sun_glow_col=(1.00, 0.70, 0.34),
        sun_glow_strength=1.55,
        mist_density=0.0,  # Keep interior crystal sharp!
    )
    # Golden sunset sun raking diagonally through the ultra-clear panoramic window across the warm cedar floor!
    add_light(col, "IntSunsetSun", "SUN", (-22, 48, 16), energy=6.2, color=(1.00, 0.80, 0.50),
              target=(0, 0, 0.6), angle_deg=1.4)

    # Practical warm pendant lights over center table (visible_glossy=False eliminates white orbs in glass!)
    for px in (-1.05, 0.0, 1.05):
        add_light(col, f"PendantWarm_{px:.1f}", "POINT", (px, 0.65, 2.52), energy=85.0,
                  color=(1.00, 0.78, 0.44), size=0.28, visible_glossy=False)
    # Soft warm architectural ceiling fill balancing natural daylight
    add_light(col, "IntCeilingBounce", "AREA", (0.0, 0.2, 4.08), energy=220.0,
              color=(1.00, 0.88, 0.70), size=6.0, size_y=3.6, visible_glossy=False)
    # Dedicated full-spectrum grow-light wash illuminating the 3-bay vertical hydroponic herb wall (-X)!
    add_light(col, "HydroWallGrow", "AREA", (-4.85, 0.40, 2.15), energy=190.0,
              color=(0.76, 1.00, 0.78), target=(-5.65, 0.40, 1.85), size=4.6, size_y=2.2, visible_glossy=False)
    # Subtle cool-cyan console bounce on the right telemetry desk (+X)
    add_light(col, "ConsoleCyanFill", "POINT", (4.75, 0.65, 1.72), energy=65.0,
              color=(0.24, 0.90, 1.00), size=0.45, visible_glossy=False)
    # Cozy warm ambient fill from rear bunk/galley alcove
    add_light(col, "GalleyWarmFill", "POINT", (1.8, -2.55, 2.25), energy=110.0,
              color=(1.00, 0.76, 0.42), size=0.55, visible_glossy=False)
    # Exterior bio-dome glow visible out the window
    add_light(col, "ExtDomeGlow", "POINT", (-13.5, 27.5, 3.8), energy=2200.0,
              color=(0.76, 1.00, 0.78), size=1.4, visible_glossy=False)
    return col


# ===========================================================================
# 8. Render Driver — All 5 1600x900 96-Sample Cycles OptiX GPU Showcase Shots
# ===========================================================================
def render_shot(
    scene: bpy.types.Scene,
    filepath: str,
    *,
    samples: int,
    width: int,
    height: int,
    exposure: float,
) -> float:
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    configure_optix_render(scene, samples=samples, width=width, height=height, exposure=exposure)
    scene.render.filepath = filepath
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    print(f"[preview_homestead_v3] Rendered {os.path.basename(filepath)} ({width}x{height} @ {samples} spp) in {dt:.1f}s", flush=True)
    return dt


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Homestead & Coastal Hydro-Village v3 5-Shot OptiX Showcase")
    ap.add_argument("--samples", type=int, default=96)
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--height", type=int, default=900)
    ap.add_argument("--shots", type=str, default="1,2,3,4,5", help="Comma-separated shot numbers 1..5")
    ap.add_argument("--no-export", action="store_true", help="Skip re-exporting 14 GLBs")
    args = ap.parse_args(argv)

    want = {int(s.strip()) for s in args.shots.split(",") if s.strip()}
    t_all = time.time()

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bank = build_all_asset_caches(export_glbs=not args.no_export)

    timings: dict[str, float] = {}

    # --- Shots 1 & 2: Frontier Planetary Homestead & Agri-Arcology ---
    if 1 in want or 2 in want:
        compose_frontier_homestead(scene, bank)
        if 1 in want:
            set_camera(scene, (-13.5, -44.0, 14.2), (3.5, 5.5, 5.2), lens=25.0)
            timings["hs3_1_frontier_homestead_golden_vista.jpg"] = render_shot(
                scene, os.path.join(OUT_DIR, "hs3_1_frontier_homestead_golden_vista.jpg"),
                samples=args.samples, width=args.width, height=args.height, exposure=-0.06,
            )
        if 2 in want:
            set_camera(scene, (-10.0, -13.2, 1.82), (7.8, 1.8, 2.55), lens=21.0)
            timings["hs3_2_homestead_eyelevel_courtyard.jpg"] = render_shot(
                scene, os.path.join(OUT_DIR, "hs3_2_homestead_eyelevel_courtyard.jpg"),
                samples=args.samples, width=args.width, height=args.height, exposure=0.05,
            )

    # --- Shot 3: Pelagos Coastal Hydro-Village Hero Daylight Vista ---
    if 3 in want:
        compose_coastal_hydro_village(scene, bank, twilight=False)
        set_camera(scene, (-14.0, -51.5, 15.8), (1.8, 7.5, 7.0), lens=24.0)
        timings["hs3_3_coastal_hydro_village_hero.jpg"] = render_shot(
            scene, os.path.join(OUT_DIR, "hs3_3_coastal_hydro_village_hero.jpg"),
            samples=args.samples, width=args.width, height=args.height, exposure=-0.10,
        )

    # --- Shot 4: Pelagos Coastal Hydro-Village Twilight Cove ---
    if 4 in want:
        compose_coastal_hydro_village(scene, bank, twilight=True)
        set_camera(scene, (31.5, -48.0, 14.5), (-2.5, 7.5, 6.8), lens=24.0)
        timings["hs3_4_coastal_village_twilight_cove.jpg"] = render_shot(
            scene, os.path.join(OUT_DIR, "hs3_4_coastal_village_twilight_cove.jpg"),
            samples=args.samples, width=args.width, height=args.height, exposure=0.14,
        )

    # --- Shot 5: Navigable Sci-Fi Homestead Living & Agri-Lab Interior ---
    if 5 in want:
        compose_homestead_interior(scene, bank)
        # Wide architectural interior framing capturing BOTH the glowing 3-bay vertical hydroponic green wall
        # on the left (-X) AND the crisp 3-screen telemetry console on the right (+X), plus the sculpted table,
        # plush matte canvas banquette, curved white ribs, warm pendants & panoramic window framing the Wyvern!
        set_camera(scene, (0.0, -2.75, 1.68), (-0.05, 3.85, 1.66), lens=15.5)
        timings["hs3_5_homestead_living_interior.jpg"] = render_shot(
            scene, os.path.join(OUT_DIR, "hs3_5_homestead_living_interior.jpg"),
            samples=args.samples, width=args.width, height=args.height, exposure=0.10,
        )

    total_dt = time.time() - t_all
    report = {
        "kit_total_unique_tris": bank["manifest"]["total_unique_tris"],
        "module_count": bank["manifest"]["module_count"],
        "samples": args.samples,
        "resolution": [args.width, args.height],
        "render_timings_sec": {k: round(v, 2) for k, v in timings.items()},
        "total_wall_sec": round(total_dt, 2),
    }
    rpath = os.path.join(OUT_DIR, "homestead_v3_render_report.json")
    with open(rpath, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    print(f"[preview_homestead_v3] ALL DONE in {total_dt:.1f}s -> {OUT_DIR}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

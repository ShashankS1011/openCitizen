"""Arden Temperate Forest Research Outpost & River-Cliff Landing Complex 4-Shot OptiX Showcase.

Composes the misty forested mountain-river gorge outpost + eye-level mossy suspension bridge
terrace + soaring navigable Cantilevered Bio-Lab Observatory Interior, exporting all 10 GLBs
+ `arden_outpost_v1_manifest.json` and rendering 4 dramatic 1600x900 96-sample Cycles OptiX
GPU + OpenImageDenoise shots into `SourceAssets/generated/loc_kit/arden_outpost_v1/`:

  1. ard_1_forest_gorge_outpost_hero.jpg     — Golden-morning wide vista of the Arden Forest Research Outpost
  2. ard_2_eyelevel_river_bridge_terrace.jpg — Human eye-level (z=1.75m) crossing curved titanium & cedar bridge
  3. ard_3_biolab_observatory_interior.jpg   — Navigable Cantilevered Bio-Lab & Observatory Interior (clear glass!)
  4. ard_4_twilight_mist_outpost.jpg         — Magical blue-hour twilight wide vista w/ amber/teal/cyan reflections

Integrates:
  - ALL 10 purpose-sculpted modules from `arden_outpost_v1_kit.py`
  - Lived-in props & civic hardware from `micro_kit.py`, `micro_kit_frontier.py`, and
    `micro_kit_variants.py` (`core_luxury` + `frontier_salvage`) harmonized to Arden's palette
  - Real sculpted 171k-tri Wyvern V4.5 (`SourceAssets/generated/ship_v4/ship.glb`) + ALL 5 deployed
    landing gear GLBs (`part_gear_main_l/r`, `part_gear_nose`, `part_gear_nose_foot`, `part_gear_nose_brace`)

ALWAYS run on live NVIDIA L4 GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_arden_outpost_v1.py \\
      --sync-out SourceAssets/generated/loc_kit/arden_outpost_v1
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

from loc_kit import arden_outpost_v1_kit as ard  # noqa: E402
from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import micro_kit_variants as mkv  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402

OUT_DIR = ard.ARD_OUT_DIR


# ===========================================================================
# 1. Scene Lifecycle, Cycles OptiX GPU Config, Camera & Atmospheric Lighting
# ===========================================================================
def clear_scene_keep_caches(scene: bpy.types.Scene) -> None:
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
    lens: float = 25.0,
    dof_fstop: float | None = None,
) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("ARD_Cam")
    cam_data.lens = float(lens)
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.08
    cam_data.clip_end = 2500.0
    if dof_fstop is not None:
        cam_data.dof.use_dof = True
        cam_data.dof.focus_distance = (Vector(target) - Vector(eye)).length
        cam_data.dof.aperture_fstop = float(dof_fstop)
    cam_obj = bpy.data.objects.new("ARD_Cam", cam_data)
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
    sun_glow_col: tuple[float, float, float] = (1.0, 0.78, 0.46),
    sun_glow_strength: float = 0.0,
    mist_density: float = 0.0,
    mist_color: tuple[float, float, float] = (0.78, 0.86, 0.88),
    mist_anisotropy: float = 0.62,
    mist_center: tuple[float, float, float] = (0.0, 40.0, 42.0),
    mist_size: tuple[float, float, float] = (720.0, 720.0, 180.0),
) -> None:
    """Multi-stop atmospheric temperate mountain sky + soft horizon sun bloom + optional valley mist box."""
    world = bpy.data.worlds.new("ARD_World")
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
    mr.inputs["From Max"].default_value = 0.55
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "B_SPLINE"
    ramp.color_ramp.elements[0].position = 0.00
    ramp.color_ramp.elements[0].color = (*ground_col, 1.0)
    e_hor = ramp.color_ramp.elements.new(0.10)
    e_hor.color = (*horizon_col, 1.0)
    e_mid = ramp.color_ramp.elements.new(0.36)
    e_mid.color = (*mid_sky_col, 1.0)
    ramp.color_ramp.elements[1].position = 0.96
    ramp.color_ramp.elements[1].color = (*zenith_col, 1.0)
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])

    sky_col = ramp.outputs["Color"]

    if sun_dir is not None and sun_glow_strength > 1e-4:
        sd = Vector(sun_dir).normalized()
        vdot = nt.nodes.new("ShaderNodeVectorMath")
        vdot.operation = "DOT_PRODUCT"
        vdot.inputs[1].default_value = (sd.x, sd.y, sd.z)
        nt.links.new(tc.outputs["Generated"], vdot.inputs[0])
        g_map = nt.nodes.new("ShaderNodeMapRange")
        g_map.clamp = True
        g_map.inputs["From Min"].default_value = 0.60
        g_map.inputs["From Max"].default_value = 1.00
        g_map.inputs["To Min"].default_value = 0.0
        g_map.inputs["To Max"].default_value = 1.0
        nt.links.new(vdot.outputs["Value"], g_map.inputs["Value"])
        g_pow = nt.nodes.new("ShaderNodeMath")
        g_pow.operation = "POWER"
        g_pow.inputs[1].default_value = 3.0
        nt.links.new(g_map.outputs["Result"], g_pow.inputs[0])
        g_mul = nt.nodes.new("ShaderNodeMath")
        g_mul.operation = "MULTIPLY"
        g_mul.inputs[1].default_value = float(sun_glow_strength)
        nt.links.new(g_pow.outputs["Value"], g_mul.inputs[0])
        sky_col = pbr._mix_rgba(nt, "ADD", g_mul.outputs["Value"], sky_col, sun_glow_col, clamp_result=False)

    nt.links.new(sky_col, bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    if mist_density > 1e-6:
        scene.cycles.volume_bounces = 0
        scene.cycles.volume_step_rate = 5.0
        scene.cycles.volume_max_steps = 16
        vmat = bpy.data.materials.new("ARD_ValleyMist")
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
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co.x *= mist_size[0]
            v.co.y *= mist_size[1]
            v.co.z *= mist_size[2]
        vmesh = bpy.data.meshes.new("ARD_MistBox")
        bm.to_mesh(vmesh)
        bm.free()
        vmesh.materials.append(vmat)
        vobj = bpy.data.objects.new("ARD_MistBox", vmesh)
        vobj.location = Vector(mist_center)
        scene.collection.objects.link(vobj)


# ===========================================================================
# 2. Real Sculpted Wyvern V4.5 Importer (Main Hull + ALL 5 Deployed Gear GLBs!)
# ===========================================================================
class WyvernArdenLoader:
    """Loads `SourceAssets/generated/ship_v4/ship.glb` + all 5 deployed landing gear GLBs
    once into cached Mesh datablocks with smooth brushed-titanium PBR (ZERO `dark_metal`!).
    """
    GEAR_FILES = (
        "part_gear_main_l.glb",
        "part_gear_main_r.glb",
        "part_gear_nose.glb",
        "part_gear_nose_foot.glb",
        "part_gear_nose_brace.glb",
    )

    def __init__(self) -> None:
        self.hull_parts: list[tuple[bpy.types.Mesh, Matrix]] = []
        self.gear_parts: list[tuple[bpy.types.Mesh, Matrix]] = []
        self.shift_grounded: Matrix = Matrix.Identity(4)
        self.total_tris: int = 0
        self.gear_tris: int = 0
        self.extents: tuple[float, float, float] = (1.0, 1.0, 1.0)
        self._loaded = False

    def _remap_mat(self, mname: str) -> bpy.types.Material:
        ml = mname.lower()
        if "glass" in ml or "canopy" in ml or "visor" in ml:
            nm = pbr.get_glass_material("ARD_WyvGlass", tint=(0.14, 0.24, 0.28), roughness=0.05, ior=1.52)
        elif "engine" in ml or "glow" in ml or "thrust" in ml:
            nm = pbr.get_emissive_material("ARD_WyvEngine", (0.12, 0.90, 1.00), strength=12.0)
        elif "light_red" in ml:
            nm = pbr.get_emissive_material("ARD_WyvRed", (1.00, 0.14, 0.08), strength=10.0)
        elif "light_green" in ml:
            nm = pbr.get_emissive_material("ARD_WyvGreen", (0.16, 0.96, 0.48), strength=9.0)
        elif "light" in ml or "screen" in ml or "display" in ml:
            nm = pbr.get_emissive_material("ARD_WyvLight", (1.00, 0.86, 0.62), strength=6.5)
        elif "hazard" in ml:
            nm = pbr.get_layered_material("ARD_WyvHazard", "painted_steel", tint=(0.94, 0.60, 0.12), climate="none", wealth=0.86, wear=0.20, metallic_override=0.18)
        elif "accent" in ml or "stripe" in ml:
            nm = pbr.get_layered_material("ARD_WyvAccent", "painted_steel", tint=(0.78, 0.40, 0.14), climate="none", wealth=0.88, wear=0.18, metallic_override=0.38)
        elif "chrome" in ml or "piston" in ml:
            nm = pbr.get_layered_material("ARD_WyvChrome", "brushed_titanium", tint=(0.88, 0.90, 0.92), climate="none", wealth=0.95, wear=0.08, rough_bias=-0.24, metallic_override=0.95)
        elif "hull_primary" in ml or "hull_trim" in ml:
            nm = pbr.get_layered_material("ARD_WyvHullPri", "brushed_titanium", tint=(0.82, 0.84, 0.82), climate="none", wealth=0.90, wear=0.16, rough_bias=-0.06, metallic_override=0.56)
        elif "hull_secondary" in ml or "metal_bare" in ml or "strut" in ml or "gear" in ml:
            nm = pbr.get_layered_material("ARD_WyvHullSec", "brushed_titanium", tint=(0.36, 0.40, 0.42), climate="none", wealth=0.86, wear=0.22, metallic_override=0.84)
        else:
            # Smooth brushed titanium dark armor (NEVER diamond-plate `dark_metal`!)
            nm = pbr.get_layered_material("ARD_WyvDark", "brushed_titanium", tint=(0.15, 0.18, 0.20), climate="none", wealth=0.84, wear=0.24, metallic_override=0.84)
        nm.use_fake_user = True
        return nm

    def _import_glb(self, path: str) -> tuple[list[tuple[bpy.types.Mesh, Matrix]], int]:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=path)
        new_objs = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()
        parts: list[tuple[bpy.types.Mesh, Matrix]] = []
        tris = 0
        for o in new_objs:
            if o.type == "MESH" and o.data is not None and len(o.data.vertices) > 0:
                wm = o.matrix_world.copy()
                m = o.data
                m.use_fake_user = True
                for mi, mat in enumerate(m.materials):
                    m.materials[mi] = self._remap_mat(mat.name if mat else "")
                m.calc_loop_triangles()
                tris += len(m.loop_triangles)
                parts.append((m, wm))
        for o in new_objs:
            bpy.data.objects.remove(o, do_unlink=True)
        return parts, tris

    def load(self) -> bool:
        if self._loaded:
            return len(self.hull_parts) > 0
        self._loaded = True
        ship_dir = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v4")
        hull_path = os.path.join(ship_dir, "ship.glb")
        if not os.path.isfile(hull_path):
            print(f"[preview_arden_outpost_v1] WARNING: Wyvern GLB missing at {hull_path}", flush=True)
            return False

        self.hull_parts, hull_tris = self._import_glb(hull_path)
        self.gear_parts = []
        self.gear_tris = 0
        n_gear = 0
        for gf in self.GEAR_FILES:
            gp = os.path.join(ship_dir, gf)
            if os.path.isfile(gp):
                gp_parts, gp_tris = self._import_glb(gp)
                self.gear_parts.extend(gp_parts)
                self.gear_tris += gp_tris
                n_gear += 1
        self.total_tris = hull_tris + self.gear_tris

        all_parts = self.hull_parts + self.gear_parts
        lo_x = lo_y = lo_z = 1e9
        hi_x = hi_y = hi_z = -1e9
        for m, wm in all_parts:
            for v in m.vertices:
                wp = wm @ v.co
                lo_x, hi_x = min(lo_x, wp.x), max(hi_x, wp.x)
                lo_y, hi_y = min(lo_y, wp.y), max(hi_y, wp.y)
                lo_z, hi_z = min(lo_z, wp.z), max(hi_z, wp.z)
        self.extents = (hi_x - lo_x, hi_y - lo_y, hi_z - lo_z)
        self.shift_grounded = Matrix.Translation(Vector((-0.5 * (lo_x + hi_x), -0.5 * (lo_y + hi_y), -lo_z)))
        print(
            f"[preview_arden_outpost_v1] Loaded Wyvern V4.5 + {n_gear}/5 deployed gear GLBs: "
            f"{self.total_tris:,d} tris ({self.extents[0]:.1f}x{self.extents[1]:.1f}x{self.extents[2]:.1f}m)",
            flush=True,
        )
        return len(self.hull_parts) > 0

    def place(
        self,
        col: bpy.types.Collection,
        pad_top_center: tuple[float, float, float],
        *,
        yaw_deg: float = -40.0,
        target_length_m: float = 17.5,
        label: str = "Wyvern_PAD01",
    ) -> list[bpy.types.Object]:
        if not self.load():
            return []
        sc = target_length_m / max(self.extents[0], self.extents[1], 1e-3)
        base_m = (
            Matrix.Translation(Vector((pad_top_center[0], pad_top_center[1], pad_top_center[2] + 0.015)))
            @ Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ").to_matrix().to_4x4()
            @ Matrix.Scale(sc, 4)
            @ self.shift_grounded
        )
        placed: list[bpy.types.Object] = []
        for idx, (mesh, local_m) in enumerate(self.hull_parts + self.gear_parts):
            o = bpy.data.objects.new(f"{label}_{idx}", mesh)
            o.matrix_world = base_m @ local_m
            col.objects.link(o)
            placed.append(o)
        return placed


# ===========================================================================
# 3. Arden Mountain-River Gorge Terrain, Mossy Cliffs, Alpine River & Waterfall
# ===========================================================================
def _smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 <= e0:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def river_center_y(x: float) -> float:
    """Deterministic meandering alpine river centerline Y(x) flowing East (+X) -> West (-X)."""
    return -2.2 + 5.2 * math.sin((x - 10.0) * 0.042) + 2.0 * math.cos(x * 0.082)


def gorge_terrain_z(x: float, y: float) -> float:
    """Deterministic sculpted mountain-river gorge heightfield with exact terraced cliff benches
    for every outpost structure (zero floating slabs, zero buried bridges!).
    """
    yr = river_center_y(x)
    dy = y - yr
    ad = abs(dy)

    # Multi-frequency natural granite & forest ridge undulation
    n1 = 2.6 * math.sin(x * 0.036 + 0.4) * math.cos(y * 0.032 - 0.3)
    n2 = 1.25 * math.sin(x * 0.095 - y * 0.082)
    n3 = 0.55 * math.cos(x * 0.21 + y * 0.19)
    rough = n1 + n2 + n3

    # Riverbed elevation steps up +3.1m upstream of the Micro-Hydro Weir at X ≈ +22m!
    weir_step = 3.1 * _smoothstep(20.5, 25.0, x)
    z_bed = -3.4 + weir_step + 0.35 * math.sin(x * 0.18 + y * 0.22)

    # Steep mossy granite canyon banks rising from river edge (ad = 7.5..14.0m) up to Z ≈ 8.5m
    bank_t = _smoothstep(6.8, 13.8, ad)
    z_base = z_bed * (1.0 - bank_t) + (8.4 + rough * 0.72) * bank_t

    # North mountain slopes: dramatic V-shaped alpine river valley opening toward distant misty peaks!
    # Flanking ridges rise boldly on left/right while center valley stays lower so sky & misty peaks crown the frame!
    valley_gap = 1.0 - 0.58 * math.exp(-((x - 10.0) / 58.0) ** 2)
    north_rise = (
        _smoothstep(22.0, 105.0, y) * 24.0 * valley_gap
        + _smoothstep(105.0, 290.0, y) * 82.0 * (0.65 + 0.45 * valley_gap)
    )
    # South forested ridge rising gently behind the south bridge bank (Y < -26m)
    south_rise = _smoothstep(26.0, 95.0, -y) * 16.0 + _smoothstep(80.0, 220.0, -y) * 42.0
    # Flanking eastern & western gorge mountain walls
    flank_rise = _smoothstep(46.0, 175.0, abs(x)) * 54.0

    # Craggy alpine peak modulation on distant backdrop ridges (sharp Cascade/MicroTech granite silhouettes!)
    dist_r = math.hypot(x, y)
    ridge_detail = _smoothstep(60.0, 165.0, dist_r) * (
        22.0 * abs(math.sin(x * 0.019 + y * 0.012))
        + 12.0 * abs(math.cos(x * 0.037 - y * 0.031))
        + 5.5 * math.sin(x * 0.085 + y * 0.072)
    )
    z = z_base + north_rise + south_rise + flank_rise + ridge_detail

    # Carve clean intentional architectural terrace pads (smooth blend into surrounding cliff!)
    pads = [
        # (cx, cy, target_z, r_inner, r_outer)
        (0.0,   14.8,  8.45, 9.5,  17.5),   # Cantilever Pavilion rear plaza & cliff shelf
        (-10.5,  9.2,  8.40, 4.5,   9.5),   # Bridge north landing terrace
        (-10.5, -18.5, 8.35, 6.2,  12.5),   # Bridge south forested trailhead bluff
        (-32.0, 20.5,  8.95, 7.5,  15.5),   # Cliff Starport Apron cliff-anchor abutment (front drops off!)
        (25.0,  16.5,  9.45, 9.5,  16.5),   # Xenobotany Conservatory Dome terrace
        (-15.5, 31.0, 13.45, 8.8,  16.5),   # Eco-Crew Habitat hillside terrace
        (15.0,  34.0, 14.95, 6.2,  13.5),   # Atmospheric Sensor Spire rocky knoll
        (-34.0, 33.5,  9.15, 8.5,  15.5),   # Field Supply Depot service bench
    ]
    for cx, cy, tz, r_in, r_out in pads:
        d = math.hypot(x - cx, y - cy)
        if d < r_out:
            w = 1.0 - _smoothstep(r_in, r_out, d)
            z = z * (1.0 - w) + tz * w

    # Ensure river channel under the Cantilever Pavilion & Starport overhang stays open & deep!
    if ad < 8.5 and -46.0 < x < 21.0:
        w_riv = 1.0 - _smoothstep(5.5, 8.5, ad)
        z = z * (1.0 - w_riv) + (-3.2 + 0.3 * math.sin(x * 0.2)) * w_riv

    return z


def _make_arden_terrain_material(name: str = "ARD_Terrain_MossForest") -> bpy.types.Material:
    """Rich dual-scale mossy granite cliffs + lush temperate conifer forest floor + damp river rock!"""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mats_meta = pbr.list_available_materials()
    rock_maps = mats_meta["cliff_rock"]["maps"]

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    # Dual-scale world-aligned scanned `cliff_rock` granite (0.04 macro crags + 0.16 detail rock!)
    mp1 = nt.nodes.new("ShaderNodeMapping")
    mp1.inputs["Scale"].default_value = (0.04, 0.04, 0.04)
    nt.links.new(geom.outputs["Position"], mp1.inputs["Vector"])
    mp2 = nt.nodes.new("ShaderNodeMapping")
    mp2.inputs["Scale"].default_value = (0.16, 0.16, 0.16)
    nt.links.new(geom.outputs["Position"], mp2.inputs["Vector"])

    def _tex(key: str, cs: str, vec):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = pbr._load_image_cached(pbr.PBR_LIB_DIR / rock_maps[key], colorspace=cs)
        n.projection = "BOX"
        n.projection_blend = 0.28
        nt.links.new(vec, n.inputs["Vector"])
        return n

    rc1 = _tex("col", "sRGB", mp1.outputs["Vector"])
    rc2 = _tex("col", "sRGB", mp2.outputs["Vector"])
    rd1 = _tex("disp", "Non-Color", mp1.outputs["Vector"])
    rd2 = _tex("disp", "Non-Color", mp2.outputs["Vector"])

    granite_col = pbr._mix_rgba(nt, "MIX", 0.48, rc1.outputs["Color"], rc2.outputs["Color"])
    granite_col = pbr._mix_rgba(nt, "MULTIPLY", 1.0, granite_col, (0.44, 0.46, 0.45))

    # Rich dark Pacific-Northwest mossy pine-needle forest floor + exposed rugged granite crags!
    n_veg = nt.nodes.new("ShaderNodeTexNoise")
    n_veg.inputs["Scale"].default_value = 0.065
    n_veg.inputs["Detail"].default_value = 8.0
    n_veg.inputs["Roughness"].default_value = 0.72
    nt.links.new(geom.outputs["Position"], n_veg.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 0.85
    n_micro.inputs["Detail"].default_value = 7.0
    nt.links.new(geom.outputs["Position"], n_micro.inputs["Vector"])

    # Deep dark pine-duff & forest moss (ZERO bright golf-course lime green!)
    moss_floor = pbr._mix_rgba(
        nt, "MIX", n_veg.outputs["Fac"],
        (0.032, 0.068, 0.024), (0.088, 0.132, 0.042),
    )
    moss_floor = pbr._mix_rgba(
        nt, "MIX", pbr._map_range(nt, n_micro.outputs["Fac"], 0.25, 0.78, 0.0, 0.52),
        moss_floor, (0.062, 0.048, 0.030),
    )

    # Higher slope threshold (0.72..0.90) so granite crags & cliff strata break boldly through the mossy slopes!
    slope_mod = pbr._math(nt, "ADD", sep_n.outputs["Z"], pbr._map_range(nt, n_veg.outputs["Fac"], 0.0, 1.0, -0.18, 0.16))
    veg_mask = pbr._map_range(nt, slope_mod, 0.72, 0.90, 0.0, 1.0, interp="SMOOTHSTEP")
    # Keep waterline rocks (Z < 3.2m) & high alpine granite peaks (Z > 42m) rugged exposed craggy rock!
    above_water = pbr._map_range(nt, sep_p.outputs["Z"], 2.0, 5.2, 0.0, 1.0, interp="SMOOTHSTEP")
    below_alpine = pbr._map_range(nt, sep_p.outputs["Z"], 36.0, 62.0, 1.0, 0.12, interp="SMOOTHSTEP")
    veg_mask = pbr._math(nt, "MULTIPLY", veg_mask, pbr._math(nt, "MULTIPLY", above_water, below_alpine), use_clamp=True)

    col_final = pbr._mix_rgba(nt, "MIX", veg_mask, granite_col, moss_floor)
    # Wet dark sheen right along river waterline (Z < 1.8m)
    wet_mask = pbr._map_range(nt, sep_p.outputs["Z"], 1.8, -0.4, 0.0, 1.0, interp="SMOOTHSTEP")
    col_final = pbr._mix_rgba(nt, "MULTIPLY", pbr._math(nt, "MULTIPLY", wet_mask, 0.55, use_clamp=True), col_final, (0.36, 0.39, 0.38))
    rough_final = pbr._mix_float(nt, wet_mask, pbr._mix_float(nt, veg_mask, 0.86, 0.82), 0.32)

    nt.links.new(col_final, bsdf.inputs["Base Color"])
    nt.links.new(rough_final, bsdf.inputs["Roughness"])

    b1 = nt.nodes.new("ShaderNodeBump")
    b1.inputs["Strength"].default_value = 1.0
    b1.inputs["Distance"].default_value = 0.85
    nt.links.new(rd1.outputs["Color"], b1.inputs["Height"])
    b2 = nt.nodes.new("ShaderNodeBump")
    b2.inputs["Strength"].default_value = 0.72
    b2.inputs["Distance"].default_value = 0.22
    nt.links.new(rd2.outputs["Color"], b2.inputs["Height"])
    nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])
    nt.links.new(b2.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_alpine_river_material(name: str = "ARD_AlpineRiver", twilight: bool = False) -> bpy.types.Material:
    """Clear reflective emerald-slate alpine river water with directional current ripples & rapids foam."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["IOR"].default_value = 1.333
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.62)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    # Stretched flow-aligned ripple waves along X river flow!
    mp_flow = nt.nodes.new("ShaderNodeMapping")
    mp_flow.inputs["Scale"].default_value = (0.18, 0.52, 0.35)
    nt.links.new(geom.outputs["Position"], mp_flow.inputs["Vector"])

    n_w1 = nt.nodes.new("ShaderNodeTexNoise")
    n_w1.inputs["Scale"].default_value = 1.4
    n_w1.inputs["Detail"].default_value = 7.0
    n_w1.inputs["Roughness"].default_value = 0.56
    nt.links.new(mp_flow.outputs["Vector"], n_w1.inputs["Vector"])

    n_w2 = nt.nodes.new("ShaderNodeTexNoise")
    n_w2.inputs["Scale"].default_value = 5.5
    n_w2.inputs["Detail"].default_value = 5.0
    n_w2.inputs["Roughness"].default_value = 0.52
    nt.links.new(mp_flow.outputs["Vector"], n_w2.inputs["Vector"])

    # Aerated whitewater current streaks on wave crests
    foam = pbr._map_range(nt, n_w1.outputs["Fac"], 0.68, 0.86, 0.0, 0.55, interp="SMOOTHSTEP")
    water_rgb = (0.008, 0.022, 0.030) if twilight else (0.015, 0.052, 0.046)
    foam_rgb = (0.58, 0.72, 0.80) if twilight else (0.82, 0.90, 0.90)
    col = pbr._mix_rgba(nt, "MIX", foam, water_rgb, foam_rgb)
    rough = pbr._mix_float(nt, foam, 0.042 if twilight else 0.055, 0.38)

    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(rough, bsdf.inputs["Roughness"])

    b1 = nt.nodes.new("ShaderNodeBump")
    b1.inputs["Strength"].default_value = 0.24
    b1.inputs["Distance"].default_value = 0.08
    nt.links.new(n_w1.outputs["Fac"], b1.inputs["Height"])
    b2 = nt.nodes.new("ShaderNodeBump")
    b2.inputs["Strength"].default_value = 0.14
    b2.inputs["Distance"].default_value = 0.03
    nt.links.new(n_w2.outputs["Fac"], b2.inputs["Height"])
    nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])
    nt.links.new(b2.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_waterfall_foam_material(name: str = "ARD_WaterfallFoam", twilight: bool = False) -> bpy.types.Material:
    """Aerated rushing whitewater cascade sheet pouring over the Micro-Hydro Weir spillway."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.6, 1.6, 0.28)
    nt.links.new(geom.outputs["Position"], mp.inputs["Vector"])
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 1.4
    ns.inputs["Detail"].default_value = 6.0
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])

    c_lo = (0.34, 0.56, 0.68) if twilight else (0.62, 0.80, 0.84)
    c_hi = (0.76, 0.90, 0.96) if twilight else (0.94, 0.98, 0.99)
    nt.links.new(pbr._mix_rgba(nt, "MIX", ns.outputs["Fac"], c_lo, c_hi), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.26
    if twilight and bsdf.inputs.get("Emission Color") is not None:
        bsdf.inputs["Emission Color"].default_value = (0.14, 0.72, 0.88, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.45
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.42
    bm.inputs["Distance"].default_value = 0.06
    nt.links.new(ns.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_arden_environment(col: bpy.types.Collection, twilight: bool = False) -> None:
    """Builds the sculpted high-res mountain-river gorge terrain, alpine river, upper pool & weir waterfall."""
    # 1. Sculpted Multi-Resolution Terrain Mesh (fine detail in outpost gorge + expansive backdrop peaks!)
    bm = bmesh.new()
    # Non-uniform grid: dense 1.5m-2.5m spacing in core [-65..+65], wider out to [-260..+260]
    xs = [i * 1.8 for i in range(-36, 37)]
    xs = [-260, -195, -145, -105, -80] + xs + [80, 105, 145, 195, 260]
    ys = [i * 1.8 for i in range(-34, 38)]
    ys = [-220, -165, -120, -88, -68] + ys + [80, 108, 145, 195, 260, 340]

    grid: list[list[bmesh.types.BMVert]] = []
    for y in ys:
        row: list[bmesh.types.BMVert] = []
        for x in xs:
            row.append(bm.verts.new(Vector((x, y, gorge_terrain_z(x, y)))))
        grid.append(row)
    for iy in range(len(ys) - 1):
        for ix in range(len(xs) - 1):
            bm.faces.new([grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    tmesh = bpy.data.meshes.new("ARD_GorgeTerrain")
    bm.to_mesh(tmesh)
    bm.free()
    tmesh.polygons.foreach_set("use_smooth", [True] * len(tmesh.polygons))
    tmesh.materials.append(_make_arden_terrain_material())
    tobj = bpy.data.objects.new("ARD_GorgeTerrain", tmesh)
    col.objects.link(tobj)

    # 2. Main Shimmering Alpine River Plane (Z = 0.0m, X in [-240, +23])
    water_mat = _make_alpine_river_material(f"ARD_River_{'tw' if twilight else 'day'}", twilight=twilight)
    bm_w = bmesh.new()
    wx_vals = [-240 + i * 6.0 for i in range(45)]
    wy_offs = [-24.0, -12.0, -5.0, 0.0, 5.0, 12.0, 24.0]
    wgrid = []
    for x in wx_vals:
        yc = river_center_y(x)
        wgrid.append([bm_w.verts.new(Vector((x, yc + dy, 0.0))) for dy in wy_offs])
    for ix in range(len(wx_vals) - 1):
        for iy in range(len(wy_offs) - 1):
            bm_w.faces.new([wgrid[ix][iy], wgrid[ix + 1][iy], wgrid[ix + 1][iy + 1], wgrid[ix][iy + 1]])
    wmesh = bpy.data.meshes.new("ARD_RiverLower")
    bm_w.to_mesh(wmesh)
    bm_w.free()
    wmesh.polygons.foreach_set("use_smooth", [True] * len(wmesh.polygons))
    wmesh.materials.append(water_mat)
    col.objects.link(bpy.data.objects.new("ARD_RiverLower", wmesh))

    # 3. Upper River Reservoir Pool Upstream of Micro-Hydro Weir (Z = +3.05m, X in [+22.5, +220])
    bm_u = bmesh.new()
    ux_vals = [22.2 + i * 8.0 for i in range(26)]
    ugrid = []
    for x in ux_vals:
        yc = river_center_y(x)
        ugrid.append([bm_u.verts.new(Vector((x, yc + dy, 3.05))) for dy in wy_offs])
    for ix in range(len(ux_vals) - 1):
        for iy in range(len(wy_offs) - 1):
            bm_u.faces.new([ugrid[ix][iy], ugrid[ix + 1][iy], ugrid[ix + 1][iy + 1], ugrid[ix][iy + 1]])
    umesh = bpy.data.meshes.new("ARD_RiverUpper")
    bm_u.to_mesh(umesh)
    bm_u.free()
    umesh.polygons.foreach_set("use_smooth", [True] * len(umesh.polygons))
    umesh.materials.append(water_mat)
    col.objects.link(bpy.data.objects.new("ARD_RiverUpper", umesh))

    # 4. Cascading Whitewater Waterfall Spillway Sheet Pouring from the Hydro Weir (X = 22.4 -> 18.8m)
    bm_f = bmesh.new()
    f_rows = []
    for si in range(9):
        t = si / 8.0
        fx = 22.3 - t * 3.6
        fz = 3.05 * (1.0 - t * t) + 0.05
        row = []
        for yi in range(11):
            v = (yi / 10.0) * 2.0 - 1.0
            fy = river_center_y(21.0) + v * 7.8
            rip = 0.14 * math.sin(v * 14.0 + t * 5.0)
            row.append(bm_f.verts.new(Vector((fx + rip, fy, fz))))
        f_rows.append(row)
    for si in range(8):
        for yi in range(10):
            bm_f.faces.new([f_rows[si][yi], f_rows[si][yi + 1], f_rows[si + 1][yi + 1], f_rows[si + 1][yi]])
    fmesh = bpy.data.meshes.new("ARD_WaterfallSheet")
    bm_f.to_mesh(fmesh)
    bm_f.free()
    fmesh.polygons.foreach_set("use_smooth", [True] * len(fmesh.polygons))
    fmesh.materials.append(_make_waterfall_foam_material(f"ARD_Wf_{'tw' if twilight else 'day'}", twilight=twilight))
    col.objects.link(bpy.data.objects.new("ARD_WaterfallSheet", fmesh))


# ===========================================================================
# 4. Unified Cache Builder (10 Arden Modules + Forest Scatter + Micro-Kit + Variants)
# ===========================================================================
def build_full_asset_caches(
    mats: dict[str, bpy.types.Material],
    *,
    export_dir: str | None = None,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, Any]]:
    """Builds all 10 Arden modules + 6 conifer/boulder scatter meshes + selected micro_kit /
    micro_kit_frontier / micro_kit_variants (`core_luxury` + `frontier_salvage`) parts!
    """
    cache, manifest = ard.build_arden_kit_cache(mats, export_dir=export_dir, verbose=True)

    # Add auxiliary varied single conifers, boulders & ferns for lush canyon forest coverage
    cache.update(ard.build_scatter_forest_cache(mats))

    # Add selected Tier-1 micro_kit parts dressed into terraces, pad, depot & Bio-Lab interior
    mk_ids = [
        "mk_pipe_bundle_4m", "mk_cryo_sphere_cluster", "mk_deck_strobe_bollard",
        "mk_holo_sign_housing", "mk_int_ergo_chair", "mk_int_holo_pedestal",
        "mk_int_wall_cabinet", "mk_int_seam_rib_pillar", "mk_sensor_mast_tall",
    ]
    cache.update(mk.build_micro_kit_cache(mats, part_ids=mk_ids, export_dir=None, verbose=False))

    # Add selected Tier-1 micro_kit_frontier parts (courtyard benches, lamps, bonsai, crates, cisterns!)
    mkf_ids = [
        "mkf_civic_planter_bench_4m", "mkf_street_lamp_arch_4m", "mkf_glass_balustrade_4m",
        "mkf_sculpted_planter_tree", "mkf_aeroponic_foliage_cluster", "mkf_transit_totem_holo",
        "mkf_strapped_cargo_cluster", "mkf_water_cistern_pod", "mkf_atmo_condenser_fin_unit",
        "mkf_cable_reel_and_hoses", "mkf_padded_booth_table_4m", "mkf_tool_workbench_4m",
    ]
    cache.update(mkf.build_micro_kit_frontier_cache(mats, part_ids=mkf_ids, export_dir=None, verbose=False))

    # Add curated `core_luxury` & `frontier_salvage` variants from `micro_kit_variants.py`!
    v_mats_lux = mkv.build_variant_materials("core_luxury")
    v_mats_sal = mkv.build_variant_materials("frontier_salvage")
    # Harmonize shared base slots with Arden's cohesive palette while keeping distinct datablocks
    for vm in (v_mats_lux, v_mats_sal):
        for k in ("mk_ui_screen", "mk_signage_plate", "mk_glass", "mk_upholstery"):
            if k in mats:
                vm[k] = mats[k]
    variant_picks = [
        ("mk_int_tactical_console__core_luxury", v_mats_lux),
        ("mk_floodlight_bank__core_luxury", v_mats_lux),
        ("mk_comms_dish_assembly__core_luxury", v_mats_lux),
        ("mk_maint_balcony_4m__frontier_salvage", v_mats_sal),
    ]
    for vid, vm in variant_picks:
        spec = mkv.VARIANT_BY_ID[vid]
        vb = mkv.VariantBuilder(vid)
        spec["builder"](vb)
        cache[vid] = vb.finish(vm)

    return cache, manifest


# ===========================================================================
# 5. Outpost Site Composition (Hero Outpost + Forest Scatter + Micro-Kit Dressing)
# ===========================================================================
def compose_arden_outpost(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Mesh],
    mats: dict[str, bpy.types.Material],
    wyvern: WyvernArdenLoader,
    *,
    twilight: bool = False,
    for_interior_shot: bool = False,
) -> dict[str, Any]:
    """Assembles the complete Arden Temperate Forest Research Outpost & River-Cliff Complex."""
    col_env = bpy.data.collections.new("ARD_Environment")
    col_arch = bpy.data.collections.new("ARD_Architecture")
    col_micro = bpy.data.collections.new("ARD_MicroDressing")
    col_forest = bpy.data.collections.new("ARD_BorealForest")
    col_ship = bpy.data.collections.new("ARD_Wyvern")
    for c in (col_env, col_arch, col_micro, col_forest, col_ship):
        scene.collection.children.link(c)

    # 1. Sculpted Mountain-River Gorge Terrain, River & Weir Waterfall
    build_arden_environment(col_env, twilight=twilight)

    a_arch = mk.MicroAssembler(cache, collection=col_arch, mat_overrides=mats)
    a_mic = mk.MicroAssembler(cache, collection=col_micro, mat_overrides=mats)
    a_for = mk.MicroAssembler(cache, collection=col_forest, mat_overrides=mats)

    # 2. Core 9 Exterior Purpose-Sculpted Outpost Modules (Zero Awkward Stitching!)
    # (1) Iconic 32m Cantilevered Gorge Research Pavilion jutting dramatically over the river!
    if not for_interior_shot:
        a_arch.stamp("ard_cantilever_research_pavilion_32m", loc=(0.0, 9.2, 8.5), rot_deg=(0, 0, 0))
    else:
        # Place the Pavilion slightly lower/east or omit its roof directly in front of the elevated Bio-Lab
        # so the Bio-Lab Observatory commands an unobstructed panoramic view over the bridge, river, dome & Wyvern!
        pass

    # (2) 18m Xenobotany Conservatory Dome perched on the eastern rocky terrace overlooking the waterfall!
    dome_loc = (18.5, 13.5, 9.5) if for_interior_shot else (25.0, 16.5, 9.5)
    a_arch.stamp("ard_botanical_conservatory_dome_18m", loc=dome_loc, rot_deg=(0, 0, -24))

    # (3) 28m Cantilevered Cliffside Starport Apron (`PAD 01`) jutting over the western gorge bend!
    pad_loc = (-19.0, 9.0, 12.2) if for_interior_shot else (-32.0, 12.0, 9.0)
    a_arch.stamp("ard_cliff_starport_apron_28m", loc=pad_loc, rot_deg=(0, 0, -18))

    # (4) 34m Atmospheric / Ecological Monitoring Spire soaring from the high mossy knoll behind!
    a_arch.stamp("ard_atmo_sensor_spire_34m", loc=(15.0, 34.0, 15.0), rot_deg=(0, 0, 15))

    # (5) 24m Sweeping Parabolic Titanium & Cedar River Suspension Bridge spanning south bank -> pavilion plaza!
    a_arch.stamp("ard_river_suspension_walkway_24m", loc=(-10.5, -4.5, 8.5), rot_deg=(0, 0, 90))

    # (6) 18m 2-Storey Hillside Eco-Crew Habitat Shell nestled on the mid-slope terrace!
    if not for_interior_shot:
        a_arch.stamp("ard_crew_habitat_terrace_18m", loc=(-15.5, 31.0, 13.5), rot_deg=(0, 0, -10))

    # (7) 20m Micro-Hydro River Turbine Dam integrated squarely across the upper-east river channel!
    a_arch.stamp("ard_hydro_generator_weir_20m", loc=(22.0, -0.5, 0.0), rot_deg=(0, 0, -82))

    # (9) 16m Armored Field Supply Depot tucked on the northwest service bench behind the pad!
    a_arch.stamp("ard_field_supply_depot_16m", loc=(-34.0, 33.5, 9.2), rot_deg=(0, 0, -14))

    # 3. Real Sculpted 171k-Tri Wyvern V4.5 + ALL 5 Deployed Landing Gear GLBs on `PAD 01`!
    wyvern.place(col_ship, pad_top_center=pad_loc, yaw_deg=-42.0, target_length_m=17.5, label="Wyvern_PAD01")

    # 4. Hand-Crafted Micro-Kit & Frontier Dressing on Bridge Approaches, Terraces, Pad & Depot!
    # South Bridge Trailhead Terrace (Foreground of Eye-Level Shot 2!)
    a_mic.stamp("mkf_civic_planter_bench_4m", loc=(-14.6, -16.8, 8.38), rot_deg=(0, 0, 52))
    a_mic.stamp("mkf_civic_planter_bench_4m", loc=(-6.4, -16.8, 8.38), rot_deg=(0, 0, -52))
    a_mic.stamp("mkf_street_lamp_arch_4m", loc=(-13.2, -14.8, 8.38), rot_deg=(0, 0, -70))
    a_mic.stamp("mkf_street_lamp_arch_4m", loc=(-7.8, -14.8, 8.38), rot_deg=(0, 0, 70))
    a_mic.stamp("mkf_transit_totem_holo", loc=(-7.2, -13.6, 8.38), rot_deg=(0, 0, -155))
    a_mic.stamp("mkf_sculpted_planter_tree", loc=(-15.4, -14.0, 8.35), rot_deg=(0, 0, 20))
    a_mic.stamp("mkf_strapped_cargo_cluster", loc=(-5.8, -19.8, 8.35), rot_deg=(0, 0, -24))

    # North Pavilion Plaza & Overlook Walkway Connecting Bridge -> Pavilion -> Starport Pad!
    a_mic.stamp("mkf_street_lamp_arch_4m", loc=(-13.2, 7.6, 8.42), rot_deg=(0, 0, -90))
    a_mic.stamp("mkf_street_lamp_arch_4m", loc=(-7.6, 7.6, 8.42), rot_deg=(0, 0, 90))
    a_mic.stamp("mkf_civic_planter_bench_4m", loc=(-17.5, 11.2, 8.48), rot_deg=(0, 0, -12))
    a_mic.stamp("mkf_glass_balustrade_4m", loc=(-17.5, 8.6, 8.45), rot_deg=(0, 0, 0))
    a_mic.stamp("mkf_glass_balustrade_4m", loc=(-21.6, 8.6, 8.55), rot_deg=(0, 0, -8))
    a_mic.stamp("mkf_aeroponic_foliage_cluster", loc=(17.2, 11.4, 8.65), rot_deg=(0, 0, 15))
    a_mic.stamp("mkf_atmo_condenser_fin_unit", loc=(18.6, 15.8, 9.20), rot_deg=(0, 0, 35))
    a_mic.stamp("mkf_water_cistern_pod", loc=(-24.5, 29.0, 9.15), rot_deg=(0, 0, 12))

    # Starport Pad & Supply Depot Operational Hardware (`core_luxury` + `frontier_salvage` + `micro_kit`!)
    a_mic.stamp("mk_floodlight_bank__core_luxury", loc=(-22.4, 21.8, 9.0), rot_deg=(0, 0, 38), mat_overrides=None)
    a_mic.stamp("mk_floodlight_bank__core_luxury", loc=(-41.8, 19.6, 9.0), rot_deg=(0, 0, -52), mat_overrides=None)
    a_mic.stamp("mk_comms_dish_assembly__core_luxury", loc=(-26.2, 34.5, 15.2), rot_deg=(0, 0, -25), mat_overrides=None)
    a_mic.stamp("mk_maint_balcony_4m__frontier_salvage", loc=(-25.2, 32.0, 9.2), rot_deg=(0, 0, -15), mat_overrides=None)
    a_mic.stamp("mk_cryo_sphere_cluster", loc=(-41.8, 28.5, 9.15), rot_deg=(0, 0, 12))
    a_mic.stamp("mk_pipe_bundle_4m", loc=(-39.5, 25.2, 9.15), rot_deg=(0, 0, 75))
    a_mic.stamp("mkf_strapped_cargo_cluster", loc=(-28.6, 26.8, 9.15), rot_deg=(0, 0, -20))
    a_mic.stamp("mkf_cable_reel_and_hoses", loc=(-24.2, 18.8, 9.02), rot_deg=(0, 0, 35))
    a_mic.stamp("mkf_tool_workbench_4m", loc=(-36.2, 27.6, 9.18), rot_deg=(0, 0, -14))

    # 5. Lush Layered Boreal Conifer Forest, Mossy Granite River Boulders & Ferns!
    # Strict exclusion zones keep buildings, bridge, pad, river channel & hero camera sightlines 100% clear!
    exclusions = [
        (0.0,   10.5, 18.5),   # Cantilever Research Pavilion
        (25.0,  16.5, 12.2),   # Conservatory Dome
        (-32.0, 12.0, 16.5),   # Cliff Starport Apron + Wyvern
        (-10.5, -4.5, 13.5),   # River Suspension Bridge corridor
        (-10.5, -16.5, 7.2),   # South bridge trailhead approach (keep Shot 2 eye clear!)
        (-15.5, 31.0, 12.5),   # Eco-Crew Habitat
        (15.0,  34.0,  8.5),   # Eco-Sensor Spire
        (-34.0, 33.5, 12.0),   # Supply Depot
        (22.0,  -0.5, 12.5),   # Micro-Hydro Weir
        (-52.0, -48.0, 23.0),  # Wide camera 1 & 4 clear cone (keep foreground left lens clear!)
        (0.0,   35.0, 15.5) if for_interior_shot else (999.0, 999.0, 1.0),  # Bio-Lab interior shell clear zone
    ]

    def _is_clear_for_tree(tx: float, ty: float) -> bool:
        yr = river_center_y(tx)
        if abs(ty - yr) < 9.5:
            return False  # Never plant pines inside the rushing river!
        # Keep direct sightline corridor from Shot 1/4 camera to Pavilion & Bridge clean
        if -48.0 < tx < -16.0 and -42.0 < ty < -12.0:
            return False
        for ex, ey, er in exclusions:
            if math.hypot(tx - ex, ty - ey) < er:
                return False
        return True

    # Hand-placed Hero Conifer Clusters (`ard_forest_conifer_hero_cluster`) framing key compositions!
    hero_clusters = [
        (-21.5, -17.5, 1.02, 25),   # Frames left foreground of bridge / south bank
        (2.5,   -18.8, 1.10, -40),  # Frames right foreground of bridge / river bend
        (14.5,  -16.2, 0.96, 85),   # Riverbank grove across from waterfall
        (-48.5,  22.0, 1.15, 12),   # Framing pine massif behind Starport Pad
        (38.5,   22.5, 1.18, -32),  # Framing pine grove beside Conservatory Dome
        (-2.0,   29.5, 1.08, 60) if not for_interior_shot else (36.0, 34.0, 1.12, 60),
        (28.0,   36.0, 1.22, 110),  # Ridge behind Conservatory & Spire
        (-28.0,  48.0, 1.25, -15),  # Upper ridge behind Depot & Habitat
        (6.0,    50.0, 1.28, 45),   # Upper ridge behind Spire
    ]
    for cx, cy, sc, yaw in hero_clusters:
        cz = gorge_terrain_z(cx, cy) - 0.35
        a_for.stamp("ard_forest_conifer_hero_cluster", loc=(cx, cy, cz), rot_deg=(0, 0, yaw), scale=sc)

    # Procedural Layered Boreal Conifer Forest Blanket across Canyon Slopes & Upper Mountain Ridges (~430 trees!)
    rng = random.Random(2026)
    tree_ids = ["ard_pine_tall_a", "ard_pine_tall_b", "ard_pine_mid_a", "ard_pine_young"]
    placed_trees: list[tuple[float, float]] = []
    for _ in range(2400):
        if len(placed_trees) >= 430:
            break
        tx = rng.uniform(-140.0, 145.0)
        ty = rng.uniform(-62.0, 178.0)
        if not _is_clear_for_tree(tx, ty):
            continue
        # Keep Shot 2 eye-level terrace sightline completely clear!
        if -18.5 < tx < -5.5 and -25.0 < ty < -12.0:
            continue
        # Keep Shot 3 exterior view toward Conservatory Dome & Wyvern V4.5 unobstructed!
        if for_interior_shot and -26.0 < tx < 24.0 and 5.0 < ty < 34.0:
            continue
        min_sp = 4.6 if math.hypot(tx, ty) < 58.0 else 6.2
        if any(math.hypot(tx - px, ty - py) < min_sp for px, py in placed_trees):
            continue
        tz = gorge_terrain_z(tx, ty)
        if tz < 3.5 or tz > 56.0:
            continue
        tid = rng.choice(tree_ids)
        sc = rng.uniform(0.84, 1.42)
        if ty > 50.0:
            sc *= 1.24
        a_for.stamp(
            tid,
            loc=(tx, ty, tz - 0.35),
            rot_deg=(rng.uniform(-2.5, 2.5), rng.uniform(-2.5, 2.5), rng.uniform(0.0, 360.0)),
            scale=sc,
        )
        placed_trees.append((tx, ty))

    # Mossy Granite Riverbank Boulders & Foreground Ridge Outcrops (Zero bare lawns in foreground!)
    boulder_sites = [
        (-20.0, river_center_y(-20.0) - 6.8, 1.15),
        (-16.5, river_center_y(-16.5) + 6.4, 0.95),
        (-4.5,  river_center_y(-4.5)  - 6.5, 1.20),
        (6.0,   river_center_y(6.0)   - 6.2, 1.35),
        (13.5,  river_center_y(13.5)  + 5.8, 1.25),
        (16.0,  river_center_y(16.0)  - 6.0, 1.10),
        (-28.0, river_center_y(-28.0) + 6.8, 1.30),
        (-6.2,  -15.4, 0.72),
        (-14.8, -15.6, 0.78),
        # Rich mossy boulder & fern grounding on foreground south-east slope of Shots 1 & 4!
        (-22.5, -28.0, 1.45),
        (-15.5, -31.5, 1.25),
        (-28.0, -34.0, 1.15),
        (-9.5,  -26.8, 1.10),
    ]
    for bi, (bx, by, bsc) in enumerate(boulder_sites):
        bz = max(-0.4, gorge_terrain_z(bx, by) - 0.35)
        bid = "ard_boulder_large" if (bi % 2 == 0) else "ard_boulder_med"
        a_for.stamp(bid, loc=(bx, by, bz), rot_deg=(0, 0, bi * 53.0), scale=bsc)

    # Lush Sword-Fern Patches hugging Bridge Trailhead, Plaza & Foreground Riverbank!
    fern_pts = [
        (-13.8, -13.4), (-7.2, -13.2), (-15.0, -16.2), (-5.8, -16.4),
        (-13.6,  8.2),  (-7.4,  8.4),  (-16.2, 10.2),  (16.6, 12.8),
        (-20.0, -26.5), (-14.5, -29.2), (-25.5, -32.2), (-11.2, -25.0),
    ]
    for fi, (fx, fy) in enumerate(fern_pts):
        fz = gorge_terrain_z(fx, fy) - 0.05
        a_for.stamp("ard_fern_patch", loc=(fx, fy, fz), rot_deg=(0, 0, fi * 47.0), scale=1.05)

    # 6. If Rendering Shot 3: Place Navigable `ard_cantilever_biolab_interior_24m` + Interior Micro-Kit Dressing!
    if for_interior_shot:
        obs_origin = Vector((0.0, 35.0, 14.5))
        a_arch.stamp("ard_cantilever_biolab_interior_24m", loc=tuple(obs_origin), rot_deg=(0, 0, 0))
        # Dress interior with `core_luxury` console, ergonomic chairs, holographic canyon pedestal & aeroponic pods!
        a_mic.stamp(
            "mk_int_tactical_console__core_luxury",
            loc=tuple(obs_origin + Vector((-3.6, 2.2, 0.34))),
            rot_deg=(0, 0, -18),
            mat_overrides=None,
        )
        a_mic.stamp("mk_int_ergo_chair", loc=tuple(obs_origin + Vector((-3.2, -2.4, 0.34))), rot_deg=(0, 0, 180))
        a_mic.stamp("mk_int_ergo_chair", loc=tuple(obs_origin + Vector((-4.5, -2.2, 0.34))), rot_deg=(0, 0, 158))
        a_mic.stamp("mk_int_holo_pedestal", loc=tuple(obs_origin + Vector((0.8, -2.6, 0.0))), rot_deg=(0, 0, 0))
        a_mic.stamp("mkf_aeroponic_foliage_cluster", loc=tuple(obs_origin + Vector((6.8, -0.6, 0.0))), rot_deg=(0, 0, 22))
        a_mic.stamp("mkf_aeroponic_foliage_cluster", loc=tuple(obs_origin + Vector((-7.6, 1.8, 0.0))), rot_deg=(0, 0, -35))
        a_mic.stamp("mk_int_wall_cabinet", loc=tuple(obs_origin + Vector((-11.6, 2.6, 0.0))), rot_deg=(0, 0, -90))
        a_mic.stamp("mkf_sculpted_planter_tree", loc=tuple(obs_origin + Vector((9.2, -3.2, 0.0))), rot_deg=(0, 0, 40))

    return {
        "arch_stats": a_arch.stats(),
        "micro_stats": a_mic.stats(),
        "forest_stats": a_for.stats(),
        "trees_placed": len(placed_trees) + len(hero_clusters) * 3,
        "wyvern_tris": wyvern.total_tris,
    }


# ===========================================================================
# 6. Lighting Rigs (Golden Morning / Eye-Level Bridge / Bio-Lab Interior / Twilight Mist)
# ===========================================================================
def setup_golden_morning_lighting(scene: bpy.types.Scene, lcol: bpy.types.Collection) -> None:
    """Crisp golden-morning mountain-valley sunlight carving mossy concrete & conifer relief + soft valley mist!"""
    set_sky_world(
        scene,
        horizon_col=(0.86, 0.80, 0.68),
        mid_sky_col=(0.36, 0.56, 0.78),
        zenith_col=(0.12, 0.28, 0.54),
        ground_col=(0.08, 0.13, 0.08),
        strength=1.08,
        sun_dir=(0.76, -0.46, 0.34),
        sun_glow_col=(1.00, 0.82, 0.52),
        sun_glow_strength=0.95,
        mist_density=0.00042,
        mist_color=(0.78, 0.85, 0.86),
        mist_anisotropy=0.64,
        mist_center=(0.0, 40.0, 38.0),
        mist_size=(680.0, 680.0, 180.0),
    )
    # Warm raking golden morning key sun grazing the Pavilion, Bridge, Conifers & Wyvern V4.5!
    add_light(lcol, "Sun_ArdenMorning", "SUN", (210, -135, 92), energy=5.6, color=(1.00, 0.85, 0.64), target=(0, 10, 10), angle_deg=1.15)
    # Cool alpine sky bounce fill preserving crisp forest shadows without crushing dark pines
    add_light(lcol, "Sun_SkyFill", "SUN", (-180, -90, 140), energy=1.15, color=(0.56, 0.78, 1.00), target=(0, 10, 10), angle_deg=7.0)

    # Subtle practical warm hearth & botanical accents so interior & conservatory read alive even in daylight!
    add_light(lcol, "PavilionHearth", "POINT", (0.0, 7.2, 11.2), energy=22000.0, color=(1.00, 0.72, 0.38), size=3.5)
    add_light(lcol, "ConservatoryBio", "POINT", (25.0, 16.5, 14.8), energy=36000.0, color=(0.24, 0.96, 0.68), size=4.2)
    add_light(lcol, "WeirHydroCyan", "POINT", (20.5, -0.5, 3.2), energy=18000.0, color=(0.14, 0.90, 1.00), size=2.8)
    add_light(lcol, "PadKeySpot", "SPOT", (-22.0, 22.0, 16.5), energy=28000.0, color=(0.94, 0.97, 1.00), target=(-32.0, 12.0, 10.5), size=1.8, spot_deg=78.0)


def setup_biolab_interior_lighting(scene: bpy.types.Scene, lcol: bpy.types.Collection) -> None:
    """Sunlit misty morning outside + rich warm/emerald interior lighting with ZERO glass glare orbs!"""
    set_sky_world(
        scene,
        horizon_col=(0.84, 0.82, 0.74),
        mid_sky_col=(0.34, 0.56, 0.80),
        zenith_col=(0.12, 0.28, 0.54),
        ground_col=(0.08, 0.14, 0.08),
        strength=1.05,
        sun_dir=(0.72, -0.52, 0.36),
        sun_glow_col=(1.00, 0.84, 0.56),
        sun_glow_strength=0.80,
        mist_density=0.00038,
        mist_color=(0.78, 0.86, 0.88),
        mist_anisotropy=0.62,
        mist_center=(0.0, 10.0, 28.0),
        mist_size=(620.0, 620.0, 160.0),
    )
    # Bright crisp exterior sunlight illuminating the canyon, conifers, dome & Wyvern outside the glass!
    add_light(lcol, "Sun_ExtMorning", "SUN", (200, -145, 96), energy=5.8, color=(1.00, 0.86, 0.66), target=(-5, 10, 10), angle_deg=1.1)
    add_light(lcol, "Ext_ConservatoryBio", "POINT", (25.0, 16.5, 15.0), energy=42000.0, color=(0.24, 0.96, 0.68), size=4.0)
    add_light(lcol, "Ext_WyvernFill", "SPOT", (-20.0, 22.0, 19.0), energy=36000.0, color=(0.96, 0.98, 1.00), target=(-32.0, 12.0, 10.8), size=2.0, spot_deg=76.0)

    # Interior Architectural Lighting — STRICTLY `visible_glossy=False` on ALL invisible fill lights
    # so ZERO white rectangular/orb reflections EVER appear on the panoramic canted glass!
    obs = Vector((0.0, 35.0, 14.5))
    add_light(
        lcol, "Int_WarmCeilingFill", "AREA", tuple(obs + Vector((0.0, 0.5, 5.6))), energy=1850.0,
        color=(1.00, 0.84, 0.62), target=tuple(obs + Vector((0.0, -0.5, 0.0))),
        size=14.0, size_y=6.0, visible_glossy=False,
    )
    add_light(
        lcol, "Int_DeskKey", "SPOT", tuple(obs + Vector((-3.2, -0.4, 5.4))), energy=1400.0,
        color=(1.00, 0.88, 0.72), target=tuple(obs + Vector((-3.2, -1.2, 1.1))),
        size=0.9, spot_deg=64.0, visible_glossy=False,
    )
    add_light(
        lcol, "Int_BonsaiSpot", "SPOT", tuple(obs + Vector((4.6, -2.4, 5.6))), energy=1250.0,
        color=(1.00, 0.92, 0.76), target=tuple(obs + Vector((4.6, -3.4, 1.8))),
        size=0.8, spot_deg=56.0, visible_glossy=False,
    )
    # Glowing emerald-teal light pools inside the hero xenobotanical specimen cylinders (visible_glossy=False!)
    for tx, ty in ((6.4, -1.2), (-6.6, -4.4), (8.8, 1.6)):
        add_light(
            lcol, f"Int_BioTank_{tx:.0f}_{ty:.0f}", "POINT", tuple(obs + Vector((tx, ty, 2.5))),
            energy=680.0, color=(0.14, 0.98, 0.68), size=0.85, visible_glossy=False,
        )
    add_light(
        lcol, "Int_HoloPedestalGlow", "POINT", tuple(obs + Vector((0.8, -2.6, 1.8))),
        energy=220.0, color=(0.16, 0.90, 1.00), size=0.55, visible_glossy=False,
    )
    add_light(
        lcol, "Int_LoungeWarm", "POINT", tuple(obs + Vector((-8.2, -2.4, 2.6))),
        energy=480.0, color=(1.00, 0.70, 0.36), size=1.1, visible_glossy=False,
    )


def setup_twilight_mist_lighting(scene: bpy.types.Scene, lcol: bpy.types.Collection) -> None:
    """Magical misty blue-hour twilight: warm amber pavilion, glowing teal dome, cyan hydro reflections!"""
    set_sky_world(
        scene,
        horizon_col=(0.18, 0.24, 0.38),
        mid_sky_col=(0.045, 0.095, 0.205),
        zenith_col=(0.012, 0.028, 0.078),
        ground_col=(0.015, 0.028, 0.032),
        strength=0.68,
        sun_dir=(0.82, 0.25, 0.14),
        sun_glow_col=(0.88, 0.42, 0.28),
        sun_glow_strength=0.62,
        mist_density=0.00072,
        mist_color=(0.30, 0.46, 0.64),
        mist_anisotropy=0.66,
        mist_center=(0.0, 35.0, 34.0),
        mist_size=(680.0, 680.0, 165.0),
    )
    # Cool silver-blue dusk rim light skimming the mountain ridges & brushed-titanium roofs
    add_light(lcol, "Sun_TwilightRim", "SUN", (180, 120, 74), energy=0.95, color=(0.44, 0.66, 1.00), target=(0, 10, 10), angle_deg=3.2)
    add_light(lcol, "Sun_DuskAfterglow", "SUN", (-160, -140, 42), energy=0.45, color=(0.92, 0.56, 0.38), target=(0, 10, 10), angle_deg=5.0)

    # Rich Architectural Practical Pools (Warm Amber Pavilion/Habitat/Bridge + Teal Dome + Cyan Hydro + Pad Floods!)
    add_light(lcol, "TW_PavilionLowerWarm", "AREA", (0.0, 4.8, 10.6), energy=95000.0, color=(1.00, 0.66, 0.28), target=(0.0, -4.0, 4.0), size=20.0, size_y=4.0)
    add_light(lcol, "TW_PavilionUpperWarm", "POINT", (0.0, 6.2, 15.6), energy=65000.0, color=(1.00, 0.70, 0.34), size=4.5)
    add_light(lcol, "TW_PavilionUnderGlow", "POINT", (0.0, 2.0, 6.2), energy=42000.0, color=(1.00, 0.62, 0.24), size=4.0)
    add_light(lcol, "TW_HabitatWarm", "POINT", (-15.5, 27.5, 17.8), energy=54000.0, color=(1.00, 0.66, 0.28), size=3.8)
    add_light(lcol, "TW_BridgeWarmA", "POINT", (-10.5, -10.5, 10.6), energy=14000.0, color=(1.00, 0.68, 0.30), size=2.4)
    add_light(lcol, "TW_BridgeWarmB", "POINT", (-10.5, +1.5, 10.6), energy=16000.0, color=(1.00, 0.68, 0.30), size=2.4)
    # Radiant Emerald-Teal Xenobotany Conservatory Dome spilling lush glow onto misty pines!
    add_light(lcol, "TW_ConservatoryBio", "POINT", (25.0, 16.5, 14.5), energy=125000.0, color=(0.14, 0.96, 0.66), size=4.8)
    # Vivid Hydro-Cyan Micro-Hydro Turbine Dam reflecting brightly in the dark canyon river!
    add_light(lcol, "TW_HydroWeirCyanA", "POINT", (19.5, -1.2, 3.4), energy=88000.0, color=(0.10, 0.88, 1.00), size=3.6)
    add_light(lcol, "TW_HydroWeirCyanB", "POINT", (14.0, -3.5, 2.2), energy=36000.0, color=(0.10, 0.88, 1.00), size=3.2)
    # Dramatic Cliffside Starport Pad `PAD 01` Spotlights & Under-Truss Cyan Glow Framing Wyvern V4.5!
    add_light(lcol, "TW_PadFloodA", "SPOT", (-22.0, 22.0, 17.5), energy=96000.0, color=(0.82, 0.94, 1.00), target=(-32.0, 12.0, 10.5), size=1.8, spot_deg=76.0)
    add_light(lcol, "TW_PadFloodB", "SPOT", (-42.0, 20.0, 17.0), energy=72000.0, color=(1.00, 0.78, 0.48), target=(-32.0, 12.0, 10.2), size=1.6, spot_deg=74.0)
    add_light(lcol, "TW_PadUnderCyan", "POINT", (-32.0, 6.0, 4.5), energy=48000.0, color=(0.12, 0.88, 1.00), size=3.5)
    add_light(lcol, "TW_DepotBayWarm", "POINT", (-34.0, 28.5, 12.0), energy=36000.0, color=(1.00, 0.68, 0.30), size=2.8)
    add_light(lcol, "TW_SpireCrown", "POINT", (15.0, 34.0, 38.0), energy=32000.0, color=(0.18, 0.88, 1.00), size=3.0)


# ===========================================================================
# 7. Render Drivers (4 Dramatic 1600x900 96-Sample Cycles OptiX GPU Shots)
# ===========================================================================
def main() -> None:
    parser = argparse.ArgumentParser(description="Build & Render Arden Temperate Forest Research Outpost v1 on L4 GPU.")
    parser.add_argument("--samples", type=int, default=96)
    parser.add_argument("--only", type=str, default="", help="Comma-separated render IDs (1..4)")
    parser.add_argument("--skip-glb", action="store_true", help="Skip re-exporting 10 module GLBs")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parser.parse_args(argv)
    only_set = {s.strip() for s in args.only.split(",") if s.strip()} if args.only else {"1", "2", "3", "4"}

    t_all = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    print("[preview_arden_outpost_v1] Building Arden Temperate PBR palettes & 10 sculpted modules...", flush=True)
    mats_morning = ard.build_arden_palette("morning")
    mats_interior = ard.build_arden_palette("interior")
    mats_twilight = ard.build_arden_palette("twilight")

    cache, kit_manifest = build_full_asset_caches(
        mats_morning,
        export_dir=None if args.skip_glb else OUT_DIR,
    )
    wyvern = WyvernArdenLoader()
    wyvern.load()

    render_results: dict[str, Any] = {}
    sc = bpy.context.scene

    # --- SHOTS 1 & 2 (Share Golden Morning Outpost Composition!) ---
    if "1" in only_set or "2" in only_set:
        clear_scene_keep_caches(sc)
        t_b = time.time()
        stats_m = compose_arden_outpost(sc, cache, mats_morning, wyvern, twilight=False, for_interior_shot=False)
        lcol = bpy.data.collections.new("ARD_LightsMorning")
        sc.collection.children.link(lcol)
        setup_golden_morning_lighting(sc, lcol)
        build_s = round(time.time() - t_b, 2)

        if "1" in only_set:
            t0 = time.time()
            configure_optix_render(sc, samples=args.samples, width=1600, height=900, exposure=0.06)
            # Cinematic golden-morning wide vista framing golden sky + misty ridges + full outpost + river!
            set_camera(sc, eye=(-52.0, -46.0, 19.8), target=(-1.5, 14.0, 14.5), lens=24.0)
            out1 = os.path.join(OUT_DIR, "ard_1_forest_gorge_outpost_hero.jpg")
            sc.render.filepath = out1
            bpy.ops.render.render(write_still=True)
            rs = round(time.time() - t0, 2)
            print(f"[preview_arden_outpost_v1] [1/4] Saved {out1} in {rs}s (build {build_s}s)", flush=True)
            render_results["ard_1_forest_gorge_outpost_hero.jpg"] = {**stats_m, "build_s": build_s, "render_s": rs}

        if "2" in only_set:
            t0 = time.time()
            configure_optix_render(sc, samples=args.samples, width=1600, height=900, exposure=0.08)
            # Atmospheric human eye-level (z = 8.4 + 1.75 = 10.15m) on the south mossy terrace crossing onto
            # the sweeping titanium & cedar suspension bridge, gazing up at the Pavilion & FULL parked Wyvern V4.5!
            set_camera(sc, eye=(-10.6, -21.2, 10.25), target=(-9.2, 9.8, 12.2), lens=21.0)
            out2 = os.path.join(OUT_DIR, "ard_2_eyelevel_river_bridge_terrace.jpg")
            sc.render.filepath = out2
            bpy.ops.render.render(write_still=True)
            rs = round(time.time() - t0, 2)
            print(f"[preview_arden_outpost_v1] [2/4] Saved {out2} in {rs}s", flush=True)
            render_results["ard_2_eyelevel_river_bridge_terrace.jpg"] = {**stats_m, "build_s": 0.0 if "1" in only_set else build_s, "render_s": rs}

    # --- SHOT 3 (Navigable Cantilevered Bio-Lab & Observatory Interior Framing Real Gorge, Dome & Wyvern!) ---
    if "3" in only_set:
        clear_scene_keep_caches(sc)
        t_b = time.time()
        stats_i = compose_arden_outpost(sc, cache, mats_interior, wyvern, twilight=False, for_interior_shot=True)
        lcol = bpy.data.collections.new("ARD_LightsInterior")
        sc.collection.children.link(lcol)
        setup_biolab_interior_lighting(sc, lcol)
        build_s = round(time.time() - t_b, 2)

        t0 = time.time()
        configure_optix_render(sc, samples=args.samples, width=1600, height=900, exposure=0.14)
        # Eye at z=1.85m inside the 24m x 14m x 7m hall framing bonsai + glowing specimen cylinders +
        # Executive Desk (BIO-05/MET-10/NAV-01) + Conservatory Dome & parked Wyvern V4.5 through clear glass!
        set_camera(sc, eye=(1.6, 41.2, 16.40), target=(-0.8, 26.5, 15.95), lens=18.2)
        out3 = os.path.join(OUT_DIR, "ard_3_biolab_observatory_interior.jpg")
        sc.render.filepath = out3
        bpy.ops.render.render(write_still=True)
        rs = round(time.time() - t0, 2)
        print(f"[preview_arden_outpost_v1] [3/4] Saved {out3} in {rs}s (build {build_s}s)", flush=True)
        render_results["ard_3_biolab_observatory_interior.jpg"] = {**stats_i, "build_s": build_s, "render_s": rs}

    # --- SHOT 4 (Magical Misty Blue-Hour Twilight Wide Outpost Vista!) ---
    if "4" in only_set:
        clear_scene_keep_caches(sc)
        t_b = time.time()
        stats_t = compose_arden_outpost(sc, cache, mats_twilight, wyvern, twilight=True, for_interior_shot=False)
        lcol = bpy.data.collections.new("ARD_LightsTwilight")
        sc.collection.children.link(lcol)
        setup_twilight_mist_lighting(sc, lcol)
        build_s = round(time.time() - t_b, 2)

        t0 = time.time()
        configure_optix_render(sc, samples=args.samples, width=1600, height=900, exposure=0.20)
        set_camera(sc, eye=(-50.0, -44.0, 19.2), target=(-1.2, 14.0, 14.5), lens=24.0)
        out4 = os.path.join(OUT_DIR, "ard_4_twilight_mist_outpost.jpg")
        sc.render.filepath = out4
        bpy.ops.render.render(write_still=True)
        rs = round(time.time() - t0, 2)
        print(f"[preview_arden_outpost_v1] [4/4] Saved {out4} in {rs}s (build {build_s}s)", flush=True)
        render_results["ard_4_twilight_mist_outpost.jpg"] = {**stats_t, "build_s": build_s, "render_s": rs}

    # Update & persist full manifest including render timings & scene stats!
    kit_manifest["samples"] = args.samples
    kit_manifest["wyvern_tris"] = wyvern.total_tris
    kit_manifest["renders"] = render_results
    kit_manifest["total_elapsed_s"] = round(time.time() - t_all, 2)
    mpath = os.path.join(OUT_DIR, "arden_outpost_v1_manifest.json")
    with open(mpath, "w", encoding="utf-8") as fh:
        json.dump(kit_manifest, fh, indent=2)
    print(f"[preview_arden_outpost_v1] ALL DONE in {kit_manifest['total_elapsed_s']}s -> {OUT_DIR}", flush=True)


if __name__ == "__main__":
    main()

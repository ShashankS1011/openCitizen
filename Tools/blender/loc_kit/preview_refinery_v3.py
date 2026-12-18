"""Mega-Refinery, Deep-Core Mine & Heavy Cargo Hub v3 Preview Renderer (`preview_refinery_v3.py`).

Builds & exports all 12 monumental Refinery v3 GLBs (`refinery_v3_kit.py`), loads
all 8 `industrial_heavy` `micro_kit_variants` + complementary `micro_kit` parts +
our real sculpted 171k-tri Wyvern V4.5 (with all 5 deployed landing gear GLBs!),
and renders 5 dramatic 1600x900 96-sample Cycles OptiX GPU showcase shots into
`SourceAssets/generated/loc_kit/refinery_v3/`:

  1. rf3_1_megarefinery_dusk_hero.jpg         — Epic 450m Mega-Refinery & Heavy Cargo Spaceport Vista
  2. rf3_2_cargo_gantry_wyvern_scale.jpg      — Low-Angle Deck Scale: Wyvern V4.5 under 42m Gantry & 150m Stacks
  3. rf3_3_smelter_hall_interior.jpg          — Soaring 18m Navigable Smelter & Cargo Hall + Molten Crucible + Wyvern
  4. rf3_4_refinery_control_bridge.jpg        — Cantilevered Control Bridge (hide_glossy=True) + REF-15/LOG-09 UI
  5. rf3_5_frontier_mining_outpost_small.jpg  — Compact ~70m Frontier Deep-Core Outpost on Arid Canyon Rim

ALWAYS run on live NVIDIA L4 GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_refinery_v3.py \\
      --sync-out SourceAssets/generated/loc_kit/refinery_v3
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import refinery_v3_kit as rf3  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402

OUT_DIR = rf3.RF3_OUT_DIR

# Complementary base `micro_kit` parts used alongside all 8 `industrial_heavy` variants
EXTRA_MK_PARTS: list[str] = [
    "mk_ibeam_column_4m",
    "mk_diag_blast_brace_4m",
    "mk_gusset_node_cluster",
    "mk_catwalk_grate_4m",
    "mk_stair_flight_4m",
    "mk_safety_rail_4m",
    "mk_deck_curb_edge_4m",
    "mk_pipe_bundle_4m",
    "mk_pipe_elbow_manifold",
    "mk_radiator_fin_bank",
    "mk_switchgear_box",
    "mk_cryo_sphere_cluster",
    "mk_conduit_riser_4m",
    "mk_holo_sign_housing",
    "mk_deck_strobe_bollard",
    "mk_taxiway_guide_strip",
    "mk_sensor_mast_tall",
    "mk_pendant_cage_lamp",
    "mk_int_ergo_chair",
    "mk_int_grate_trench_4m",
    "mk_int_pipe_chase_bay",
    "mk_hvac_louver_bay_4m",
]


# ==============================================================================================
# 1. Real Sculpted 171k-Tri Wyvern V4.5 Freighter/Gunship Loader + 5 Deployed Landing Gear GLBs
# ==============================================================================================
class WyvernIndustrialCache:
    """Imports `SourceAssets/generated/ship_v4/ship.glb` + all 5 deployed landing gear GLBs once,
    applies rugged weathered industrial aerospace PBR, and grounds cleanly at Z = 0.0."""

    def __init__(self) -> None:
        self._parts: list[tuple[bpy.types.Mesh, Matrix]] | None = None
        self.tris: int = 0

    def _get_mat(self, slot_name: str) -> bpy.types.Material:
        key = f"RF3_Wyvern_{slot_name}"
        existing = bpy.data.materials.get(key)
        if existing is not None:
            return existing
        s = slot_name.lower().split(".")[0]
        if s == "hull_primary":
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.66, 0.68, 0.70), climate="volcanic", climate_amount=0.05,
                wealth=0.86, wear=0.26, uv_scale=0.65, triplanar=True, rough_bias=-0.06, metallic_override=0.45, bump_strength=0.24,
            )
        if s in ("hull_secondary", "interior_panel"):
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.24, 0.27, 0.31), climate="volcanic", climate_amount=0.05,
                wealth=0.84, wear=0.28, uv_scale=0.72, triplanar=True, rough_bias=-0.04, metallic_override=0.72, bump_strength=0.28,
            )
        if s == "hull_accent":
            return pbr.get_layered_material(
                key, "painted_steel", tint=(0.90, 0.36, 0.06), climate="none", climate_amount=0.0,
                wealth=0.86, wear=0.24, uv_scale=0.80, triplanar=True, rough_bias=-0.04, metallic_override=0.22, bump_strength=0.26,
            )
        if s in ("armor_dark", "hull_trim", "hull_trim_sheet", "decal_dark", "interior_dark", "machinery"):
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.12, 0.14, 0.16), climate="none", climate_amount=0.0,
                wealth=0.84, wear=0.28, uv_scale=0.85, triplanar=True, rough_bias=0.02, metallic_override=0.84, bump_strength=0.30,
            )
        if s == "metal_bare":
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.68, 0.72, 0.76), climate="none", climate_amount=0.0,
                wealth=0.95, wear=0.12, uv_scale=1.10, triplanar=True, rough_bias=-0.22, metallic_override=0.94, bump_strength=0.18,
            )
        if s in ("metal_dark", "floor_grate"):
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.15, 0.16, 0.19), climate="none", climate_amount=0.0,
                wealth=0.85, wear=0.28, uv_scale=1.0, triplanar=True, rough_bias=-0.04, metallic_override=0.88, bump_strength=0.32,
            )
        if s == "glass":
            return rf3._make_visor_glass(key, tint=(0.04, 0.09, 0.13), emit_rgb=(0.98, 0.62, 0.18), emit_str=0.42)
        if s in ("seat_fabric", "rubber"):
            return pbr.get_layered_material(
                key, "canvas_tarp", tint=(0.08, 0.08, 0.09), climate="none", climate_amount=0.0,
                wealth=0.88, wear=0.18, uv_scale=2.2, triplanar=True, rough_bias=0.24, metallic_override=0.0, bump_strength=0.28,
            )
        if s == "hazard":
            return pbr.get_layered_material(
                key, "painted_steel", tint=(0.96, 0.64, 0.06), climate="none", climate_amount=0.0,
                wealth=0.88, wear=0.22, uv_scale=1.0, triplanar=True, rough_bias=0.04, metallic_override=0.16, bump_strength=0.28,
            )
        if s == "engine_glow":
            return pbr.get_emissive_material(key, (0.16, 0.88, 1.00), strength=14.0)
        if s == "light_white":
            return pbr.get_emissive_material(key, (1.00, 0.94, 0.84), strength=12.0)
        if s == "light_red":
            return pbr.get_emissive_material(key, (1.00, 0.14, 0.05), strength=12.0)
        if s == "light_green":
            return pbr.get_emissive_material(key, (0.18, 0.96, 0.36), strength=12.0)
        return pbr.get_layered_material(
            key, "brushed_titanium", tint=(0.36, 0.39, 0.43), climate="none", climate_amount=0.0,
            wealth=0.86, wear=0.24, uv_scale=0.80, triplanar=True, metallic_override=0.72, bump_strength=0.26,
        )

    def _load(self) -> list[tuple[bpy.types.Mesh, Matrix]]:
        if self._parts is not None:
            return self._parts
        ship_dir = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v4")
        primary = os.path.join(ship_dir, "ship.glb")
        if not os.path.isfile(primary):
            print(f"[preview_refinery_v3] WARNING: missing {primary}!", flush=True)
            self._parts = []
            return self._parts

        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=primary)
        imported = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()
        mesh_objs = [o for o in imported if o.type == "MESH" and o.data is not None and len(o.data.vertices) > 0]

        for gname in (
            "part_gear_main_l.glb",
            "part_gear_main_r.glb",
            "part_gear_nose.glb",
            "part_gear_nose_foot.glb",
            "part_gear_nose_brace.glb",
        ):
            gp = os.path.join(ship_dir, gname)
            if os.path.isfile(gp):
                b_g = set(bpy.data.objects)
                bpy.ops.import_scene.gltf(filepath=gp)
                g_objs = [o for o in bpy.data.objects if o not in b_g]
                bpy.context.view_layer.update()
                imported.extend(g_objs)
                mesh_objs.extend([o for o in g_objs if o.type == "MESH" and o.data is not None and len(o.data.vertices) > 0])

        lo_x = lo_y = lo_z = 1e9
        hi_x = hi_y = hi_z = -1e9
        total_tris = 0
        parts: list[tuple[bpy.types.Mesh, Matrix]] = []
        for o in mesh_objs:
            mw = o.matrix_world.copy()
            m = o.data
            for i, mat in enumerate(m.materials):
                if mat is not None:
                    m.materials[i] = self._get_mat(mat.name)
            m.calc_loop_triangles()
            total_tris += len(m.loop_triangles)
            for v in m.vertices:
                wp = mw @ v.co
                lo_x, hi_x = min(lo_x, wp.x), max(hi_x, wp.x)
                lo_y, hi_y = min(lo_y, wp.y), max(hi_y, wp.y)
                lo_z, hi_z = min(lo_z, wp.z), max(hi_z, wp.z)
            m.use_fake_user = True
            for mat in m.materials:
                if mat is not None:
                    mat.use_fake_user = True
            parts.append((m, mw))

        cx, cy = (lo_x + hi_x) * 0.5, (lo_y + hi_y) * 0.5
        shift = Matrix.Translation(Vector((-cx, -cy, -lo_z)))
        self._parts = [(m, shift @ mw) for (m, mw) in parts]
        self.tris = total_tris
        for o in imported:
            if o.name in bpy.data.objects:
                bpy.data.objects.remove(o, do_unlink=True)
        print(
            f"[preview_refinery_v3] Loaded Wyvern V4.5 + 5 Gear GLBs: "
            f"{len(self._parts)} meshes, {total_tris:,d} tris, "
            f"{hi_x - lo_x:.2f}m x {hi_y - lo_y:.2f}m x {hi_z - lo_z:.2f}m",
            flush=True,
        )
        return self._parts

    def place(
        self,
        collection: bpy.types.Collection,
        loc: tuple[float, float, float],
        yaw_deg: float = 0.0,
        scale: float = 1.0,
        tag: str = "WyvernV45",
    ) -> int:
        parts = self._load()
        if not parts:
            return 0
        root_m = (
            Matrix.Translation(Vector(loc))
            @ Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ").to_matrix().to_4x4()
            @ Matrix.Scale(scale, 4)
        )
        for idx, (mesh, local_m) in enumerate(parts):
            obj = bpy.data.objects.new(f"{tag}_{idx:02d}", mesh)
            obj.matrix_world = root_m @ local_m
            collection.objects.link(obj)
        return self.tris


# ==============================================================================================
# 2. Custom `LOG-09` / `REF-15` / `ENG-02` Logistics Desk Variant (for Control Bridge Variety)
# ==============================================================================================
def build_logistics_console_mesh(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """Industrial Heavy Refinery Logistics Desk showing LOG-09 + REF-15 + ENG-02 screens."""
    b = rf3.RefineryBuilder("rf3_logistics_console_ind")
    b.include_part(rf3.mkv.build_console_industrial_heavy)
    for sx, sy, sz, sw, sh, yaw, tile in (
        (-0.68, 0.148, 1.18, 0.62, 0.44, math.radians(-18), "cargo_manifest"),
        ( 0.00, 0.208, 1.20, 0.70, 0.48, 0.0,               "ore_refinery"),
        (+0.68, 0.148, 1.18, 0.62, 0.44, math.radians(+18), "hull_diag"),
    ):
        b.push_xform(Matrix.Translation(Vector((sx, sy, sz))) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(math.radians(-10), 4, "X"))
        b.atlas_quad((0.0, -0.010, 0.0), sw, sh, atlas="ui", region=tile, facing="-Y")
        b.pop_xform()
    return b.finish(mats)


# ==============================================================================================
# 3. Cycles OptiX GPU, Camera, Lights (`hide_glossy`), World & Terrain Environments
# ==============================================================================================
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


def configure_render(
    scene: bpy.types.Scene,
    width: int = 1600,
    height: int = 900,
    samples: int = 96,
    exposure: float = 0.06,
) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.014
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 4.0
    scene.cycles.volume_max_steps = 24
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 24.0) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("RF3Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.12
    cam_data.clip_end = 6000.0
    cam_obj = bpy.data.objects.new("RF3Cam", cam_data)
    cam_obj.location = Vector(eye)
    cam_obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


def add_light(
    collection: bpy.types.Collection,
    name: str,
    ltype: str,
    loc,
    energy: float,
    color=(1.0, 1.0, 1.0),
    rot_deg=(0.0, 0.0, 0.0),
    size: float = 1.0,
    size_y: float | None = None,
    angle_deg: float = 1.6,
    spot_deg: float = 82.0,
    spot_blend: float = 0.50,
    hide_glossy: bool = False,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, type=ltype)
    ldata.energy = energy
    ldata.color = color
    if ltype == "AREA":
        if size_y is not None:
            ldata.shape = "RECTANGLE"
            ldata.size = size
            ldata.size_y = size_y
        else:
            ldata.size = size
    elif ltype == "POINT":
        ldata.shadow_soft_size = size
    elif ltype == "SPOT":
        ldata.shadow_soft_size = size
        ldata.spot_size = math.radians(spot_deg)
        ldata.spot_blend = spot_blend
    elif ltype == "SUN":
        ldata.angle = math.radians(angle_deg)
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = Vector(loc)
    lobj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    if hide_glossy:
        lobj.visible_camera = False
        lobj.visible_glossy = False
        lobj.visible_transmission = False
    collection.objects.link(lobj)
    return lobj


def aim_light(obj: bpy.types.Object, target) -> None:
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def set_atmospheric_world(
    scene: bpy.types.Scene,
    horizon_rgb: tuple[float, float, float],
    zenith_rgb: tuple[float, float, float],
    ground_rgb: tuple[float, float, float],
    strength: float = 0.85,
) -> None:
    world = bpy.data.worlds.new("RF3World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*ground_rgb, 1.0)
    e1 = ramp.color_ramp.elements.new(0.42)
    e1.color = (*horizon_rgb, 1.0)
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = (*zenith_rgb, 1.0)

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.25
    mr.inputs["From Max"].default_value = 0.62
    mr.clamp = True
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_mist_box(
    collection: bpy.types.Collection,
    center=(0.0, 60.0, 32.0),
    size=(1900.0, 1900.0, 320.0),
    color=(0.48, 0.56, 0.64),
    density: float = 0.00032,
    anisotropy: float = 0.58,
) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    mesh = bpy.data.meshes.new("RF3_MistBox")
    bm.to_mesh(mesh)
    bm.free()
    mat = bpy.data.materials.new("RF3_MistMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vs = nt.nodes.new("ShaderNodeVolumeScatter")
    vs.inputs["Color"].default_value = (*color, 1.0)
    vs.inputs["Density"].default_value = density
    vs.inputs["Anisotropy"].default_value = anisotropy
    nt.links.new(vs.outputs["Volume"], out.inputs["Volume"])
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("RF3_MistBox", mesh)
    obj.location = Vector(center)
    obj.scale = Vector(size)
    collection.objects.link(obj)
    return obj


def _add_box_obj(
    col: bpy.types.Collection,
    name: str,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat: bpy.types.Material,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel_w: float = 0.0,
) -> bpy.types.Object:
    """Creates a true-scale (scale=1,1,1) box mesh so triplanar Object-space PBR NEVER stretches!"""
    sx, sy, sz = float(size[0]), float(size[1]), float(size[2])
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)))
    if bevel_w > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel_w, sx * 0.2, sy * 0.2, sz * 0.2),
                        segments=2, affect="EDGES", clamp_overlap=True)
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            co = lp.vert.co
            if az >= ax and az >= ay:
                lp[uv_layer].uv = (co.x * 0.25, co.y * 0.25)
            elif ax >= ay:
                lp[uv_layer].uv = (co.y * 0.25, co.z * 0.25)
            else:
                lp[uv_layer].uv = (co.x * 0.25, co.z * 0.25)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    col.objects.link(obj)
    return obj


def _add_industrial_apron_deck(
    col: bpy.types.Collection,
    name: str,
    center: tuple[float, float, float],
    width: float,
    depth: float,
    mats: dict[str, bpy.types.Material],
) -> None:
    """Unified full-scale industrial asphalt apron with recessed expansion joints & perimeter curb (ZERO bare flat slab!)."""
    cx, cy, cz = center
    _add_box_obj(col, name, (cx, cy, cz - 0.65), (width, depth, 1.30), mats["rf3_asphalt_apron"], bevel_w=0.18)
    # Recessed dark steel expansion joint grid every 32m + subtle industrial lane dividers
    rb = rf3.RefineryBuilder(f"{name}_Seams")
    nx = max(1, int(width // 36.0))
    ny = max(1, int(depth // 36.0))
    for i in range(1, nx):
        x = -width * 0.5 + i * (width / nx)
        rb.box((x, 0.0, 0.015), (0.34, depth - 4.0, 0.03), "mk_steel_dark", bucket="raw")
    for j in range(1, ny):
        y = -depth * 0.5 + j * (depth / ny)
        rb.box((0.0, y, 0.015), (width - 4.0, 0.34, 0.03), "mk_steel_dark", bucket="raw")
    # Heavy chamfered concrete perimeter retaining curb frame
    for sy in (-1.0, 1.0):
        rb.chamfer_box((0.0, sy * (depth * 0.5 - 0.8), 0.25), (width, 1.6, 0.55), cut=0.15, mat="rf3_concrete_monolith", bucket="struct")
    for sx in (-1.0, 1.0):
        rb.chamfer_box((sx * (width * 0.5 - 0.8), 0.0, 0.25), (1.6, depth, 0.55), cut=0.15, mat="rf3_concrete_monolith", bucket="struct")
    sobj = bpy.data.objects.new(f"{name}_Seams", rb.finish(mats))
    sobj.location = Vector((cx, cy, cz))
    col.objects.link(sobj)


def _add_pad_pier_bastion(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    height: float,
    yaw_deg: float,
    mats: dict[str, bpy.types.Material],
) -> None:
    """Hand-crafted battered octagonal concrete pier bastion + steel access collar under an elevated 36m pad."""
    rb = rf3.RefineryBuilder(name)
    p0 = rf3._chamfer_rect(14.6, 14.6, 4.6)
    p1 = rf3._chamfer_rect(13.0, 13.0, 4.2)
    rb.tapered_prism(p0, p1, -height, -1.2, mat="rf3_concrete_monolith", bucket="mega")
    rb.tapered_prism(p1, p1, -1.2, 0.0, mat="rf3_gunmetal_plate", bucket="monolith")
    for ang in (0.0, 90.0, 180.0, 270.0):
        rb.push_xform(Matrix.Rotation(math.radians(ang), 4, "Z"))
        rb.beam((0.0, -14.8, -height), (0.0, -13.2, -0.4), 2.0, 1.8, "rf3_steel_weathered", bucket="struct")
        rb.pop_xform()
    obj = bpy.data.objects.new(name, rb.finish(mats))
    obj.location = Vector(loc)
    obj.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    col.objects.link(obj)


def _make_industrial_basin_terrain_mat(arid: bool = False) -> bpy.types.Material:
    name = "RF3_Terrain_AridCanyon" if arid else "RF3_Terrain_BasaltBasin"
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    if arid:
        # Craggy layered red-ochre Martian/Arrakis sandstone strata w/ deep iron-oxide crevices (ZERO smooth sand!)
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.88

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

        n_macro = nt.nodes.new("ShaderNodeTexNoise")
        n_macro.inputs["Scale"].default_value = 0.025
        n_macro.inputs["Detail"].default_value = 10.0
        n_macro.inputs["Roughness"].default_value = 0.72
        nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

        n_crag = nt.nodes.new("ShaderNodeTexNoise")
        n_crag.inputs["Scale"].default_value = 0.14
        n_crag.inputs["Detail"].default_value = 12.0
        n_crag.inputs["Roughness"].default_value = 0.78
        nt.links.new(geom.outputs["Position"], n_crag.inputs["Vector"])

        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "Z"
        wave.inputs["Scale"].default_value = 0.22
        wave.inputs["Distortion"].default_value = 5.5
        wave.inputs["Detail"].default_value = 7.0
        nt.links.new(geom.outputs["Position"], wave.inputs["Vector"])

        # Deep terracotta-iron cliff strata contrasting with dusty ochre ledges
        strata_mix = nt.nodes.new("ShaderNodeMix")
        strata_mix.data_type = "RGBA"
        strata_mix.inputs[6].default_value = (0.10, 0.042, 0.024, 1.0)
        strata_mix.inputs[7].default_value = (0.34, 0.155, 0.075, 1.0)
        nt.links.new(wave.outputs["Fac"], strata_mix.inputs[0])

        crag_mix = nt.nodes.new("ShaderNodeMix")
        crag_mix.data_type = "RGBA"
        crag_mix.blend_type = "MULTIPLY"
        crag_mix.inputs[0].default_value = 0.55
        nt.links.new(strata_mix.outputs[2], crag_mix.inputs[6])
        nt.links.new(n_crag.outputs["Color"], crag_mix.inputs[7])

        dust_mr = nt.nodes.new("ShaderNodeMapRange")
        dust_mr.inputs["From Min"].default_value = 0.72
        dust_mr.inputs["From Max"].default_value = 0.94
        dust_mr.clamp = True
        nt.links.new(sep_n.outputs["Z"], dust_mr.inputs["Value"])

        col_mix = nt.nodes.new("ShaderNodeMix")
        col_mix.data_type = "RGBA"
        col_mix.inputs[7].default_value = (0.42, 0.24, 0.13, 1.0)
        nt.links.new(dust_mr.outputs["Result"], col_mix.inputs[0])
        nt.links.new(crag_mix.outputs[2], col_mix.inputs[6])
        nt.links.new(col_mix.outputs[2], bsdf.inputs["Base Color"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 1.0
        bump.inputs["Distance"].default_value = 2.4
        nt.links.new(n_crag.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat

    # Dark volcanic charcoal basalt-shale industrial quarry rock (ZERO pale tan!)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.04
    bsdf.inputs["Roughness"].default_value = 0.84

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.016
    n_macro.inputs["Detail"].default_value = 9.0
    n_macro.inputs["Roughness"].default_value = 0.70
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 0.085
    n_fine.inputs["Detail"].default_value = 11.0
    n_fine.inputs["Roughness"].default_value = 0.74
    nt.links.new(geom.outputs["Position"], n_fine.inputs["Vector"])

    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    col_mix.inputs[6].default_value = (0.022, 0.024, 0.028, 1.0)
    col_mix.inputs[7].default_value = (0.072, 0.068, 0.066, 1.0)
    nt.links.new(n_fine.outputs["Fac"], col_mix.inputs[0])
    nt.links.new(col_mix.outputs[2], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 1.0
    bump.inputs["Distance"].default_value = 2.6
    nt.links.new(n_fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_refinery_basin_terrain(col: bpy.types.Collection) -> None:
    """Sculpted dark basalt strip-mine basin & distant low terraced ridges so 150m towers soar into sky!"""
    nx, ny = 180, 180
    xs = np.linspace(-1100.0, 1100.0, nx)
    ys = np.linspace(-820.0, 1280.0, ny)
    xx, yy = np.meshgrid(xs, ys)

    h = np.zeros_like(xx)
    for freq, amp, ph in ((0.0042, 1.0, 0.4), (0.0095, 0.54, 1.9), (0.021, 0.30, 3.4), (0.044, 0.16, 5.1)):
        n1 = np.sin(xx * freq + ph) * np.cos(yy * freq * 1.14 - ph * 0.7)
        n2 = np.cos((xx * 0.72 + yy * 0.68) * freq * 1.24 + ph) * np.sin((xx * 0.60 - yy * 0.80) * freq * 0.96)
        ridge = np.clip(1.0 - np.abs(n1 * 0.55 + n2 * 0.45), 0.0, 1.0) ** 2.1
        h += amp * ridge

    # Keep distant ridge height dramatic (~90-125m) & pushed further back so 150m cracking towers pierce the sky!
    rear_ridge = np.clip((yy - 340.0) / 580.0, 0.0, 1.0) ** 1.3
    flank_ridge = np.clip((np.abs(xx) - 300.0) / 500.0, 0.0, 1.0) ** 1.35
    valley_clear = np.clip((yy + 160.0) / 360.0, 0.0, 1.0)
    m_mask = np.clip(np.maximum(rear_ridge, flank_ridge * valley_clear * 0.72), 0.0, 1.0)
    terraced = np.floor(h * 7.0) / 7.0 * 0.40 + h * 0.60
    zz = -1.6 + m_mask * (118.0 * terraced + 18.0) + (1.0 - m_mask) * (h * 4.2 - 1.4)
    apron_flat = np.exp(-((xx / 182.0) ** 6)) * np.exp(-(((yy - 12.0) / 146.0) ** 6))
    zz = zz * (1.0 - apron_flat) + (-0.85) * apron_flat

    bm = bmesh.new()
    verts = [[bm.verts.new((float(xx[j, i]), float(yy[j, i]), float(zz[j, i]))) for i in range(nx)] for j in range(ny)]
    for j in range(ny - 1):
        for i in range(nx - 1):
            bm.faces.new([verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]])
    mesh = bpy.data.meshes.new("RF3_BasaltTerrain")
    bm.to_mesh(mesh)
    bm.free()
    mesh.shade_smooth()
    mesh.materials.append(_make_industrial_basin_terrain_mat(arid=False))
    col.objects.link(bpy.data.objects.new("RF3_BasaltTerrain", mesh))


def build_arid_canyon_rim_terrain(col: bpy.types.Collection) -> None:
    """Craggy arid red-ochre canyon rim plateau dropping sharply into a desert gorge w/ open sunset sky!"""
    nx, ny = 180, 180
    xs = np.linspace(-820.0, 820.0, nx)
    ys = np.linspace(-540.0, 1060.0, ny)
    xx, yy = np.meshgrid(xs, ys)

    h = np.zeros_like(xx)
    for freq, amp, ph in ((0.0052, 1.0, 0.7), (0.012, 0.56, 2.2), (0.026, 0.32, 3.8), (0.058, 0.16, 5.4), (0.11, 0.08, 7.1)):
        n1 = np.sin(xx * freq + ph) * np.cos(yy * freq * 1.15 - ph * 0.6)
        n2 = np.cos((xx * 0.70 + yy * 0.71) * freq * 1.28 + ph) * np.sin((xx * 0.63 - yy * 0.77) * freq * 0.92)
        h += amp * (np.clip(1.0 - np.abs(n1 * 0.54 + n2 * 0.46), 0.0, 1.0) ** 2.15)

    # Terraced red-rock canyon buttes set well back so 38%+ dramatic twilight sky opens above the 28m bore mast!
    mesa_h = np.clip(h * 1.05, 0.0, 0.78)
    mesa_h = np.floor(mesa_h * 7.0) / 7.0 * 0.42 + mesa_h * 0.58

    plat_mask = np.exp(-(((xx - 2.0) / 38.0) ** 4)) * np.exp(-(((yy - 14.0) / 34.0) ** 4))
    rear_mesas = np.clip((yy - 320.0) / 480.0, 0.0, 1.0) ** 1.35
    flank_mesas = np.clip((np.abs(xx) - 240.0) / 400.0, 0.0, 1.0) ** 1.40
    canyon_drop = np.clip((-yy - 4.0) / 42.0, 0.0, 1.0)
    mid_gorge = np.exp(-(((yy - 140.0) / 110.0) ** 2))
    zz = -20.0 - 44.0 * canyon_drop - 16.0 * mid_gorge + np.maximum(rear_mesas, flank_mesas * 0.65) * (92.0 * mesa_h + 26.0)
    # Sharp rocky crags across the canyon slope!
    zz += (h - 0.45) * 14.0 * (1.0 - plat_mask)
    zz = zz * (1.0 - plat_mask) + (-0.30 + 0.55 * (h - 0.5)) * plat_mask

    bm = bmesh.new()
    verts = [[bm.verts.new((float(xx[j, i]), float(yy[j, i]), float(zz[j, i]))) for i in range(nx)] for j in range(ny)]
    for j in range(ny - 1):
        for i in range(nx - 1):
            bm.faces.new([verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]])
    mesh = bpy.data.meshes.new("RF3_AridCanyonRim")
    bm.to_mesh(mesh)
    bm.free()
    # Smooth shading lets our high-detail Cycles strata & crag bump shader read naturally without grid facets!
    mesh.shade_smooth()
    mesh.materials.append(_make_industrial_basin_terrain_mat(arid=True))
    col.objects.link(bpy.data.objects.new("RF3_AridCanyonRim", mesh))


# ==============================================================================================
# 4. SHOT 1: Epic 450m Mega-Refinery & Heavy Cargo Spaceport (`rf3_1_megarefinery_dusk_hero.jpg`)
# ==============================================================================================
def render_1_megarefinery_hero(cache, palettes, wyverns, samples: int) -> dict[str, Any]:
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_caches(sc)
    col = bpy.data.collections.new("MegaRefineryHero")
    sc.collection.children.link(col)
    mats = palettes["megarefinery"]
    asm = mk.MicroAssembler(cache, collection=col, mat_overrides=mats)

    build_refinery_basin_terrain(col)

    # Expansive heavy dark asphalt & brutalist concrete spaceport apron grounding the entire 450m complex!
    _add_industrial_apron_deck(col, "MainApronSlab", (0.0, 12.0, 0.0), 360.0, 290.0, mats)
    # Raised central refinery processing terrace (+1.2m) behind cargo lanes w/ beveled retaining wall!
    _add_box_obj(col, "RefineryTerrace", (0.0, 92.0, 0.25), (320.0, 150.0, 2.2), mats["rf3_concrete_monolith"], bevel_w=0.35)
    # Subtle glowing molten slag drainage channel cutting diagonally across the processing zone!
    _add_box_obj(col, "SlagCanal", (-82.0, 44.0, 0.06), (6.4, 92.0, 0.16), mats["rf3_molten_core"], rot_deg=(0.0, 0.0, 14.0))

    # 1. TWIN COLOSSAL 150M FLARING HYDRO-CRACKING MONOLITHS dominating the dusky skyline!
    asm.stamp("rf3_cracker_monolith_150m", loc=(-56.0, 124.0, 1.2), rot_deg=(0.0, 0.0, 14.0))
    asm.stamp("rf3_cracker_monolith_150m", loc=(+44.0, 138.0, 1.2), rot_deg=(0.0, 0.0, -18.0), scale=1.06)

    # 2. MASSIVE 96M SMELTER BASTION anchoring center-right industrial heart!
    asm.stamp("rf3_smelter_bastion_96m", loc=(+16.0, 52.0, 1.2), rot_deg=(0.0, 0.0, -6.0))

    # 3. DEEP-CORE 56M PLASMA-BORE HEADFRAME straddling the glowing western mining shaft!
    asm.stamp("rf3_plasma_bore_headframe_56m", loc=(-128.0, 42.0, 0.0), rot_deg=(0.0, 0.0, 22.0))

    # 4. SWEEPING ELEVATED 48M ORE-CONVEYOR VIADUCTS ON CONCRETE Y-PIERS linking quarry -> smelter -> crackers!
    asm.stamp("rf3_ore_conveyor_viaduct_48m", loc=(-88.0, 44.0, 0.0), rot_deg=(0.0, 0.0, 4.0))
    asm.stamp("rf3_ore_conveyor_viaduct_48m", loc=(-41.0, 47.0, 0.0), rot_deg=(0.0, 0.0, 4.0))
    asm.stamp("rf3_ore_conveyor_viaduct_48m", loc=(-20.0, 96.0, 1.2), rot_deg=(0.0, 0.0, 74.0))
    asm.stamp("rf3_ore_conveyor_viaduct_48m", loc=(+72.0, 92.0, 1.2), rot_deg=(0.0, 0.0, -56.0))

    # 5. CRYO-TANK MONOLITH BATTERIES & ORE HOPPER SILOS!
    asm.stamp("rf3_cryo_tank_monolith_32m", loc=(+116.0, 74.0, 1.2), rot_deg=(0.0, 0.0, -14.0))
    asm.stamp("rf3_cryo_tank_monolith_32m", loc=(+118.0, 26.0, 0.0), rot_deg=(0.0, 0.0, -14.0))
    asm.stamp("rf3_ore_hopper_silo_24m", loc=(-106.0, -4.0, 0.0), rot_deg=(0.0, 0.0, 12.0))
    asm.stamp("rf3_ore_hopper_silo_24m", loc=(-76.0, -8.0, 0.0), rot_deg=(0.0, 0.0, 12.0))
    asm.stamp("rf3_ore_hopper_silo_24m", loc=(+88.0, 8.0, 0.0), rot_deg=(0.0, 0.0, -12.0))

    # 6. HEAVY INTERMODAL CARGO SPACEPORT: 3 Towering 42m Straddle Cranes + Container Yards!
    for cx, cy, cyaw in ((-48.0, -46.0, 0.0), (+14.0, -42.0, 0.0), (+78.0, -50.0, -6.0)):
        asm.stamp("rf3_straddle_gantry_crane_42m", loc=(cx, cy, 0.0), rot_deg=(0.0, 0.0, cyaw))
    for kx, ky, kyaw in (
        (-52.0, -46.0, 0.0), (-44.0, -24.0, 2.0),
        (+12.0, -42.0, 0.0), (+16.0, -20.0, -2.0),
        (+76.0, -50.0, -6.0), (+78.0, -26.0, -6.0),
        (-18.0, -16.0, 90.0), (+46.0, -14.0, 90.0),
    ):
        asm.stamp("rf3_container_stack_block_16m", loc=(kx, ky, 0.0), rot_deg=(0.0, 0.0, kyaw))

    # 7. THREE HEAVY-LIFT 36M CANTILEVERED OCTAGONAL CARGO PAD APRONS (ZERO 'H'!) + 3 WYVERN V4.5s!
    pad_specs = [
        (-98.0, -78.0, 3.8, -18.0, -112.0, "Wyvern_PadWest"),
        (-10.0, -96.0, 3.8,   0.0, -140.0, "Wyvern_PadCenter"),
        (+94.0, -86.0, 3.8, +16.0, -162.0, "Wyvern_PadEast"),
    ]
    w_tris = 0
    for px, py, pz, pyaw, wyaw, wtag in pad_specs:
        # Hand-crafted battered octagonal concrete pier bastion grounding each elevated 36m pad!
        _add_pad_pier_bastion(col, f"PadPier_{wtag}", (px, py, pz), height=pz + 2.4, yaw_deg=pyaw, mats=mats)
        asm.stamp("rf3_cargo_pad_apron_36m", loc=(px, py, pz), rot_deg=(0.0, 0.0, pyaw))
        w_tris += wyverns.place(col, (px, py, pz + 0.02), yaw_deg=wyaw, scale=1.0, tag=wtag)
        # Concentrated `industrial_heavy` apron towers & floodlights flanking each pad!
        asm.stamp("mk_comms_dish_assembly__industrial_heavy", loc=(px + 17.5, py + 14.5, 0.0), rot_deg=(0.0, 0.0, pyaw - 25.0), scale=2.2)
        asm.stamp("mk_floodlight_bank__industrial_heavy", loc=(px - 17.0, py + 15.0, 0.0), rot_deg=(0.0, 0.0, pyaw + 28.0), scale=2.4)
        asm.stamp("mk_deck_strobe_bollard", loc=(px - 16.0, py - 16.0, pz), scale=1.5)
        asm.stamp("mk_deck_strobe_bollard", loc=(px + 16.0, py - 16.0, pz), scale=1.5)

    # Extra `industrial_heavy` perimeter telemetry towers & pipe-carrier truss runs along cargo spine
    for tx in (-72.0, -32.0, +46.0):
        asm.stamp("mk_warren_truss_4m__industrial_heavy", loc=(tx, -68.0, 1.8), scale=(2.8, 1.6, 1.8))
    asm.stamp("mk_comms_dish_assembly__industrial_heavy", loc=(-26.0, 24.0, 1.2), scale=2.8)

    # Dramatic dusky overcast industrial twilight lighting + blazing molten flare & smelter glow!
    lcol = bpy.data.collections.new("HeroLights")
    sc.collection.children.link(lcol)
    set_atmospheric_world(
        sc,
        horizon_rgb=(0.24, 0.22, 0.24),
        zenith_rgb=(0.015, 0.028, 0.056),
        ground_rgb=(0.03, 0.03, 0.035),
        strength=0.66,
    )
    sun = add_light(lcol, "Sun_DuskRaking", "SUN", (-280, -160, 88), energy=4.4, color=(1.00, 0.68, 0.36), angle_deg=1.4)
    aim_light(sun, (10.0, 40.0, 24.0))
    fill = add_light(lcol, "Sun_CoolOvercast", "SUN", (260, -120, 160), energy=1.05, color=(0.44, 0.68, 0.96), angle_deg=8.0)
    aim_light(fill, (-20.0, 30.0, 10.0))

    # Intense molten-amber flare lights atop both 150m Hydro-Cracking Monoliths!
    add_light(lcol, "FlareLight_W", "POINT", (-56.0, 124.0, 158.0), energy=1100000.0, color=(1.00, 0.40, 0.05), size=14.0)
    add_light(lcol, "FlareLight_E", "POINT", (+44.0, 138.0, 166.0), energy=1250000.0, color=(1.00, 0.40, 0.05), size=15.0)
    # Focused molten smelter louver & quarry plasma-bore practical glow (rich orange-red, NEVER blown white!)
    add_light(lcol, "SmelterGlow", "AREA", (+16.0, 18.0, 22.0), energy=165000.0, color=(1.00, 0.34, 0.04), rot_deg=(75, 0, -6), size=54.0, size_y=12.0, hide_glossy=True)
    add_light(lcol, "BorePitGlow", "POINT", (-128.0, 42.0, 10.0), energy=320000.0, color=(1.00, 0.42, 0.06), size=10.0)
    # Crisp industrial work-light pools over the 3 cargo pads & straddle cranes!
    for px, py in ((-98.0, -78.0), (-10.0, -96.0), (+94.0, -86.0)):
        add_light(lcol, f"PadKey_{px}", "POINT", (px, py, 22.0), energy=145000.0, color=(1.00, 0.84, 0.58), size=10.0)
    for cx, cy in ((-48.0, -46.0), (+14.0, -42.0), (+78.0, -50.0)):
        add_light(lcol, f"CranePool_{cx}", "POINT", (cx, cy, 30.0), energy=110000.0, color=(0.76, 0.88, 1.00), size=12.0)

    add_mist_box(lcol, center=(0.0, 75.0, 46.0), size=(2000.0, 2000.0, 340.0), color=(0.34, 0.40, 0.48), density=0.00032, anisotropy=0.62)

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.20)
    set_camera(sc, eye=(-178.0, -224.0, 64.0), target=(8.0, 44.0, 42.0), lens=25.0)
    out = os.path.join(OUT_DIR, "rf3_1_megarefinery_dusk_hero.jpg")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)

    st = asm.stats()
    st["wyvern_tris"] = w_tris
    st["elapsed_s"] = round(time.time() - t0, 2)
    print(f"[preview_refinery_v3] [1/5] Saved {out} in {st['elapsed_s']}s | {st}", flush=True)
    return st


# ==============================================================================================
# 5. SHOT 2: Low-Angle Human/Ship Scale under 42m Crane & 150m Monoliths (`rf3_2_cargo_gantry_wyvern_scale.jpg`)
# ==============================================================================================
def render_2_cargo_gantry_scale(cache, palettes, wyverns, samples: int) -> dict[str, Any]:
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_caches(sc)
    col = bpy.data.collections.new("CargoGantryScale")
    sc.collection.children.link(col)
    mats = palettes["megarefinery"]
    asm = mk.MicroAssembler(cache, collection=col, mat_overrides=mats)

    build_refinery_basin_terrain(col)
    # Expansive dark heavy industrial cargo yard apron w/ recessed expansion seams
    _add_industrial_apron_deck(col, "YardApron", (10.0, 75.0, 0.0), 340.0, 320.0, mats)

    # 1. Foreground Hero 36m Cargo Pad Apron (flush on raised industrial quay Z = 0.0m) + Real Sculpted Wyvern V4.5!
    asm.stamp("rf3_cargo_pad_apron_36m", loc=(-2.0, 2.0, 0.0), rot_deg=(0.0, 0.0, 0.0))
    w_tris = wyverns.place(col, (-1.8, 2.2, 0.02), yaw_deg=-126.0, scale=1.0, tag="Wyvern_HeroCargo")

    # 2. Towering 42m Intermodal Straddle Gantry Crane straddling the foreground/midground cargo lane!
    asm.stamp("rf3_straddle_gantry_crane_42m", loc=(+16.0, 20.0, 0.0), rot_deg=(0.0, 0.0, -16.0))
    asm.stamp("rf3_straddle_gantry_crane_42m", loc=(+46.0, 56.0, 0.0), rot_deg=(0.0, 0.0, -16.0))

    # Crisp Multi-Tier Container Stack Blocks lined up cleanly under the straddle crane!
    asm.stamp("rf3_container_stack_block_16m", loc=(+22.0, 15.0, 0.0), rot_deg=(0.0, 0.0, -16.0))
    asm.stamp("rf3_container_stack_block_16m", loc=(+28.0, 34.0, 0.0), rot_deg=(0.0, 0.0, -16.0))
    asm.stamp("rf3_container_stack_block_16m", loc=(-24.0, 28.0, 0.0), rot_deg=(0.0, 0.0, 82.0))

    # 3. Concentrated Foreground `industrial_heavy` Micro-Kit Framing (Left Dock Wall, Pipe-Carrier Trusses & Floods!)
    for ty in (-12.0, -4.0, 4.0, 12.0):
        asm.stamp("mk_ibeam_column_4m", loc=(-19.2, ty, 0.0), scale=(1.4, 1.4, 2.5))
        asm.stamp("mk_armor_panel_4m__industrial_heavy", loc=(-19.8, ty, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=1.25)
        asm.stamp("mk_warren_truss_4m__industrial_heavy", loc=(-16.5, ty, 9.6), scale=(1.6, 1.25, 1.35))
    asm.stamp("mk_int_bulkhead_frame__industrial_heavy", loc=(-19.5, -8.0, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=1.18)
    asm.stamp("mk_maint_balcony_4m__industrial_heavy", loc=(-18.8, 0.0, 4.4), rot_deg=(0.0, 0.0, 90.0), scale=1.18)
    asm.stamp("mk_floodlight_bank__industrial_heavy", loc=(-16.2, -11.0, 8.8), rot_deg=(0.0, 180.0, 38.0), scale=1.35)
    asm.stamp("mk_comms_dish_assembly__industrial_heavy", loc=(-19.2, 8.0, 10.6), rot_deg=(0.0, 0.0, -35.0), scale=1.45)
    for by in (-12.0, -4.0, 4.0, 12.0):
        asm.stamp("mk_deck_strobe_bollard", loc=(-14.6, by, 0.0), scale=1.15)
    asm.stamp("mk_int_grate_trench_4m", loc=(-8.5, -9.5, 0.03), rot_deg=(0.0, 0.0, 90.0), scale=1.35)
    asm.stamp("mk_pipe_bundle_4m", loc=(-17.2, -2.0, 1.15), rot_deg=(0.0, 0.0, 90.0), scale=1.35)

    # 4. Towering Background Mega-Refinery Skyline rising through atmospheric industrial mist!
    asm.stamp("rf3_ore_conveyor_viaduct_48m", loc=(-10.0, 84.0, 0.0), rot_deg=(0.0, 0.0, 6.0))
    asm.stamp("rf3_ore_conveyor_viaduct_48m", loc=(+38.0, 89.0, 0.0), rot_deg=(0.0, 0.0, 6.0))
    asm.stamp("rf3_ore_hopper_silo_24m", loc=(-36.0, 74.0, 0.0), rot_deg=(0.0, 0.0, 18.0))
    asm.stamp("rf3_smelter_bastion_96m", loc=(+66.0, 134.0, 0.0), rot_deg=(0.0, 0.0, -18.0))
    asm.stamp("rf3_cracker_monolith_150m", loc=(-26.0, 168.0, 0.0), rot_deg=(0.0, 0.0, 12.0))
    asm.stamp("rf3_cracker_monolith_150m", loc=(+32.0, 198.0, 0.0), rot_deg=(0.0, 0.0, -22.0), scale=1.08)

    # Moody dusk key sun + overhead crane sodium floods + Wyvern sculptural rim + distant flare glow!
    lcol = bpy.data.collections.new("ScaleLights")
    sc.collection.children.link(lcol)
    set_atmospheric_world(
        sc,
        horizon_rgb=(0.24, 0.24, 0.28),
        zenith_rgb=(0.020, 0.038, 0.072),
        ground_rgb=(0.04, 0.04, 0.045),
        strength=0.72,
    )
    sun = add_light(lcol, "ScaleSun", "SUN", (-180, -120, 68), energy=4.2, color=(1.00, 0.70, 0.42), angle_deg=1.5)
    aim_light(sun, (12.0, 20.0, 12.0))
    fill = add_light(lcol, "ScaleCoolFill", "SUN", (160, -80, 120), energy=0.95, color=(0.44, 0.68, 0.96), angle_deg=7.5)
    aim_light(fill, (-4.0, 10.0, 4.0))

    # Crisp sculptural key & warm sodium deck floods illuminating Wyvern V4.5, deployed gear & crane!
    wk = add_light(lcol, "WyvernDeckKey", "AREA", (-11.0, -12.0, 7.2), energy=8800.0, color=(0.94, 0.96, 1.00), size=6.0, size_y=3.5)
    aim_light(wk, (-1.8, 2.2, 2.4))
    add_light(lcol, "CraneSodiumPool", "AREA", (+14.0, 18.0, 30.0), energy=42000.0, color=(1.00, 0.74, 0.36), size=12.0, size_y=8.0)
    add_light(lcol, "LeftGantryAmber", "POINT", (-14.5, -2.0, 6.8), energy=3200.0, color=(1.00, 0.58, 0.20), size=1.8)
    add_light(lcol, "BgFlareW", "POINT", (-26.0, 168.0, 156.0), energy=1200000.0, color=(1.00, 0.42, 0.06), size=14.0)
    add_light(lcol, "BgFlareE", "POINT", (+32.0, 198.0, 166.0), energy=1200000.0, color=(1.00, 0.42, 0.06), size=15.0)
    add_light(lcol, "BgSmelterGlow", "POINT", (+52.0, 108.0, 26.0), energy=260000.0, color=(1.00, 0.36, 0.04), size=14.0)
    add_mist_box(lcol, center=(12.0, 105.0, 46.0), size=(1200.0, 1200.0, 300.0), color=(0.36, 0.44, 0.54), density=0.00034, anisotropy=0.60)

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.16)
    set_camera(sc, eye=(-14.8, -20.5, 3.35), target=(7.5, 36.0, 14.2), lens=21.0)
    out = os.path.join(OUT_DIR, "rf3_2_cargo_gantry_wyvern_scale.jpg")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)

    st = asm.stats()
    st["wyvern_tris"] = w_tris
    st["elapsed_s"] = round(time.time() - t0, 2)
    print(f"[preview_refinery_v3] [2/5] Saved {out} in {st['elapsed_s']}s | {st}", flush=True)
    return st


# ==============================================================================================
# 6. SHOT 3: Soaring 18m Navigable Smelter & Cargo Hall Interior (`rf3_3_smelter_hall_interior.jpg`)
# ==============================================================================================
def render_3_smelter_hall_interior(cache, palettes, wyverns, samples: int) -> dict[str, Any]:
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_caches(sc)
    col = bpy.data.collections.new("SmelterHallInterior")
    sc.collection.children.link(col)
    imats = palettes["interior"]
    emats = palettes["megarefinery"]
    asm = mk.MicroAssembler(cache, collection=col, mat_overrides=imats)
    easm = mk.MicroAssembler(cache, collection=col, mat_overrides=emats)

    # 1. Hero 40m x 24m x 18m Navigable Mega-Smelter & Cargo Loading Hall Shell!
    asm.stamp("rf3_smelter_hall_interior_40m", loc=(0.0, 0.0, 0.0))

    # 2. Concentrated `industrial_heavy` Interior Dressing: Pipe-Manifold Walls, Valve Decks, Control Desk & Cargo!
    for sx in (-1.0, 1.0):
        wrot = 90.0 if sx < 0 else -90.0
        asm.stamp("mk_armor_panel_4m__industrial_heavy", loc=(sx * 11.55, -7.2, 0.0), rot_deg=(0.0, 0.0, wrot), scale=1.15)
        asm.stamp("mk_armor_panel_4m__industrial_heavy", loc=(sx * 11.55, +7.2, 0.0), rot_deg=(0.0, 0.0, wrot), scale=1.15)
        asm.stamp("mk_maint_balcony_4m__industrial_heavy", loc=(sx * 11.4, 0.0, 5.2), rot_deg=(0.0, 0.0, wrot), scale=1.08)
        asm.stamp("mk_floodlight_bank__industrial_heavy", loc=(sx * 9.8, 14.4, 5.3), rot_deg=(0.0, 0.0, wrot), scale=1.05)
    asm.stamp("mk_int_bulkhead_frame__industrial_heavy", loc=(+11.55, 0.0, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=1.12)
    asm.stamp("mk_int_tactical_console__industrial_heavy", loc=(-6.9, -6.2, 0.0), rot_deg=(0.0, 0.0, -42.0), scale=1.02)
    asm.stamp("mk_int_ergo_chair", loc=(-6.15, -7.05, 0.0), rot_deg=(0.0, 0.0, 142.0), scale=1.02)
    # Right-side logistics cargo staging crates & industrial switchgear/pipe bays
    asm.stamp("rf3_container_stack_block_16m", loc=(7.2, 4.5, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=0.46)
    asm.stamp("mk_switchgear_box", loc=(-9.4, -1.8, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=1.18)
    asm.stamp("mk_int_pipe_chase_bay", loc=(+11.1, -4.5, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=1.15)
    asm.stamp("mk_int_pipe_chase_bay", loc=(-11.1, 4.5, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=1.15)
    # Overhead `industrial_heavy` Pipe-Carrier Trusses & caged pendant lamps beneath catwalks & ceiling!
    for py in (-10.8, -3.6, 3.6, 10.8):
        asm.stamp("mk_warren_truss_4m__industrial_heavy", loc=(-9.5, py, 12.2), rot_deg=(0.0, 0.0, 90.0), scale=(1.55, 1.0, 1.05))
        asm.stamp("mk_warren_truss_4m__industrial_heavy", loc=(+9.5, py, 12.2), rot_deg=(0.0, 0.0, 90.0), scale=(1.55, 1.0, 1.05))
        asm.stamp("mk_pendant_cage_lamp", loc=(-5.8, py, 15.6), scale=1.35)
        asm.stamp("mk_pendant_cage_lamp", loc=(+5.8, py, 15.6), scale=1.35)
    # Elevated catwalk operations desk on right gallery (Z = 5.22m)
    asm.stamp("rf3_logistics_console_ind", loc=(9.4, 2.0, 5.22), rot_deg=(0.0, 0.0, 90.0), scale=0.82)
    asm.stamp("mk_floodlight_bank__industrial_heavy", loc=(-9.4, -7.2, 5.22), rot_deg=(0.0, 0.0, 72.0), scale=1.05)
    asm.stamp("mk_holo_sign_housing", loc=(-10.6, 10.2, 7.6), rot_deg=(0.0, 0.0, 90.0), scale=1.45)

    # 3. Exterior Freighter Apron + Docked Real Sculpted Wyvern V4.5 Framed UNOBSTRUCTED in the Giant Bay Mouth!
    # NOTE: rot_deg=(0,0,0) places blast deflectors at the FAR +Y edge BEHIND the Wyvern (zero view blocking!)
    _add_box_obj(col, "ExtBayApron", (0.0, 72.0, -0.60), (220.0, 130.0, 1.20), emats["rf3_asphalt_apron"])
    easm.stamp("rf3_cargo_pad_apron_36m", loc=(0.0, 38.0, 0.0), rot_deg=(0.0, 0.0, 0.0))
    # Park the 22.4m Wyvern V4.5 right outside the open freighter bay mouth showing full fuselage & deployed gear!
    w_tris = wyverns.place(col, (1.2, 29.5, 0.02), yaw_deg=142.0, scale=1.0, tag="Wyvern_SmelterBay")
    # Towering crane & glowing 150m cracking monolith framed cleanly outside in misty twilight!
    easm.stamp("rf3_straddle_gantry_crane_42m", loc=(+22.0, 68.0, 0.0), rot_deg=(0.0, 0.0, -24.0))
    easm.stamp("rf3_cracker_monolith_150m", loc=(-26.0, 152.0, -6.0), rot_deg=(0.0, 0.0, 18.0))
    easm.stamp("rf3_ore_conveyor_viaduct_48m", loc=(0.0, 92.0, -4.0), rot_deg=(0.0, 0.0, 8.0))

    # 4. Dramatic Warm Molten Crucible Uplight vs. Cool Industrial High-Bay Overhead & Misty Exterior!
    lcol = bpy.data.collections.new("SmelterHallLights")
    sc.collection.children.link(lcol)
    set_atmospheric_world(
        sc,
        horizon_rgb=(0.28, 0.32, 0.40),
        zenith_rgb=(0.025, 0.050, 0.095),
        ground_rgb=(0.05, 0.055, 0.065),
        strength=0.82,
    )
    sun = add_light(lcol, "BayMouthSun", "SUN", (-60, 150, 62), energy=3.8, color=(1.00, 0.76, 0.48), angle_deg=1.6)
    aim_light(sun, (0.0, 26.0, 2.0))

    # Rich deep molten orange-red uplight pouring UP through the dark iron floor grates (NEVER washed beige!)
    for my in (-10.0, -2.0, 6.0, 14.0):
        add_light(lcol, f"CrucibleUp_{my}", "AREA", (0.0, my, -0.65), energy=3200.0,
                  color=(1.00, 0.24, 0.02), rot_deg=(180.0, 0.0, 0.0), size=4.2, size_y=6.2)
    # Cool moody steel-blue high-bay ceiling pools contrasting sharply against the fiery molten trough!
    for hy, col_rgb, en in (
        (-10.0, (0.64, 0.82, 1.00), 4200.0),
        (  0.0, (0.76, 0.88, 1.00), 5600.0),
        ( 10.0, (0.88, 0.90, 0.94), 6200.0),
        ( 17.5, (0.70, 0.86, 1.00), 5800.0),
    ):
        add_light(lcol, f"HighBay_{hy}", "AREA", (0.0, hy, 15.2), energy=en, color=col_rgb, size=8.0, size_y=5.0)
    # Focused rim & key lights on foreground ops desk & docked Wyvern V4.5!
    add_light(lcol, "OpsDeskKey", "AREA", (-5.2, -9.2, 4.2), energy=1500.0, color=(1.00, 0.78, 0.46), size=3.0, size_y=2.0)
    wk = add_light(lcol, "WyvernMouthKey", "AREA", (-6.8, 19.5, 6.2), energy=11500.0, color=(0.94, 0.96, 1.00), size=6.5, size_y=4.0)
    aim_light(wk, (1.2, 29.5, 2.4))
    add_light(lcol, "ExtApronFlood", "AREA", (0.0, 52.0, 22.0), energy=145000.0, color=(0.72, 0.86, 1.00), size=30.0, size_y=30.0, hide_glossy=True)
    add_light(lcol, "ExtFlare", "POINT", (-26.0, 152.0, 148.0), energy=1100000.0, color=(1.00, 0.42, 0.06), size=14.0, hide_glossy=True)
    add_mist_box(lcol, center=(0.0, 180.0, 24.0), size=(900.0, 260.0, 260.0), color=(0.38, 0.46, 0.56), density=0.00034, anisotropy=0.60)

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.16)
    set_camera(sc, eye=(-5.8, -14.2, 2.70), target=(0.5, 22.0, 4.8), lens=19.2)
    out = os.path.join(OUT_DIR, "rf3_3_smelter_hall_interior.jpg")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)

    st = asm.stats()
    st["wyvern_tris"] = w_tris
    st["elapsed_s"] = round(time.time() - t0, 2)
    print(f"[preview_refinery_v3] [3/5] Saved {out} in {st['elapsed_s']}s | {st}", flush=True)
    return st


# ==============================================================================================
# 7. SHOT 4: Cantilevered Refinery Control Bridge (`rf3_4_refinery_control_bridge.jpg`)
# ==============================================================================================
def render_4_refinery_control_bridge(cache, palettes, wyverns, samples: int) -> dict[str, Any]:
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_caches(sc)
    col = bpy.data.collections.new("RefineryControlBridge")
    sc.collection.children.link(col)
    imats = palettes["interior"]
    emats = palettes["megarefinery"]
    asm = mk.MicroAssembler(cache, collection=col, mat_overrides=imats)
    easm = mk.MicroAssembler(cache, collection=col, mat_overrides=emats)

    # 1. Hero 20m x 12m x 6.2m Cantilevered Refinery Operations Control Bridge Shell!
    asm.stamp("rf3_refinery_control_bridge_20m", loc=(0.0, 0.0, 0.0))

    # 2. Foreground & Window-Side `industrial_heavy` Refinery Control Desks (`REF-15`/`LOG-09`/`ENG-02`) + Matte Chairs!
    # Center primary refinery desk (clear of rear dais — ZERO clipping!)
    asm.stamp("mk_int_tactical_console__industrial_heavy", loc=(0.0, 3.0, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.98)
    asm.stamp("mk_int_ergo_chair", loc=(0.0, 1.85, 0.0), rot_deg=(0.0, 0.0, 180.0), scale=1.0)
    # Left forward window-side logistics desk (LOG-09 + REF-15 + ENG-02)
    asm.stamp("rf3_logistics_console_ind", loc=(-4.6, 3.0, 0.0), rot_deg=(0.0, 0.0, -22.0), scale=0.98)
    asm.stamp("mk_int_ergo_chair", loc=(-4.1, 1.95, 0.0), rot_deg=(0.0, 0.0, 160.0), scale=1.0)
    # Right forward window-side refinery control desk (REF-15 + PWR-07 + MIN-04)
    asm.stamp("mk_int_tactical_console__industrial_heavy", loc=(+4.6, 3.0, 0.0), rot_deg=(0.0, 0.0, +22.0), scale=0.98)
    asm.stamp("mk_int_ergo_chair", loc=(+4.1, 1.95, 0.0), rot_deg=(0.0, 0.0, -160.0), scale=1.0)
    # Mid-left supervisor desk angled sharply toward camera so crisp LOG-09/REF-15 screens shine!
    asm.stamp("rf3_logistics_console_ind", loc=(-5.8, -0.65, 0.0), rot_deg=(0.0, 0.0, -56.0), scale=0.94)
    asm.stamp("mk_int_ergo_chair", loc=(-4.85, -1.25, 0.0), rot_deg=(0.0, 0.0, 128.0), scale=0.98)
    # Flanking `industrial_heavy` Caged Thermal Windows, Pipe-Manifold Walls & Overhead Smelter Flood Banks!
    asm.stamp("mk_ballistic_window_4m__industrial_heavy", loc=(-9.65, -2.4, 1.25), rot_deg=(0.0, 0.0, 90.0), scale=0.94)
    asm.stamp("mk_ballistic_window_4m__industrial_heavy", loc=(+9.65, 2.2, 1.25), rot_deg=(0.0, 0.0, -90.0), scale=0.94)
    for fx in (-5.6, +5.6):
        asm.stamp("mk_floodlight_bank__industrial_heavy", loc=(fx, 3.4, 5.45), rot_deg=(0.0, 180.0, 0.0), scale=0.78)
    asm.stamp("mk_armor_panel_4m__industrial_heavy", loc=(-9.8, -4.4, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=0.96)
    asm.stamp("mk_armor_panel_4m__industrial_heavy", loc=(+9.8, -4.4, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=0.96)

    # 3. Breathtaking Exterior Mega-Refinery & Cargo Port Vista Visible Outside the Crystal-Clear Canted Glass!
    # Perched cleanly at ext_z = -3.8m so the ENTIRE parked Wyvern V4.5, gantry crane, viaduct & 150m stacks fill the glass!
    ext_z = -3.8
    _add_box_obj(col, "BridgeExtApron", (0.0, 110.0, ext_z - 0.65), (380.0, 260.0, 1.30), emats["rf3_asphalt_apron"])
    easm.stamp("rf3_cargo_pad_apron_36m", loc=(3.5, 48.0, ext_z), rot_deg=(0.0, 0.0, 0.0))
    # Real sculpted 171k-tri Wyvern V4.5 parked prominently right outside the panoramic glass!
    w_tris = wyverns.place(col, (3.2, 46.5, ext_z + 0.02), yaw_deg=134.0, scale=1.0, tag="Wyvern_BridgeView")
    # Towering 42m Straddle Gantry Crane + Container Stacks + Elevated Ore-Conveyor Viaduct!
    easm.stamp("rf3_straddle_gantry_crane_42m", loc=(+34.0, 78.0, ext_z), rot_deg=(0.0, 0.0, -24.0))
    easm.stamp("rf3_container_stack_block_16m", loc=(+34.0, 74.0, ext_z), rot_deg=(0.0, 0.0, -24.0))
    easm.stamp("rf3_container_stack_block_16m", loc=(-30.0, 68.0, ext_z), rot_deg=(0.0, 0.0, 18.0))
    easm.stamp("rf3_ore_conveyor_viaduct_48m", loc=(-8.0, 108.0, ext_z), rot_deg=(0.0, 0.0, 6.0))
    easm.stamp("rf3_ore_conveyor_viaduct_48m", loc=(+40.0, 113.0, ext_z), rot_deg=(0.0, 0.0, 6.0))
    easm.stamp("rf3_cryo_tank_monolith_32m", loc=(-56.0, 114.0, ext_z), rot_deg=(0.0, 0.0, 22.0))
    # Twin Colossal 150m Flaring Hydro-Cracking Monoliths dominating the skyline outside the glass!
    easm.stamp("rf3_cracker_monolith_150m", loc=(-38.0, 168.0, ext_z - 12.0), rot_deg=(0.0, 0.0, 16.0))
    easm.stamp("rf3_cracker_monolith_150m", loc=(+36.0, 188.0, ext_z - 12.0), rot_deg=(0.0, 0.0, -18.0), scale=1.05)

    # 4. Lighting: ALL interior lights set `hide_glossy=True` so ZERO specular light orbs appear on glass!
    lcol = bpy.data.collections.new("BridgeLights")
    sc.collection.children.link(lcol)
    set_atmospheric_world(
        sc,
        horizon_rgb=(0.28, 0.28, 0.34),
        zenith_rgb=(0.024, 0.044, 0.088),
        ground_rgb=(0.05, 0.05, 0.06),
        strength=0.88,
    )
    sun = add_light(lcol, "BridgeExtSun", "SUN", (-140, 150, 96), energy=4.4, color=(1.00, 0.74, 0.46), angle_deg=1.6)
    aim_light(sun, (2.0, 44.0, ext_z + 6.0))

    # Moody dark-industrial interior lighting — EVERY ONE uses hide_glossy=True!
    for cx in (-4.4, 0.0, +4.4):
        for cy in (-2.0, 2.4):
            add_light(lcol, f"BrCeil_{cx}_{cy}", "AREA", (cx, cy, 5.45),
                      energy=680.0, color=(0.74, 0.86, 1.00), size=2.6, size_y=2.2, hide_glossy=True)
    add_light(lcol, "BrWarmLeft", "POINT", (-5.2, 0.8, 2.8), energy=750.0, color=(1.00, 0.68, 0.32), size=1.4, hide_glossy=True)
    add_light(lcol, "BrWarmRight", "POINT", (+5.2, 1.4, 2.8), energy=700.0, color=(1.00, 0.72, 0.38), size=1.4, hide_glossy=True)
    add_light(lcol, "BrDaisKey", "POINT", (0.0, 0.4, 3.2), energy=550.0, color=(0.86, 0.92, 1.00), size=1.2, hide_glossy=True)

    # Exterior cargo pad floods & blazing 150m cracking flare lights (also hide_glossy=True!)
    add_light(lcol, "ExtPadKey", "AREA", (2.5, 42.0, ext_z + 20.0), energy=220000.0, color=(1.00, 0.86, 0.64), size=28.0, size_y=28.0, hide_glossy=True)
    add_light(lcol, "ExtCraneFlood", "POINT", (+32.0, 72.0, ext_z + 30.0), energy=180000.0, color=(0.78, 0.88, 1.00), size=12.0, hide_glossy=True)
    add_light(lcol, "ExtFlareL", "POINT", (-38.0, 162.0, ext_z + 148.0), energy=1300000.0, color=(1.00, 0.42, 0.06), size=14.0, hide_glossy=True)
    add_light(lcol, "ExtFlareR", "POINT", (+36.0, 182.0, ext_z + 156.0), energy=1300000.0, color=(1.00, 0.42, 0.06), size=15.0, hide_glossy=True)
    add_mist_box(lcol, center=(0.0, 260.0, 26.0), size=(1400.0, 440.0, 320.0), color=(0.38, 0.44, 0.54), density=0.00032, anisotropy=0.60)

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.10)
    set_camera(sc, eye=(-3.3, -4.35, 2.55), target=(0.8, 16.0, 1.55), lens=18.6)
    out = os.path.join(OUT_DIR, "rf3_4_refinery_control_bridge.jpg")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)

    st = asm.stats()
    st["wyvern_tris"] = w_tris
    st["elapsed_s"] = round(time.time() - t0, 2)
    print(f"[preview_refinery_v3] [4/5] Saved {out} in {st['elapsed_s']}s | {st}", flush=True)
    return st


# ==============================================================================================
# 8. SHOT 5: Small-Scale ~70m Frontier Deep-Core Mining Outpost (`rf3_5_frontier_mining_outpost_small.jpg`)
# ==============================================================================================
def render_5_frontier_mining_outpost(cache, palettes, wyverns, samples: int) -> dict[str, Any]:
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_caches(sc)
    col = bpy.data.collections.new("FrontierMiningOutpost")
    sc.collection.children.link(col)
    mats = palettes["frontier_arid"]
    asm = mk.MicroAssembler(cache, collection=col, mat_overrides=mats)

    # 1. Arid Red-Ochre Canyon Rim Plateau + Distant Layered Sandstone Mesas!
    build_arid_canyon_rim_terrain(col)

    # Heavy battered brutalist concrete retaining plinth plunging -16m solidly into the canyon bedrock (ZERO floating!)
    rb_plinth = rf3.RefineryBuilder("OutpostCanyonPlinth")
    pb0 = rf3._chamfer_rect(31.0, 23.0, 7.5)
    pb1 = rf3._chamfer_rect(27.5, 20.0, 6.5)
    rb_plinth.tapered_prism(pb0, pb1, -16.0, 0.12, mat="rf3_concrete_monolith", bucket="mega")
    rb_plinth.tapered_prism([(x * 0.96, y * 0.96) for x, y in pb1], [(x * 0.96, y * 0.96) for x, y in pb1],
                            0.08, 0.16, mat="rf3_asphalt_apron", bucket="struct")
    plinth_obj = bpy.data.objects.new("OutpostCanyonPlinth", rb_plinth.finish(mats))
    plinth_obj.location = Vector((3.0, 12.0, 0.0))
    col.objects.link(plinth_obj)

    # 2. COMPACT 28M MONOLITHIC FRONTIER DRILL & ORE-PROCESSING CORE (Same Industrial Grammar!)
    asm.stamp("rf3_frontier_drill_outpost_core_28m", loc=(+10.5, 13.5, 0.15), rot_deg=(0.0, 0.0, -14.0))

    # 3. COMPACT ORE HOPPER SILO + ELEVATED PIPE-CARRIER TRUSS LINKING HOPPER TO CORE!
    asm.stamp("rf3_ore_hopper_silo_24m", loc=(-10.5, 18.5, 0.15), rot_deg=(0.0, 0.0, 16.0), scale=0.80)
    for lx in (-4.0, +0.5):
        asm.stamp("mk_warren_truss_4m__industrial_heavy", loc=(lx, 15.8, 7.6), rot_deg=(0.0, 0.0, -12.0), scale=(1.15, 1.0, 1.0))
    asm.stamp("mk_pipe_bundle_4m", loc=(-2.0, 15.6, 8.6), rot_deg=(0.0, 0.0, -12.0), scale=1.35)
    asm.stamp("mk_cryo_sphere_cluster", loc=(-2.0, 23.5, 0.15), rot_deg=(0.0, 0.0, 8.0), scale=1.45)

    # 4. CANTILEVERED OCTAGONAL ORE-CARGO LANDING PAD jutting dramatically over the canyon rim!
    pad_x, pad_y, pad_z = -14.0, -9.5, 0.15
    asm.stamp("rf3_cargo_pad_apron_36m", loc=(pad_x, pad_y, pad_z), rot_deg=(0.0, 0.0, 0.0), scale=0.80)
    # Hand-crafted battered concrete cliff-anchor piers + anchored diagonal steel haunch struts (ZERO floating braces!)
    rb_sub = rf3.RefineryBuilder("OutpostPadSubstructure")
    for sx in (-8.2, +8.2):
        for sy in (-8.2, +8.2):
            rb_sub.tapered_prism(rf3._chamfer_rect(2.1, 2.1, 0.45), rf3._chamfer_rect(1.5, 1.5, 0.35),
                                 -24.0, -2.0, mat="rf3_concrete_monolith", bucket="mega",
                                 center=(pad_x + sx, pad_y + sy, 0.0))
        # Anchored diagonal steel cliff haunch from front pier (-8.2) cleanly up to front cantilevered rim (-13.0)!
        rb_sub.beam((pad_x + sx, pad_y - 8.2, -9.2), (pad_x + sx, pad_y - 13.0, -2.0), 0.72, 0.85,
                    "rf3_gunmetal_plate", bucket="struct")
        rb_sub.beam((pad_x + sx, pad_y - 8.2, -5.2), (pad_x - sx * 0.1, pad_y - 8.2, -2.2), 0.52, 0.52,
                    "rf3_steel_weathered", bucket="struct")
    # Horizontal steel tie girder linking the front two cliff piers cleanly
    rb_sub.truss_span((pad_x - 8.2, pad_y - 8.2, -7.8), (pad_x + 8.2, pad_y - 8.2, -7.8),
                      1.1, 1.3, bays=5, chord_r=0.12, brace_r=0.08, mat="rf3_steel_weathered")
    col.objects.link(bpy.data.objects.new("OutpostPadSubstructure", rb_sub.finish(mats)))
    # Exposed `industrial_heavy` Pipe-Carrier Trusses tucked solidly under the cantilevered pad lip!
    for tx in (pad_x - 5.2, pad_x + 5.2):
        asm.stamp("mk_warren_truss_4m__industrial_heavy", loc=(tx, pad_y - 13.0, -2.25), scale=(1.25, 0.95, 1.05))
    asm.stamp("mk_deck_strobe_bollard", loc=(pad_x - 12.2, pad_y - 12.2, pad_z), scale=1.2)
    asm.stamp("mk_deck_strobe_bollard", loc=(pad_x + 12.2, pad_y - 12.2, pad_z), scale=1.2)
    # Real Sculpted 171k-tri Wyvern V4.5 parked cleanly on deployed gear on the canyon pad!
    w_tris = wyverns.place(col, (pad_x, pad_y, pad_z + 0.03), yaw_deg=-124.0, scale=1.0, tag="Wyvern_FrontierOutpost")

    # 5. INTERMODAL CARGO STAGING YARD + PROMINENT `industrial_heavy` TELEMETRY TOWER & PERIMETER DETAIL!
    asm.stamp("rf3_container_stack_block_16m", loc=(+16.0, -4.5, 0.15), rot_deg=(0.0, 0.0, -22.0), scale=0.80)
    # Elevated beveled concrete perimeter bastion + `industrial_heavy` Telemetry Sensor Tower (clear silhouette!)
    _add_box_obj(col, "TelemetryPlinth", (27.0, 4.5, 2.2), (5.6, 5.6, 4.8), mats["rf3_concrete_monolith"], bevel_w=0.30)
    asm.stamp("mk_comms_dish_assembly__industrial_heavy", loc=(27.0, 4.5, 4.6), rot_deg=(0.0, 0.0, -32.0), scale=1.65)
    asm.stamp("mk_sensor_mast_tall", loc=(27.0, 8.2, 4.6), scale=2.3)
    # Walkway & industrial floodlights connecting the cantilevered landing pad to the outpost core airlock!
    asm.stamp("mk_catwalk_grate_4m", loc=(0.5, 1.5, 0.25), rot_deg=(0.0, 0.0, 24.0))
    asm.stamp("mk_safety_rail_4m", loc=(0.5, 0.85, 0.25), rot_deg=(0.0, 0.0, 24.0))
    asm.stamp("mk_floodlight_bank__industrial_heavy", loc=(+1.5, -6.5, 0.15), rot_deg=(0.0, 0.0, 38.0), scale=1.35)
    asm.stamp("mk_floodlight_bank__industrial_heavy", loc=(-24.5, 4.5, 0.15), rot_deg=(0.0, 0.0, -52.0), scale=1.35)
    asm.stamp("mk_armor_panel_4m__industrial_heavy", loc=(+6.5, -7.2, 0.15), rot_deg=(0.0, 0.0, -18.0), scale=1.05)

    # 6. Dramatic Arid Sunset Twilight Sky + Crisp Low Golden-Amber Canyon Sun + Industrial Work Floods!
    lcol = bpy.data.collections.new("OutpostLights")
    sc.collection.children.link(lcol)
    set_atmospheric_world(
        sc,
        horizon_rgb=(0.56, 0.30, 0.16),
        zenith_rgb=(0.025, 0.048, 0.105),
        ground_rgb=(0.14, 0.075, 0.045),
        strength=0.78,
    )
    sun = add_light(lcol, "AridSun", "SUN", (-210, -130, 56), energy=5.2, color=(1.00, 0.72, 0.38), angle_deg=1.3)
    aim_light(sun, (2.0, 6.0, 4.0))
    fill = add_light(lcol, "AridSkyFill", "SUN", (160, -80, 120), energy=0.95, color=(0.48, 0.70, 0.96), angle_deg=7.0)
    aim_light(fill, (-4.0, 6.0, 2.0))

    sp1 = add_light(lcol, "PadFlood", "SPOT", (1.5, -4.5, 8.5), energy=34000.0, color=(1.00, 0.86, 0.62), size=1.4, spot_deg=88.0)
    aim_light(sp1, (pad_x, pad_y, 0.8))
    sp2 = add_light(lcol, "CoreFlood", "SPOT", (4.0, -2.0, 11.0), energy=28000.0, color=(1.00, 0.72, 0.36), size=1.4, spot_deg=84.0)
    aim_light(sp2, (10.5, 13.5, 6.0))
    add_light(lcol, "BoreGlow", "POINT", (10.5, 14.5, 22.0), energy=22000.0, color=(1.00, 0.44, 0.06), size=2.4)
    add_light(lcol, "PadUnderRim", "POINT", (pad_x, pad_y - 11.0, -4.5), energy=16000.0, color=(1.00, 0.56, 0.18), size=2.8)
    add_mist_box(lcol, center=(0.0, 80.0, 8.0), size=(1250.0, 1250.0, 220.0), color=(0.56, 0.36, 0.24), density=0.00032, anisotropy=0.60)

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.18)
    set_camera(sc, eye=(-54.0, -54.0, 14.5), target=(3.0, 8.0, 9.2), lens=25.0)
    out = os.path.join(OUT_DIR, "rf3_5_frontier_mining_outpost_small.jpg")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)

    st = asm.stats()
    st["wyvern_tris"] = w_tris
    st["elapsed_s"] = round(time.time() - t0, 2)
    print(f"[preview_refinery_v3] [5/5] Saved {out} in {st['elapsed_s']}s | {st}", flush=True)
    return st


# ==============================================================================================
# Main CLI Entrypoint
# ==============================================================================================
def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=96)
    ap.add_argument("--shots", nargs="*", type=int, default=[1, 2, 3, 4, 5])
    ap.add_argument("--skip-export", action="store_true")
    return ap.parse_args(argv)


def main() -> None:
    t_all = time.time()
    args = parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # 1. Build 3 cohesive industrial material palettes (megarefinery / interior / frontier_arid)
    palettes = {
        "megarefinery": rf3.build_refinery_v3_materials("megarefinery"),
        "interior": rf3.build_refinery_v3_materials("interior"),
        "frontier_arid": rf3.build_refinery_v3_materials("frontier_arid"),
    }

    # 2. Build (and optionally export) all 12 monumental Refinery v3 GLB modules + manifest!
    export_dir = None if args.skip_export else OUT_DIR
    cache, manifest = rf3.build_refinery_v3_kit_cache(
        palettes["megarefinery"], export_dir=export_dir, verbose=True,
    )

    # 3. Build all 8 `industrial_heavy` `micro_kit_variants` + complementary `micro_kit` parts + logistics console!
    cache.update(rf3.build_industrial_heavy_variants_cache(palettes["megarefinery"], verbose=True))
    cache.update(mk.build_micro_kit_cache(palettes["megarefinery"], part_ids=EXTRA_MK_PARTS, verbose=False))
    cache["rf3_logistics_console_ind"] = build_logistics_console_mesh(palettes["interior"])

    # 4. Load real sculpted 171k-tri Wyvern V4.5 + 5 deployed landing gear GLBs
    wyverns = WyvernIndustrialCache()

    dispatch = {
        1: render_1_megarefinery_hero,
        2: render_2_cargo_gantry_scale,
        3: render_3_smelter_hall_interior,
        4: render_4_refinery_control_bridge,
        5: render_5_frontier_mining_outpost,
    }
    report: dict[str, Any] = {
        "kit_total_unique_tris": manifest["total_unique_tris"],
        "kit_module_count": manifest["module_count"],
        "shots": {},
    }
    for s_id in args.shots:
        if s_id in dispatch:
            report["shots"][f"shot_{s_id}"] = dispatch[s_id](cache, palettes, wyverns, args.samples)

    report["total_elapsed_s"] = round(time.time() - t_all, 2)
    rpath = os.path.join(OUT_DIR, "refinery_v3_render_report.json")
    with open(rpath, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    print(f"[preview_refinery_v3] ALL DONE in {report['total_elapsed_s']}s | Report: {rpath}", flush=True)


if __name__ == "__main__":
    main()

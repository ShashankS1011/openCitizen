"""Deep-Core Subterranean Mega-Mine & Canyon Excavation Complex v3 Preview (`preview_mine_v3.py`).

Builds & exports all 10 purpose-sculpted Deep-Core Mining v3 GLBs (`mine_v3_kit.py`),
loads all 8 `industrial_heavy` `micro_kit_variants` + complementary `micro_kit` parts +
our real sculpted 171k-tri Wyvern V4.5 (with all 5 deployed landing gear GLBs!), and
renders 4 dramatic 1600x900 96-sample Cycles OptiX GPU showcase shots into
`SourceAssets/generated/loc_kit/mine_v3/`:

  1. mn3_1_openpit_megamine_hero.jpg         — Epic 360m Terraced Open-Pit Plasma-Bore Complex Aerial Vista
  2. mn3_2_quarry_pad_wyvern_scale.jpg       — Low-Angle Cliff-Edge Pad Scale: Wyvern V4.5 vs 84m Bridge & 52m Crusher
  3. mn3_3_subterranean_bore_cavern_interior.jpg — Soaring 24m Navigable Subterranean Plasma-Bore Cavern & Crystal Veins
  4. mn3_4_bore_control_bridge_overlook.jpg  — Cantilevered Subterranean Bore Control Bridge (hide_glossy=True, MIN-04/PWR-07)

ALWAYS run on live NVIDIA L4 GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_mine_v3.py \
      --sync-out SourceAssets/generated/loc_kit/mine_v3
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
from loc_kit import mine_v3_kit as mn3  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402

OUT_DIR = mn3.MN3_OUT_DIR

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
    "mk_conduit_riser_4m",
    "mk_holo_sign_housing",
    "mk_deck_strobe_bollard",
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
class WyvernMiningCache:
    """Imports `SourceAssets/generated/ship_v4/ship.glb` + all 5 deployed landing gear GLBs once,
    applies weathered deep-mining industrial aerospace PBR, and grounds cleanly at Z = 0.0."""

    def __init__(self) -> None:
        self._parts: list[tuple[bpy.types.Mesh, Matrix]] | None = None
        self.tris: int = 0

    def _get_mat(self, slot_name: str) -> bpy.types.Material:
        key = f"MN3_Wyvern_{slot_name}"
        existing = bpy.data.materials.get(key)
        if existing is not None:
            return existing
        s = slot_name.lower().split(".")[0]
        if s == "hull_primary":
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.68, 0.70, 0.72), climate="volcanic", climate_amount=0.06,
                wealth=0.84, wear=0.30, uv_scale=0.65, triplanar=True, rough_bias=-0.06, metallic_override=0.46, bump_strength=0.26,
            )
        if s in ("hull_secondary", "interior_panel"):
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.24, 0.27, 0.31), climate="volcanic", climate_amount=0.06,
                wealth=0.82, wear=0.32, uv_scale=0.72, triplanar=True, rough_bias=-0.04, metallic_override=0.72, bump_strength=0.28,
            )
        if s == "hull_accent":
            return pbr.get_layered_material(
                key, "painted_steel", tint=(0.88, 0.48, 0.06), climate="none", climate_amount=0.0,
                wealth=0.84, wear=0.26, uv_scale=0.80, triplanar=True, rough_bias=-0.04, metallic_override=0.22, bump_strength=0.28,
            )
        if s in ("armor_dark", "hull_trim", "hull_trim_sheet", "decal_dark", "interior_dark", "machinery"):
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.12, 0.14, 0.16), climate="none", climate_amount=0.0,
                wealth=0.84, wear=0.28, uv_scale=0.85, triplanar=True, rough_bias=0.02, metallic_override=0.84, bump_strength=0.30,
            )
        if s == "metal_bare":
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.70, 0.74, 0.78), climate="none", climate_amount=0.0,
                wealth=0.95, wear=0.12, uv_scale=1.10, triplanar=True, rough_bias=-0.22, metallic_override=0.94, bump_strength=0.18,
            )
        if s in ("metal_dark", "floor_grate"):
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.15, 0.17, 0.20), climate="none", climate_amount=0.0,
                wealth=0.85, wear=0.28, uv_scale=1.0, triplanar=True, rough_bias=-0.04, metallic_override=0.88, bump_strength=0.32,
            )
        if s == "glass":
            return mn3._make_visor_glass(key, tint=(0.04, 0.09, 0.13), emit_rgb=(0.18, 0.86, 1.00), emit_str=0.45)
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
            return pbr.get_emissive_material(key, (0.14, 0.90, 1.00), strength=14.0)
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
            print(f"[preview_mine_v3] WARNING: missing {primary}!", flush=True)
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
            f"[preview_mine_v3] Loaded Wyvern V4.5 + 5 Gear GLBs: "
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
# 2. Custom `MIN-04` / `PWR-07` / `ENG-02` / `REF-15` Deep-Core Mining Desks
# ==============================================================================================
def build_mining_console_mesh(
    name: str,
    tiles: tuple[str, str, str],
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Mesh:
    """Industrial Heavy Deep-Core Mining Control Desk with crisp 2K `ui_screens_atlas.png` screens."""
    b = mn3.MineBuilder(name)
    b.include_part(mn3.mkv.build_console_industrial_heavy)
    for sx, sy, sz, sw, sh, yaw, tile in (
        (-0.68, 0.148, 1.18, 0.62, 0.44, math.radians(-18), tiles[0]),
        ( 0.00, 0.208, 1.20, 0.70, 0.48, 0.0,               tiles[1]),
        (+0.68, 0.148, 1.18, 0.62, 0.44, math.radians(+18), tiles[2]),
    ):
        b.push_xform(Matrix.Translation(Vector((sx, sy, sz))) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(math.radians(-10), 4, "X"))
        b.atlas_quad((0.0, -0.010, 0.0), sw, sh, atlas="ui", region=tile, facing="-Y")
        b.pop_xform()
    return b.finish(mats)


# ==============================================================================================
# 3. Cycles OptiX GPU, Camera, Lights (`hide_glossy`), World & Open-Pit Terraced Quarry Terrain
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
    exposure: float = 0.0,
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
    cam_data = bpy.data.cameras.new("MN3Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.12
    cam_data.clip_end = 6000.0
    cam_obj = bpy.data.objects.new("MN3Cam", cam_data)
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
    strength: float = 0.80,
) -> None:
    world = bpy.data.worlds.new("MN3World")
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
    ramp.color_ramp.elements[1].position = 0.84
    ramp.color_ramp.elements[1].color = (*zenith_rgb, 1.0)

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.22
    mr.inputs["From Max"].default_value = 0.62
    mr.clamp = True
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_mist_box(
    collection: bpy.types.Collection,
    center=(0.0, 20.0, 12.0),
    size=(1600.0, 1600.0, 260.0),
    color=(0.36, 0.46, 0.56),
    density: float = 0.00032,
    anisotropy: float = 0.60,
) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    mesh = bpy.data.meshes.new("MN3_MistBox")
    bm.to_mesh(mesh)
    bm.free()
    mat = bpy.data.materials.new("MN3_MistMat")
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
    obj = bpy.data.objects.new("MN3_MistBox", mesh)
    obj.location = Vector(center)
    obj.scale = Vector(size)
    collection.objects.link(obj)
    return obj


def _smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / max(1e-6, edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def build_terraced_openpit_quarry_terrain(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> None:
    """Sculpts a dramatic 360m+ Concentric Stepped Open-Pit Volcanic Basalt Quarry Crater
    using 100% scanned `cliff_rock` stratified dark basalt PBR (ZERO bare flat rock!).

    Exact bench elevations matching our hero structures:
      - r < 18m:      Deep glowing plasma-bore pit floor at Z = -34m
      - r = 18..28m:  Lower excavation bench at Z = -20m
      - r = 28..41m:  Mid-lower bench at Z = -6m (84m Excavator Bridge piers anchor deeply!)
      - r = 41..58m:  Haulage bench at Z = +6m (24m Mine Portal Tunnel Mouth!)
      - r = 58..84m:  Upper rim bench at Z = +18m (52m Ore-Crusher, 64m Skip-Hoist, 32m Cantilever Pad!)
      - r > 84m:      Dramatic jagged volcanic basalt canyon cliffs rising to Z = +55..+95m on rear flanks!
    """
    nx, ny = 220, 220
    xs = np.linspace(-340.0, 340.0, nx)
    ys = np.linspace(-300.0, 380.0, ny)
    xx, yy = np.meshgrid(xs, ys)

    # Multi-octave volcanic crag noise for organic cliff breakup (never sterile geometric rings!)
    crag = np.zeros_like(xx)
    for freq, amp, ph in ((0.011, 1.0, 0.5), (0.026, 0.52, 2.1), (0.058, 0.26, 3.8), (0.115, 0.12, 5.4)):
        n1 = np.sin(xx * freq + ph) * np.cos(yy * freq * 1.12 - ph * 0.6)
        n2 = np.cos((xx * 0.72 + yy * 0.69) * freq * 1.24 + ph) * np.sin((xx * 0.61 - yy * 0.79) * freq * 0.94)
        crag += amp * (n1 * 0.54 + n2 * 0.46)

    # Slightly organic elliptical open-pit radius (elongated in X for the 84m bridge span!)
    r_warp = crag * 3.8
    r = np.sqrt((xx / 1.15) ** 2 + (yy / 0.92) ** 2) + r_warp

    # Crisp concentric open-pit stepped mining benches!
    zz = np.full_like(xx, -34.0)
    zz += 14.0 * _smoothstep(16.5, 20.5, r)   # -> -20m
    zz += 14.0 * _smoothstep(27.0, 30.5, r)   # -> -6m
    zz += 12.0 * _smoothstep(39.5, 43.0, r)   # -> +6m
    zz += 12.0 * _smoothstep(54.5, 58.5, r)   # -> +18m

    # Outer volcanic canyon rim ridges (dramatic skyline on N/E/W, keeping S aerial corridor clear!)
    outer_t = _smoothstep(78.0, 195.0, r)
    north_weight = _smoothstep(-120.0, 120.0, yy) * 0.65 + 0.35
    ridge_h = np.abs(crag) ** 1.35 * 44.0 + 36.0
    zz += outer_t * north_weight * ridge_h

    # Add natural stratified rock roughness on cliff slopes while keeping flat haulage benches clean!
    zz += crag * 1.35 * (0.45 + 0.55 * outer_t)

    # Surgical bench pads where hero buildings seat cleanly (ZERO floating piers, ZERO buried doors!)
    # 1. Northwestern Mine Portal bench at (-44, +34, Z = +6.0m) facing SE straight across the pit!
    portal_pad = np.exp(-(((xx + 42.0) / 15.0) ** 4)) * np.exp(-(((yy - 32.0) / 15.0) ** 4))
    zz = zz * (1.0 - portal_pad) + 5.95 * portal_pad
    # 2. Southwestern Cantilevered Pad cliff anchor at (-52, -55, Z = +18.0m) dropping sharply into pit!
    pad_anchor = np.exp(-(((xx + 52.0) / 16.0) ** 4)) * np.exp(-(((yy + 55.0) / 14.0) ** 4))
    zz = zz * (1.0 - pad_anchor) + 17.85 * pad_anchor
    # 3. Northeast Ore-Crusher bastion bench at (+54, +42, Z = +18.0m)
    crush_pad = np.exp(-(((xx - 54.0) / 22.0) ** 4)) * np.exp(-(((yy - 42.0) / 20.0) ** 4))
    zz = zz * (1.0 - crush_pad) + 18.0 * crush_pad
    # 4. Eastern Mineral Silo Battery bench at (+72, -26, Z = +18.0m)
    silo_pad = np.exp(-(((xx - 72.0) / 20.0) ** 4)) * np.exp(-(((yy + 26.0) / 18.0) ** 4))
    zz = zz * (1.0 - silo_pad) + 17.95 * silo_pad

    bm = bmesh.new()
    verts = [[bm.verts.new((float(xx[j, i]), float(yy[j, i]), float(zz[j, i]))) for i in range(nx)] for j in range(ny)]
    for j in range(ny - 1):
        for i in range(nx - 1):
            bm.faces.new([verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]])
    mesh = bpy.data.meshes.new("MN3_OpenPitTerrain")
    bm.to_mesh(mesh)
    bm.free()
    mesh.shade_smooth()
    mesh.materials.append(mats["mn3_basalt_rock"])
    col.objects.link(bpy.data.objects.new("MN3_OpenPitTerrain", mesh))

    # Add sculpted glowing subterranean mineral crystal clusters & plasma-bore pit glow pool at bottom of pit!
    pb = mn3.MineBuilder("MN3_OpenPitBottomCrystals")
    # Incandescent plasma-bore impact crater glow at (0, 0, -33.6m) directly under the 84m bridge beam!
    pb.cylinder((0.0, 0.0, -33.6), 7.8, 0.9, "mn3_plasma_cyan", segs=28, bucket="raw")
    pb.cylinder((0.0, 0.0, -33.4), 3.4, 1.0, "mn3_furnace_amber", segs=24, bucket="raw")
    # Jagged glowing cyan & amber mineral crystal veins exposed along the lower terraced pit walls!
    pit_crystals = [
        (-15.5,  +6.0, -32.0, (+1.0, -0.3, 0.4), 3.2, "mn3_crystal_cyan",  11),
        (+16.2,  -5.5, -31.5, (-1.0, +0.3, 0.4), 3.4, "mn3_crystal_amber", 17),
        ( -4.0, +14.5, -31.8, (+0.2, -1.0, 0.5), 3.0, "mn3_crystal_amber", 23),
        (+12.0, +12.0, -31.5, (-0.7, -0.7, 0.4), 3.1, "mn3_crystal_cyan",  29),
        (-25.0, +14.0, -19.0, (+0.8, -0.5, 0.3), 2.8, "mn3_crystal_cyan",  37),
        (+26.0, +12.0, -19.0, (-0.8, -0.5, 0.3), 2.9, "mn3_crystal_amber", 43),
        ( +6.0, -18.5, -20.5, (-0.2, +1.0, 0.4), 2.6, "mn3_crystal_cyan",  53),
    ]
    for cx, cy, cz, cn, csc, cmat, csd in pit_crystals:
        pb.crystal_cluster((cx, cy, cz), cn, scale=csc, count=6, seed=csd, mat=cmat)
    # Sculpted concrete retaining bastion curbs & glowing amber bench marker strips along quarry benches!
    for seg_a in range(0, 360, 24):
        a = math.radians(seg_a)
        bx, by = math.cos(a) * 48.0 * 1.12, math.sin(a) * 48.0 * 0.90
        pb.chamfer_box((bx, by, 6.4), (4.8, 1.4, 1.8), cut=0.22, mat="mn3_concrete_bastion", bucket="struct",
                       rot=(0.0, 0.0, a + math.pi * 0.5))
        pb.box((bx, by, 7.45), (2.4, 0.35, 0.25), "mk_emissive_amber", bucket="raw", rot=(0.0, 0.0, a + math.pi * 0.5))
    col.objects.link(bpy.data.objects.new("MN3_OpenPitBottomCrystals", pb.finish(mats)))


def compose_openpit_megamine_world(
    col: bpy.types.Collection,
    asm: mk.MicroAssembler,
    mats: dict[str, bpy.types.Material],
    wyverns: WyvernMiningCache,
) -> int:
    """Shared 360m Terraced Open-Pit Plasma-Bore Complex used by BOTH Shot 1 (Aerial) & Shot 2 (Pad Scale)!"""
    build_terraced_openpit_quarry_terrain(col, mats)

    # 1. ONE COLOSSAL UNIFIED 84M CANTILEVERED PLASMA-BORE EXCAVATOR BRIDGE straddling the open pit!
    asm.stamp("mn3_excavator_bore_bridge_84m", loc=(0.0, 0.0, 6.0), rot_deg=(0.0, 0.0, 8.0))

    # 2. BRUTALIST 52M ORE-CRUSHER MONOLITH embedded cleanly into the upper northeast quarry cliff!
    asm.stamp("mn3_ore_crusher_monolith_52m", loc=(+54.0, +42.0, 18.0), rot_deg=(0.0, 0.0, -48.0))

    # 3. DRAMATIC 64M 38-DEG INCLINED SKIP-HOIST VIADUCT plunging down the northern cliff in FULL view!
    asm.stamp("mn3_inclined_skip_hoist_64m", loc=(+16.0, +64.0, 22.0), rot_deg=(0.0, 0.0, -14.0))

    # 4. MONUMENTAL 24M MINE PORTAL TUNNEL MOUTH blasted into the NW quarry cliff facing SE toward camera!
    asm.stamp("mn3_mine_portal_tunnel_mouth_24m", loc=(-46.0, +36.0, 6.0), rot_deg=(0.0, 0.0, 38.0))

    # 5. HEAVY 32M CANTILEVERED CLIFF-EDGE FREIGHTER PAD (PAD 01, ZERO 'H'!) + REAL WYVERN V4.5!
    pad_loc = (-44.0, -48.0, 18.0)
    pad_yaw = 136.0
    asm.stamp("mn3_quarry_cantilever_pad_32m", loc=pad_loc, rot_deg=(0.0, 0.0, pad_yaw))
    pad_m = Matrix.Translation(Vector(pad_loc)) @ Euler((0.0, 0.0, math.radians(pad_yaw)), "XYZ").to_matrix().to_4x4()
    w_pos = pad_m @ Vector((+2.2, -1.8, 0.03))
    # Oriented 3/4 nose-forward toward Shot 2 camera so full fuselage, cockpit canopy & all 5 landing gear shine!
    w_tris = wyverns.place(col, tuple(w_pos), yaw_deg=-24.0, scale=1.0, tag="Wyvern_QuarryPad")

    # 6. TWIN 40M VENTILATION EXHAUST MONOLITHS & TWIN 28M UNIFIED TRIPLE-BAY MINERAL SILO BATTERIES!
    asm.stamp("mn3_ventilation_exhaust_stack_40m", loc=(-64.0, +48.0, 20.0), rot_deg=(0.0, 0.0, -36.0))
    asm.stamp("mn3_ventilation_exhaust_stack_40m", loc=(+80.0, +4.0, 18.5), rot_deg=(0.0, 0.0, -96.0))
    asm.stamp("mn3_mineral_silo_battery_28m", loc=(+72.0, -26.0, 18.0), rot_deg=(0.0, 0.0, -124.0))
    asm.stamp("mn3_mineral_silo_battery_28m", loc=(-82.0, -20.0, 18.0), rot_deg=(0.0, 0.0, 112.0))

    # 7. CONCENTRATED `industrial_heavy` MICRO-KIT VARIANTS & TRUSSES AT BENCH APRONS & PAD RIM!
    # Placed cleanly in pad-local frame so Shot 2 sees crisp foreground Pipe-Carrier Trusses & pipe runs!
    for lpos, lrot, lsc, pid in (
        ((-15.2, -5.5, 1.5),  (0.0, 0.0,  90.0), (1.8, 1.1, 1.25), "mk_warren_truss_4m__industrial_heavy"),
        ((-15.2, +2.0, 0.0),  (0.0, 0.0,  90.0), 1.30,             "mk_armor_panel_4m__industrial_heavy"),
        ((-14.6, -2.0, 0.9),  (0.0, 0.0,  90.0), 1.45,             "mk_pipe_bundle_4m"),
        ((-19.0, +9.0, 0.0),  (0.0, 0.0, -22.0), 1.95,             "mk_comms_dish_assembly__industrial_heavy"),
        ((+15.0, -8.0, 0.0),  (0.0, 0.0,  38.0), 1.65,             "mk_floodlight_bank__industrial_heavy"),
    ):
        wp = pad_m @ Vector(lpos)
        asm.stamp(pid, loc=tuple(wp), rot_deg=(lrot[0], lrot[1], lrot[2] + pad_yaw), scale=lsc)

    # Additional quarry rim telemetry towers & smelter flood banks around the crater perimeter
    asm.stamp("mk_comms_dish_assembly__industrial_heavy", loc=(+36.0, +62.0, 20.0), rot_deg=(0.0, 0.0, -28.0), scale=2.4)
    asm.stamp("mk_floodlight_bank__industrial_heavy", loc=(+32.0, -52.0, 18.0), rot_deg=(0.0, 0.0, -148.0), scale=2.2)
    asm.stamp("mk_floodlight_bank__industrial_heavy", loc=(-44.0, +30.0, 7.2), rot_deg=(0.0, 0.0, -42.0), scale=1.9)
    asm.stamp("mk_warren_truss_4m__industrial_heavy", loc=(+50.0, +14.0, 18.5), rot_deg=(0.0, 0.0, 82.0), scale=(2.6, 1.4, 1.5))

    return w_tris


def add_openpit_lighting(sc: bpy.types.Scene, lcol: bpy.types.Collection, *, close_pad: bool = False) -> None:
    """Dusky overcast volcanic-quarry twilight sky + raking amber key sun + electric-cyan bore pit glow!"""
    set_atmospheric_world(
        sc,
        horizon_rgb=(0.24, 0.27, 0.34),
        zenith_rgb=(0.018, 0.036, 0.072),
        ground_rgb=(0.03, 0.035, 0.042),
        strength=0.72,
    )
    # Raking warm late-afternoon/dusk sun carving crisp shadow relief across terraced quarry benches & concrete ribs!
    sun = add_light(lcol, "QuarrySun", "SUN", (-240, -150, 96), energy=4.8, color=(1.00, 0.72, 0.42), angle_deg=1.4)
    aim_light(sun, (8.0, 12.0, 6.0))
    fill = add_light(lcol, "QuarryCoolFill", "SUN", (220, -110, 165), energy=1.15, color=(0.44, 0.68, 0.98), angle_deg=7.5)
    aim_light(fill, (-10.0, 10.0, 0.0))

    # Electric-cyan plasma-bore chasm radiance + geothermal amber pit floor glow (balanced, NEVER blown white!)
    add_light(lcol, "PlasmaPitCyan", "POINT", (0.0, 0.0, -22.0), energy=680000.0, color=(0.10, 0.86, 1.00), size=11.0)
    add_light(lcol, "PlasmaColumnGlow", "POINT", (0.0, 0.0, -4.0), energy=260000.0, color=(0.14, 0.88, 1.00), size=7.0)
    add_light(lcol, "PitFloorAmber", "POINT", (6.0, -4.0, -30.0), energy=280000.0, color=(1.00, 0.48, 0.08), size=9.0)

    # Warm industrial sodium practical pools on Ore-Crusher, Mine Portal throat, Skip-Hoist & Cantilever Pad!
    add_light(lcol, "CrusherThroatGlow", "POINT", (+44.0, +30.0, 34.0), energy=260000.0, color=(1.00, 0.42, 0.06), size=8.0)
    add_light(lcol, "PortalWarmThroat", "POINT", (-41.0, +28.0, 11.5), energy=240000.0, color=(1.00, 0.58, 0.14), size=5.5)
    add_light(lcol, "SkipHoistWork", "POINT", (+14.0, +42.0, 16.0), energy=190000.0, color=(1.00, 0.72, 0.32), size=7.5)
    add_light(lcol, "PadWorkPool", "POINT", (-42.0, -46.0, 32.0), energy=180000.0, color=(0.94, 0.90, 0.80), size=8.0)

    if close_pad:
        # Crisp sculptural key light illuminating the parked Wyvern V4.5, deployed gear & PAD 01 deck texture!
        pad_m = Matrix.Translation(Vector((-44.0, -48.0, 18.0))) @ Euler((0.0, 0.0, math.radians(136.0)), "XYZ").to_matrix().to_4x4()
        wk = add_light(lcol, "WyvernCloseKey", "AREA", tuple(pad_m @ Vector((-9.5, +5.5, 6.2))), energy=12500.0, color=(0.95, 0.97, 1.00), size=6.5, size_y=3.5)
        aim_light(wk, tuple(pad_m @ Vector((+1.2, -1.6, 2.2))))
        add_light(lcol, "PadCraneAmber", "POINT", tuple(pad_m @ Vector((+8.5, +5.5, 5.5))), energy=6800.0, color=(1.00, 0.64, 0.22), size=2.4)

    # Subtle depth-enhancing quarry mist settling in the terraced open-pit chasm
    add_mist_box(
        lcol,
        center=(0.0, 20.0, 8.0),
        size=(1400.0, 1400.0, 260.0),
        color=(0.30, 0.42, 0.54),
        density=0.00030 if not close_pad else 0.00024,
        anisotropy=0.62,
    )


# ==============================================================================================
# 4. SHOT 1: Epic 360m Terraced Open-Pit Plasma-Bore Complex (`mn3_1_openpit_megamine_hero.jpg`)
# ==============================================================================================
def render_1_openpit_megamine_hero(cache, palettes, wyverns, samples: int) -> dict[str, Any]:
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_caches(sc)
    col = bpy.data.collections.new("OpenPitMegaMineHero")
    sc.collection.children.link(col)
    mats = palettes["megamine"]
    asm = mk.MicroAssembler(cache, collection=col, mat_overrides=mats)

    w_tris = compose_openpit_megamine_world(col, asm, mats, wyverns)

    lcol = bpy.data.collections.new("HeroLights")
    sc.collection.children.link(lcol)
    add_openpit_lighting(sc, lcol, close_pad=False)

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.16)
    # Epic elevated wide aerial vantage from southeast looking across the glowing terraced open-pit crater:
    # unobstructed glowing electric-cyan plasma-bore beam plunging into chasm, colossal 84m Excavator Bridge,
    # 52m Ore-Crusher Monolith (uncropped!), 64m Inclined Skip-Hoist, 24m glowing Mine Portal & Wyvern on PAD 01!
    set_camera(sc, eye=(+62.0, -138.0, 74.0), target=(-4.0, 10.0, 8.0), lens=23.0)
    out = os.path.join(OUT_DIR, "mn3_1_openpit_megamine_hero.jpg")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)

    st = asm.stats()
    st["wyvern_tris"] = w_tris
    st["elapsed_s"] = round(time.time() - t0, 2)
    print(f"[preview_mine_v3] [1/4] Saved {out} in {st['elapsed_s']}s | {st}", flush=True)
    return st


# ==============================================================================================
# 5. SHOT 2: Low-Angle Quarry Pad Wyvern Scale (`mn3_2_quarry_pad_wyvern_scale.jpg`)
# ==============================================================================================
def render_2_quarry_pad_wyvern_scale(cache, palettes, wyverns, samples: int) -> dict[str, Any]:
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_caches(sc)
    col = bpy.data.collections.new("QuarryPadWyvernScale")
    sc.collection.children.link(col)
    mats = palettes["megamine"]
    asm = mk.MicroAssembler(cache, collection=col, mat_overrides=mats)

    w_tris = compose_openpit_megamine_world(col, asm, mats, wyverns)

    # Extra crisp foreground `industrial_heavy` hardware right along the cliff-edge pad apron (pad-local coords!)
    pad_m = Matrix.Translation(Vector((-44.0, -48.0, 18.0))) @ Euler((0.0, 0.0, math.radians(136.0)), "XYZ").to_matrix().to_4x4()
    asm.stamp("mk_deck_strobe_bollard", loc=tuple(pad_m @ Vector((-12.2, +5.5, 0.02))), scale=1.20)
    asm.stamp("mk_deck_strobe_bollard", loc=tuple(pad_m @ Vector((-12.2, -9.5, 0.02))), scale=1.20)
    asm.stamp("mk_switchgear_box", loc=tuple(pad_m @ Vector((-14.2, +6.5, 0.0))), rot_deg=(0.0, 0.0, 136.0 + 90.0), scale=1.15)
    asm.stamp("mk_int_grate_trench_4m", loc=tuple(pad_m @ Vector((-7.5, +4.2, 0.04))), rot_deg=(0.0, 0.0, 136.0), scale=1.25)

    lcol = bpy.data.collections.new("ScaleLights")
    sc.collection.children.link(lcol)
    add_openpit_lighting(sc, lcol, close_pad=True)

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.12)
    # Camera placed cleanly INSIDE the cantilevered 32m cliffside pad deck (5.4m in front of rear blast deflectors!)
    # looking past the parked Wyvern V4.5 (full fuselage + deployed landing gear + PAD 01 deck!) & Pipe-Carrier
    # Trusses straight across the open terraced quarry chasm at the 84m Excavator Bridge, 52m Crusher & Skip-Hoist!
    cam_eye = pad_m @ Vector((-10.8, +9.6, 2.55))
    set_camera(sc, eye=tuple(cam_eye), target=(+10.0, +14.0, 17.5), lens=20.0)
    out = os.path.join(OUT_DIR, "mn3_2_quarry_pad_wyvern_scale.jpg")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)

    st = asm.stats()
    st["wyvern_tris"] = w_tris
    st["elapsed_s"] = round(time.time() - t0, 2)
    print(f"[preview_mine_v3] [2/4] Saved {out} in {st['elapsed_s']}s | {st}", flush=True)
    return st


# ==============================================================================================
# 6. SHOT 3: Soaring 24m Navigable Subterranean Bore Cavern (`mn3_3_subterranean_bore_cavern_interior.jpg`)
# ==============================================================================================
def compose_subterranean_cavern_dressing(
    asm: mk.MicroAssembler,
    *,
    include_foreground_desk: bool = True,
) -> None:
    """Dresses the 48m x 30m x 24m Subterranean Plasma-Bore Cavern with `industrial_heavy`
    Valve-Manifold Decks, Pipe-Manifold Walls, Hazard Airlocks, Smelter Flood Banks & Mining Terminals."""
    # Hero 48m x 30m x 24m navigable Deep-Core Subterranean Plasma-Bore Cavern shell!
    asm.stamp("mn3_subterranean_bore_cavern_48m", loc=(0.0, 0.0, 0.0))

    # Concentrated `industrial_heavy` dressing along both cavern walls & upper catwalks (Z = 6.2m)!
    for sx in (-1.0, 1.0):
        wrot = 90.0 if sx < 0 else -90.0
        asm.stamp("mk_armor_panel_4m__industrial_heavy", loc=(sx * 12.2, -9.8, 0.0), rot_deg=(0.0, 0.0, wrot), scale=1.18)
        asm.stamp("mk_armor_panel_4m__industrial_heavy", loc=(sx * 12.2, +5.2, 0.0), rot_deg=(0.0, 0.0, wrot), scale=1.18)
        asm.stamp("mk_maint_balcony_4m__industrial_heavy", loc=(sx * 11.4, -2.0, 6.2), rot_deg=(0.0, 0.0, wrot), scale=1.12)
        asm.stamp("mk_maint_balcony_4m__industrial_heavy", loc=(sx * 11.4, +12.5, 6.2), rot_deg=(0.0, 0.0, wrot), scale=1.12)
        asm.stamp("mk_floodlight_bank__industrial_heavy", loc=(sx * 9.8, -6.5, 6.28), rot_deg=(0.0, 0.0, wrot), scale=1.08)
        asm.stamp("mk_floodlight_bank__industrial_heavy", loc=(sx * 9.8, +12.5, 6.28), rot_deg=(0.0, 0.0, wrot), scale=1.08)
        asm.stamp("mk_warren_truss_4m__industrial_heavy", loc=(sx * 10.6, +2.0, 13.4), rot_deg=(0.0, 0.0, 90.0), scale=(1.75, 1.0, 1.05))
        asm.stamp("mk_pendant_cage_lamp", loc=(sx * 6.4, -4.0, 17.6), scale=1.45)
        asm.stamp("mk_pendant_cage_lamp", loc=(sx * 6.4, +11.0, 17.6), scale=1.45)

    # Right-flank Hazard Airlock Portal & industrial pipe chase bays
    asm.stamp("mk_int_bulkhead_frame__industrial_heavy", loc=(+12.2, +1.5, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=1.18)
    asm.stamp("mk_switchgear_box", loc=(-10.2, +11.2, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=1.22)
    asm.stamp("mk_int_pipe_chase_bay", loc=(+11.6, -5.2, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=1.15)
    asm.stamp("mk_holo_sign_housing", loc=(-10.8, +13.0, 8.8), rot_deg=(0.0, 0.0, 90.0), scale=1.45)
    asm.stamp("mk_deck_strobe_bollard", loc=(-6.2, -3.2, 0.0), scale=1.15)
    asm.stamp("mk_deck_strobe_bollard", loc=(+6.2, -3.2, 0.0), scale=1.15)

    # Catwalk secondary bore-monitoring terminal on right elevated gallery (Z = 6.28m)
    asm.stamp("mn3_ore_console_ind", loc=(+9.9, +4.2, 6.28), rot_deg=(0.0, 0.0, 90.0), scale=0.84)

    if include_foreground_desk:
        # Foreground `industrial_heavy` Deep-Core Mining Terminal (`MIN-04` + `PWR-07` + `ENG-02`) + matte chair!
        asm.stamp("mn3_mining_console_ind", loc=(-6.4, -9.2, 0.0), rot_deg=(0.0, 0.0, -36.0), scale=1.04)
        asm.stamp("mk_int_ergo_chair", loc=(-5.55, -10.15, 0.0), rot_deg=(0.0, 0.0, 148.0), scale=1.04)
        asm.stamp("mk_floodlight_bank__industrial_heavy", loc=(+6.8, -10.6, 0.0), rot_deg=(0.0, 0.0, +42.0), scale=1.12)


def add_cavern_lighting(
    sc: bpy.types.Scene,
    lcol: bpy.types.Collection,
    *,
    hide_glossy: bool = False,
) -> None:
    """Dramatic subterranean bore lighting: electric-cyan plasma column + geothermal amber crystal veins
    vs. warm industrial high-bay work floods and moody dark basalt depth!"""
    set_atmospheric_world(
        sc,
        horizon_rgb=(0.012, 0.020, 0.032),
        zenith_rgb=(0.008, 0.014, 0.024),
        ground_rgb=(0.012, 0.010, 0.010),
        strength=0.18,
    )
    # Intense electric-cyan plasma-bore beam radiance illuminating arch ribs, collar & jagged rock walls!
    add_light(lcol, "CavPlasmaMid", "POINT", (0.0, 4.0, 2.2), energy=19000.0, color=(0.06, 0.84, 1.00), size=2.2, hide_glossy=hide_glossy)
    add_light(lcol, "CavPlasmaPit", "POINT", (0.0, 4.0, -7.5), energy=38000.0, color=(0.06, 0.80, 1.00), size=3.6, hide_glossy=hide_glossy)
    add_light(lcol, "CavPitDeepAmber", "POINT", (0.0, 4.0, -14.5), energy=34000.0, color=(1.00, 0.38, 0.04), size=4.2, hide_glossy=hide_glossy)

    # Rich warm geothermal amber + cool cyan crystal vein bounce pools along both basalt cavern walls!
    vein_lights = [
        ("VeinL1", (-11.2, -10.0,  4.2),  3400.0, (1.00, 0.42, 0.04)),
        ("VeinL2", (-11.4,  +1.5,  5.2),  4200.0, (0.06, 0.86, 1.00)),
        ("VeinL3", (-11.4, +11.0, 10.5),  4800.0, (1.00, 0.44, 0.06)),
        ("VeinR1", (+11.2,  -6.0,  9.2),  4400.0, (1.00, 0.44, 0.04)),
        ("VeinR2", (+11.4,  +3.2,  4.6),  3800.0, (1.00, 0.42, 0.04)),
        ("VeinR3", (+11.4, +11.5, 10.2),  4600.0, (0.06, 0.86, 1.00)),
        ("VeinFar", ( 0.0, +19.5, 10.8),  6800.0, (1.00, 0.46, 0.06)),
    ]
    for nm, loc, en, col_rgb in vein_lights:
        add_light(lcol, nm, "POINT", loc, energy=en, color=col_rgb, size=2.6, hide_glossy=hide_glossy)

    # Focused moody industrial high-bay work pools (restrained so dark basalt shadows & glowing veins POP!)
    for hy, en, col_rgb in (
        (-10.0, 1900.0, (1.00, 0.76, 0.40)),
        ( +4.0, 2900.0, (0.76, 0.90, 1.00)),
        (+15.0, 2200.0, (1.00, 0.72, 0.36)),
    ):
        add_light(lcol, f"CavHighBay_{hy}", "AREA", (0.0, hy, 18.2), energy=en, color=col_rgb, size=6.5, size_y=4.0, hide_glossy=hide_glossy)

    # Subtle subterranean dust haze inside the cavern vault so the plasma beam & ribs gain dramatic depth!
    add_mist_box(
        lcol,
        center=(0.0, 6.0, 6.0),
        size=(44.0, 62.0, 46.0),
        color=(0.18, 0.36, 0.48),
        density=0.0014,
        anisotropy=0.68,
    )


def render_3_subterranean_bore_cavern(cache, palettes, wyverns, samples: int) -> dict[str, Any]:
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_caches(sc)
    col = bpy.data.collections.new("SubterraneanBoreCavern")
    sc.collection.children.link(col)
    mats = palettes["cavern"]
    asm = mk.MicroAssembler(cache, collection=col, mat_overrides=mats)

    compose_subterranean_cavern_dressing(asm, include_foreground_desk=True)

    # Also place the Cantilevered Bore Control Overlook high on the rear alcove for architectural completeness
    asm.stamp("mn3_bore_control_overlook_20m", loc=(0.0, -21.0, 7.6), rot_deg=(0.0, 0.0, 0.0))

    lcol = bpy.data.collections.new("CavernLights")
    sc.collection.children.link(lcol)
    add_cavern_lighting(sc, lcol, hide_glossy=False)
    # Local warm task fill on foreground `MIN-04` Mining Control Desk & matte ergonomic chair
    add_light(lcol, "ForeDeskKey", "AREA", (-4.8, -11.8, 3.8), energy=1450.0, color=(1.00, 0.80, 0.48), size=2.8, size_y=1.8)

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.12)
    # Dramatic low wide shot from the foreground cavern deck past the `MIN-04` Mining Terminal,
    # capturing the entire 24m soaring basalt vault, 5 bolted arch ribs, glowing cyan/amber crystal veins,
    # central glowing plasma-bore shaft, yellow-railed catwalks & overhead gantry crane!
    set_camera(sc, eye=(-6.8, -16.8, 2.75), target=(0.5, 6.5, 6.8), lens=18.5)
    out = os.path.join(OUT_DIR, "mn3_3_subterranean_bore_cavern_interior.jpg")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)

    st = asm.stats()
    st["elapsed_s"] = round(time.time() - t0, 2)
    print(f"[preview_mine_v3] [3/4] Saved {out} in {st['elapsed_s']}s | {st}", flush=True)
    return st


# ==============================================================================================
# 7. SHOT 4: Cantilevered Bore Control Bridge Overlook (`mn3_4_bore_control_bridge_overlook.jpg`)
# ==============================================================================================
def render_4_bore_control_bridge_overlook(cache, palettes, wyverns, samples: int) -> dict[str, Any]:
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_caches(sc)
    col = bpy.data.collections.new("BoreControlOverlook")
    sc.collection.children.link(col)
    bmats = palettes["bridge"]
    cmats = palettes["cavern"]
    basm = mk.MicroAssembler(cache, collection=col, mat_overrides=bmats)
    casm = mk.MicroAssembler(cache, collection=col, mat_overrides=cmats)

    # 1. Hero 20m x 12m x 6m Cantilevered Subterranean Bore Operations Bridge perched at Z = +7.6m!
    bx, by, bz = 0.0, -21.0, 7.6
    basm.stamp("mn3_bore_control_overlook_20m", loc=(bx, by, bz), rot_deg=(0.0, 0.0, 0.0))

    # 2. Foreground Caged `industrial_heavy` Mining Control Desks (`MIN-04`/`PWR-07`/`ENG-02`/`REF-15`) + Matte Chairs!
    # Left forward window-side Mining Control Desk (`MIN-04` + `PWR-07` + `ENG-02`)
    basm.stamp("mn3_mining_console_ind", loc=(bx - 4.4, by + 2.8, bz), rot_deg=(0.0, 0.0, -24.0), scale=0.96)
    basm.stamp("mk_int_ergo_chair", loc=(bx - 3.9, by + 1.75, bz), rot_deg=(0.0, 0.0, 158.0), scale=0.98)
    # Right forward window-side Ore-Processing Desk (`REF-15` + `MIN-04` + `ENG-02`)
    basm.stamp("mn3_ore_console_ind", loc=(bx + 4.4, by + 2.8, bz), rot_deg=(0.0, 0.0, +24.0), scale=0.96)
    basm.stamp("mk_int_ergo_chair", loc=(bx + 3.9, by + 1.75, bz), rot_deg=(0.0, 0.0, -158.0), scale=0.98)
    # Center-low forward supervisor tactical console (leaves panoramic view straight down to bore shaft wide open!)
    basm.stamp("mn3_mining_console_ind", loc=(bx + 0.0, by + 3.35, bz), rot_deg=(0.0, 0.0, 0.0), scale=0.88)
    basm.stamp("mk_int_ergo_chair", loc=(bx + 0.0, by + 2.30, bz), rot_deg=(0.0, 0.0, 180.0), scale=0.94)
    # Mid-left supervisor desk angled sharply toward camera so crisp MIN-04/PWR-07/ENG-02 screens shine!
    basm.stamp("mn3_mining_console_ind", loc=(bx - 5.9, by - 0.35, bz), rot_deg=(0.0, 0.0, -58.0), scale=0.94)
    basm.stamp("mk_int_ergo_chair", loc=(bx - 4.95, by - 0.95, bz), rot_deg=(0.0, 0.0, 124.0), scale=0.96)

    # Flanking `industrial_heavy` Pipe-Manifold Walls, Caged Thermal Windows & Overhead Smelter Flood Banks!
    basm.stamp("mk_armor_panel_4m__industrial_heavy", loc=(bx - 9.75, by - 2.6, bz), rot_deg=(0.0, 0.0, 90.0), scale=0.96)
    basm.stamp("mk_armor_panel_4m__industrial_heavy", loc=(bx + 9.75, by + 2.2, bz), rot_deg=(0.0, 0.0, -90.0), scale=0.96)
    for fx in (-5.4, +5.4):
        basm.stamp("mk_floodlight_bank__industrial_heavy", loc=(bx + fx, by + 3.4, bz + 5.25), rot_deg=(0.0, 180.0, 0.0), scale=0.76)

    # 3. Full Soaring 48m x 30m x 24m Subterranean Plasma-Bore Cavern Directly Below & Outside the Panoramic Glass!
    compose_subterranean_cavern_dressing(casm, include_foreground_desk=False)

    # 4. Lighting: EVERY SINGLE interior & cavern light uses `hide_glossy=True` so ZERO light orbs appear on glass!
    lcol = bpy.data.collections.new("BridgeOverlookLights")
    sc.collection.children.link(lcol)
    add_cavern_lighting(sc, lcol, hide_glossy=True)

    # Moody dark-industrial bridge interior lighting (100% hide_glossy=True -> crystal-clear glass!)
    for cx in (-4.4, 0.0, +4.4):
        for cy in (-1.8, +2.2):
            add_light(lcol, f"BrCeil_{cx}_{cy}", "AREA", (bx + cx, by + cy, bz + 5.25),
                      energy=320.0, color=(0.72, 0.88, 1.00), size=2.4, size_y=2.0, hide_glossy=True)
    add_light(lcol, "BrWarmLeft", "POINT", (bx - 5.2, by + 0.8, bz + 2.7), energy=480.0, color=(1.00, 0.68, 0.30), size=1.4, hide_glossy=True)
    add_light(lcol, "BrWarmRight", "POINT", (bx + 5.2, by + 1.4, bz + 2.7), energy=450.0, color=(1.00, 0.72, 0.36), size=1.4, hide_glossy=True)
    add_light(lcol, "BrConsoleFill", "POINT", (bx + 0.0, by + 0.6, bz + 3.0), energy=340.0, color=(0.78, 0.92, 1.00), size=1.2, hide_glossy=True)

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.12)
    # Camera inside the cantilevered Bore Operations Bridge looking past the foreground `MIN-04`/`PWR-07`
    # control desks & matte chairs straight out and DOWN through crystal-clear canted panoramic glass
    # onto the glowing plasma-bore emitter column, cavernous rock ribs & glowing amber/cyan crystal veins!
    set_camera(sc, eye=(bx - 3.1, by - 2.35, bz + 2.85), target=(0.6, 4.5, 5.2), lens=18.2)
    out = os.path.join(OUT_DIR, "mn3_4_bore_control_bridge_overlook.jpg")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)

    st = basm.stats()
    st["cavern_instances"] = casm.stats()["instances"]
    st["elapsed_s"] = round(time.time() - t0, 2)
    print(f"[preview_mine_v3] [4/4] Saved {out} in {st['elapsed_s']}s | {st}", flush=True)
    return st


# ==============================================================================================
# Main CLI Entrypoint
# ==============================================================================================
def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=96)
    ap.add_argument("--shots", nargs="*", type=int, default=[1, 2, 3, 4])
    ap.add_argument("--skip-export", action="store_true")
    return ap.parse_args(argv)


def main() -> None:
    t_all = time.time()
    args = parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # 1. Build 3 cohesive deep-core mining material palettes (megamine / cavern / bridge)
    palettes = {
        "megamine": mn3.build_mine_v3_materials("megamine"),
        "cavern": mn3.build_mine_v3_materials("cavern"),
        "bridge": mn3.build_mine_v3_materials("bridge"),
    }

    # 2. Build (and optionally export) all 10 Deep-Core Mining v3 GLB modules + manifest!
    export_dir = None if args.skip_export else OUT_DIR
    cache, manifest = mn3.build_mine_v3_kit_cache(
        palettes["megamine"], export_dir=export_dir, verbose=True,
    )

    # 3. Build all 8 `industrial_heavy` `micro_kit_variants` + complementary `micro_kit` parts + mining desks!
    cache.update(mn3.build_industrial_heavy_variants_cache(palettes["megamine"], verbose=True))
    cache.update(mk.build_micro_kit_cache(palettes["megamine"], part_ids=EXTRA_MK_PARTS, verbose=False))
    cache["mn3_mining_console_ind"] = build_mining_console_mesh(
        "mn3_mining_console_ind", ("deep_core_bore", "reactor_core", "hull_diag"), palettes["bridge"],
    )
    cache["mn3_ore_console_ind"] = build_mining_console_mesh(
        "mn3_ore_console_ind", ("ore_refinery", "deep_core_bore", "hull_diag"), palettes["bridge"],
    )

    # 4. Load real sculpted 171k-tri Wyvern V4.5 + 5 deployed landing gear GLBs
    wyverns = WyvernMiningCache()

    dispatch = {
        1: render_1_openpit_megamine_hero,
        2: render_2_quarry_pad_wyvern_scale,
        3: render_3_subterranean_bore_cavern,
        4: render_4_bore_control_bridge_overlook,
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
    rpath = os.path.join(OUT_DIR, "mine_v3_render_report.json")
    with open(rpath, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    print(f"[preview_mine_v3] ALL DONE in {report['total_elapsed_s']}s | Report: {rpath}", flush=True)


if __name__ == "__main__":
    main()

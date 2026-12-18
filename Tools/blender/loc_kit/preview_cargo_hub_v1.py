"""Intermodal Freight Spaceport & Heavy Cargo Distribution Hub v1 Preview (`preview_cargo_hub_v1.py`).

Builds & exports all 10 intermodal Cargo Hub v1 GLB modules (`cargo_hub_v1_kit.py`),
loads `industrial_heavy` & `core_luxury` `micro_kit_variants` + complementary `micro_kit`
parts + our real sculpted 171k-tri Wyvern V4.5 (with all 5 deployed landing gear GLBs!),
and renders 4 dramatic 1600x900 96-sample Cycles OptiX GPU showcase shots into
`SourceAssets/generated/loc_kit/cargo_hub_v1/`:

  1. cg1_1_intermodal_cargo_port_hero.jpg     — Golden-Dusk Wide Aerial Hero Vista of the 340m Coastal Freight Spaceport
  2. cg1_2_loading_berth_wyvern_scale.jpg     — Low-Angle Cargo Deck Scale: Wyvern V4.5 under 48m Cantilever Port Crane
  3. cg1_3_sorting_warehouse_interior.jpg     — Soaring 16m Automated Freight Sorting Warehouse Interior + Wyvern Outside
  4. cg1_4_dispatch_control_tower_interior.jpg — Cantilevered Port Dispatch Control Room (hide_glossy=True) + LOG-09/PRT-03

ALWAYS run on live NVIDIA L4 GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_cargo_hub_v1.py \\
      --sync-out SourceAssets/generated/loc_kit/cargo_hub_v1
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

from loc_kit import cargo_hub_v1_kit as cg1  # noqa: E402
from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402

OUT_DIR = cg1.CG1_OUT_DIR

EXTRA_MK_PARTS: list[str] = [
    "mk_ibeam_column_4m",
    "mk_diag_blast_brace_4m",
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
# 1. Real Sculpted 171k-Tri Wyvern V4.5 + All 5 Deployed Landing Gear GLBs
# ==============================================================================================
class WyvernFreighterCache:
    """Imports `SourceAssets/generated/ship_v4/ship.glb` + all 5 deployed landing gear GLBs once,
    applies crisp commercial-freight aerospace livery PBR (weathered ivory/slate/amber),
    and grounds cleanly at Z = 0.0."""

    def __init__(self) -> None:
        self._parts: list[tuple[bpy.types.Mesh, Matrix]] | None = None
        self.tris: int = 0

    def _get_mat(self, slot_name: str) -> bpy.types.Material:
        key = f"CG1_Wyvern_{slot_name}"
        existing = bpy.data.materials.get(key)
        if existing is not None:
            return existing
        s = slot_name.lower().split(".")[0]
        if s == "hull_primary":
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.74, 0.76, 0.78), climate="temperate", climate_amount=0.04,
                wealth=0.88, wear=0.22, uv_scale=0.65, triplanar=True, rough_bias=-0.06, metallic_override=0.38, bump_strength=0.22,
            )
        if s in ("hull_secondary", "interior_panel"):
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.18, 0.28, 0.38), climate="temperate", climate_amount=0.04,
                wealth=0.86, wear=0.24, uv_scale=0.72, triplanar=True, rough_bias=-0.04, metallic_override=0.66, bump_strength=0.26,
            )
        if s == "hull_accent":
            return pbr.get_layered_material(
                key, "painted_steel", tint=(0.92, 0.48, 0.06), climate="none", climate_amount=0.0,
                wealth=0.88, wear=0.20, uv_scale=0.80, triplanar=True, rough_bias=-0.04, metallic_override=0.22, bump_strength=0.24,
            )
        if s in ("armor_dark", "hull_trim", "hull_trim_sheet", "decal_dark", "interior_dark", "machinery"):
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.12, 0.14, 0.17), climate="none", climate_amount=0.0,
                wealth=0.86, wear=0.24, uv_scale=0.85, triplanar=True, rough_bias=0.02, metallic_override=0.84, bump_strength=0.28,
            )
        if s == "metal_bare":
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.70, 0.74, 0.78), climate="none", climate_amount=0.0,
                wealth=0.95, wear=0.10, uv_scale=1.10, triplanar=True, rough_bias=-0.22, metallic_override=0.94, bump_strength=0.16,
            )
        if s in ("metal_dark", "floor_grate"):
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.15, 0.17, 0.20), climate="none", climate_amount=0.0,
                wealth=0.86, wear=0.24, uv_scale=1.0, triplanar=True, rough_bias=-0.04, metallic_override=0.88, bump_strength=0.30,
            )
        if s == "glass":
            return cg1._make_visor_glass(key, tint=(0.015, 0.035, 0.055), emit_rgb=(0.98, 0.72, 0.30), emit_str=0.06)
        if s in ("seat_fabric", "rubber"):
            return pbr.get_layered_material(
                key, "canvas_tarp", tint=(0.08, 0.09, 0.10), climate="none", climate_amount=0.0,
                wealth=0.88, wear=0.18, uv_scale=2.2, triplanar=True, rough_bias=0.24, metallic_override=0.0, bump_strength=0.26,
            )
        if s == "hazard":
            return pbr.get_layered_material(
                key, "painted_steel", tint=(0.96, 0.68, 0.06), climate="none", climate_amount=0.0,
                wealth=0.88, wear=0.20, uv_scale=1.0, triplanar=True, rough_bias=0.02, metallic_override=0.16, bump_strength=0.26,
            )
        if s == "engine_glow":
            return pbr.get_emissive_material(key, (0.16, 0.88, 1.00), strength=13.0)
        if s == "light_white":
            return pbr.get_emissive_material(key, (1.00, 0.94, 0.84), strength=12.0)
        if s == "light_red":
            return pbr.get_emissive_material(key, (1.00, 0.14, 0.06), strength=12.0)
        if s == "light_green":
            return pbr.get_emissive_material(key, (0.18, 0.96, 0.36), strength=12.0)
        return pbr.get_layered_material(
            key, "brushed_titanium", tint=(0.38, 0.42, 0.46), climate="none", climate_amount=0.0,
            wealth=0.86, wear=0.22, uv_scale=0.80, triplanar=True, metallic_override=0.70, bump_strength=0.24,
        )

    def _load(self) -> list[tuple[bpy.types.Mesh, Matrix]]:
        if self._parts is not None:
            return self._parts
        ship_dir = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v4")
        primary = os.path.join(ship_dir, "ship.glb")
        if not os.path.isfile(primary):
            print(f"[preview_cargo_hub_v1] WARNING: missing {primary}!", flush=True)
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
            f"[preview_cargo_hub_v1] Loaded Wyvern V4.5 + 5 Gear GLBs: "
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
        tag: str = "WyvernFreighter",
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
# 2. Custom `LOG-09` / `PRT-03` / `NAV-01` / `ENG-02` Dispatch & Manifest Console Variants
# ==============================================================================================
def build_manifest_console_industrial(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """Industrial Heavy Freight Manifest Desk showing LOG-09 + PRT-03 + ENG-02 screens."""
    b = cg1.CargoHubBuilder("cg1_manifest_console_ind")
    b.include_part(cg1.mkv.build_console_industrial_heavy)
    for sx, sy, sz, sw, sh, yaw, tile in (
        (-0.68, 0.148, 1.18, 0.62, 0.44, math.radians(-18), "cargo_manifest"),
        ( 0.00, 0.208, 1.20, 0.70, 0.48, 0.0,               "flight_departures"),
        (+0.68, 0.148, 1.18, 0.62, 0.44, math.radians(+18), "hull_diag"),
    ):
        b.push_xform(Matrix.Translation(Vector((sx, sy, sz))) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(math.radians(-10), 4, "X"))
        b.atlas_quad((0.0, -0.010, 0.0), sw, sh, atlas="ui", region=tile, facing="-Y")
        b.pop_xform()
    return b.finish(mats)


def build_dispatch_console_luxury(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """Core Luxury Port Supervisor Dispatch Desk showing LOG-09 + NAV-01 + PRT-03 screens."""
    b = cg1.CargoHubBuilder("cg1_dispatch_console_lux")
    b.include_part(cg1.mkv.build_console_core_luxury)
    for sx, sy, sz, sw, sh, yaw, tile in (
        (-0.68, 0.148, 1.18, 0.62, 0.44, math.radians(-18), "cargo_manifest"),
        ( 0.00, 0.208, 1.20, 0.70, 0.48, 0.0,               "nav_starchart"),
        (+0.68, 0.148, 1.18, 0.62, 0.44, math.radians(+18), "flight_departures"),
    ):
        b.push_xform(Matrix.Translation(Vector((sx, sy, sz))) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(math.radians(-10), 4, "X"))
        b.atlas_quad((0.0, -0.010, 0.0), sw, sh, atlas="ui", region=tile, facing="-Y")
        b.pop_xform()
    return b.finish(mats)


# ==============================================================================================
# 3. Cycles OptiX GPU, Camera, Lights (`hide_glossy`), World & Coastal-Industrial Harbor Terrain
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
    exposure: float = 0.05,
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
    cam_data = bpy.data.cameras.new("CG1Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.12
    cam_data.clip_end = 6000.0
    cam_obj = bpy.data.objects.new("CG1Cam", cam_data)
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


def set_coastal_dusk_world(
    scene: bpy.types.Scene,
    horizon_rgb: tuple[float, float, float] = (0.72, 0.52, 0.36),
    mid_rgb: tuple[float, float, float] = (0.28, 0.36, 0.48),
    zenith_rgb: tuple[float, float, float] = (0.06, 0.11, 0.20),
    ground_rgb: tuple[float, float, float] = (0.05, 0.07, 0.09),
    strength: float = 0.95,
) -> None:
    """Crisp overcast/golden-dusk coastal-industrial sky with subtle cloud banding."""
    world = bpy.data.worlds.new("CG1World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Soft cloud wisps high in the sky
    mp_c = nt.nodes.new("ShaderNodeMapping")
    mp_c.inputs["Scale"].default_value = (1.6, 1.6, 5.5)
    nt.links.new(tc.outputs["Generated"], mp_c.inputs["Vector"])
    n_cl = nt.nodes.new("ShaderNodeTexNoise")
    n_cl.inputs["Scale"].default_value = 3.2
    n_cl.inputs["Detail"].default_value = 6.0
    n_cl.inputs["Roughness"].default_value = 0.62
    nt.links.new(mp_c.outputs["Vector"], n_cl.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*ground_rgb, 1.0)
    e1 = ramp.color_ramp.elements.new(0.28)
    e1.color = (*horizon_rgb, 1.0)
    e2 = ramp.color_ramp.elements.new(0.56)
    e2.color = (*mid_rgb, 1.0)
    ramp.color_ramp.elements[3].position = 0.90
    ramp.color_ramp.elements[3].color = (*zenith_rgb, 1.0)

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.18
    mr.inputs["From Max"].default_value = 0.68
    mr.clamp = True
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])

    # Blend subtle warm-lit coastal overcast cloud wisps
    cl_fac = pbr._math(
        nt, "MULTIPLY",
        pbr._map_range(nt, n_cl.outputs["Fac"], 0.46, 0.80, 0.0, 0.40, interp="SMOOTHSTEP"),
        pbr._map_range(nt, sep.outputs["Z"], 0.04, 0.36, 0.0, 1.0, interp="SMOOTHSTEP"),
        use_clamp=True,
    )
    sky_col = pbr._mix_rgba(nt, "MIX", cl_fac, ramp.outputs["Color"], (0.86, 0.72, 0.58))
    nt.links.new(sky_col, bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_mist_box(
    collection: bpy.types.Collection,
    center=(0.0, 60.0, 26.0),
    size=(1900.0, 1900.0, 260.0),
    color=(0.56, 0.62, 0.68),
    density: float = 0.00024,
    anisotropy: float = 0.56,
) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    mesh = bpy.data.meshes.new("CG1_MistBox")
    bm.to_mesh(mesh)
    bm.free()
    mat = bpy.data.materials.new("CG1_MistMat")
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
    obj = bpy.data.objects.new("CG1_MistBox", mesh)
    obj.location = Vector(center)
    obj.scale = Vector(size)
    collection.objects.link(obj)
    return obj


def _make_harbor_water_mat(name: str = "CG1_HarborWater") -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.014, 0.036, 0.052, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.11
    bsdf.inputs["IOR"].default_value = 1.333
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.62)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n_swell = nt.nodes.new("ShaderNodeTexNoise")
    n_swell.inputs["Scale"].default_value = 0.065
    n_swell.inputs["Detail"].default_value = 6.0
    n_swell.inputs["Roughness"].default_value = 0.56
    nt.links.new(geom.outputs["Position"], n_swell.inputs["Vector"])

    n_chop = nt.nodes.new("ShaderNodeTexNoise")
    n_chop.inputs["Scale"].default_value = 0.42
    n_chop.inputs["Detail"].default_value = 8.0
    n_chop.inputs["Roughness"].default_value = 0.62
    nt.links.new(geom.outputs["Position"], n_chop.inputs["Vector"])

    bm1 = nt.nodes.new("ShaderNodeBump")
    bm1.inputs["Strength"].default_value = 0.34
    bm1.inputs["Distance"].default_value = 0.45
    nt.links.new(n_swell.outputs["Fac"], bm1.inputs["Height"])

    bm2 = nt.nodes.new("ShaderNodeBump")
    bm2.inputs["Strength"].default_value = 0.24
    bm2.inputs["Distance"].default_value = 0.14
    nt.links.new(n_chop.outputs["Fac"], bm2.inputs["Height"])
    nt.links.new(bm1.outputs["Normal"], bm2.inputs["Normal"])

    nt.links.new(bm2.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_coastal_rock_mat(name: str = "CG1_CoastalRock") -> bpy.types.Material:
    return cg1._make_world_triplanar_pbr(
        name, "cliff_rock",
        tint=(0.24, 0.26, 0.28),
        macro_scale=0.018, detail_scale=0.09, detail_blend=0.50,
        metallic=0.0, rough_lo=0.68, rough_hi=0.95,
        bump_strength=1.05, bump_distance=0.45, streak_amount=0.22,
        ao_distance=4.0, ao_strength=0.62, edge_wear=0.14, is_metal=False,
    )


def _add_box_obj(
    col: bpy.types.Collection,
    name: str,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat: bpy.types.Material,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel_w: float = 0.0,
) -> bpy.types.Object:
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


def build_coastal_harbor_environment(col: bpy.types.Collection, mats: dict[str, bpy.types.Material], z_off: float = 0.0) -> None:
    """Deep industrial harbor water basin, seawall freight quay embankment, and rugged coastal headlands."""
    # 1. Expansive dark shimmering harbor water plane at Z = -5.8m + z_off
    water_z = -5.8 + z_off
    bm_w = bmesh.new()
    bmesh.ops.create_grid(bm_w, x_segments=16, y_segments=16, size=1800.0)
    w_mesh = bpy.data.meshes.new("CG1_HarborWaterMesh")
    bm_w.to_mesh(w_mesh)
    bm_w.free()
    w_mesh.shade_smooth()
    w_mesh.materials.append(_make_harbor_water_mat())
    w_obj = bpy.data.objects.new("CG1_HarborWater", w_mesh)
    w_obj.location = Vector((0.0, -40.0, water_z))
    col.objects.link(w_obj)

    # 2. Rugged Coastal Basalt Headlands behind the port (Y > +145m) & Harbor Breakwater Ridges!
    nx, ny = 140, 140
    xs = np.linspace(-1100.0, 1100.0, nx)
    ys = np.linspace(-350.0, 1150.0, ny)
    xx, yy = np.meshgrid(xs, ys)

    h = np.zeros_like(xx)
    for freq, amp, ph in ((0.0045, 1.0, 0.6), (0.011, 0.52, 2.1), (0.025, 0.26, 3.9), (0.052, 0.14, 5.2)):
        n1 = np.sin(xx * freq + ph) * np.cos(yy * freq * 1.12 - ph * 0.65)
        n2 = np.cos((xx * 0.74 + yy * 0.67) * freq * 1.22 + ph) * np.sin((xx * 0.58 - yy * 0.81) * freq * 0.94)
        ridge = np.clip(1.0 - np.abs(n1 * 0.55 + n2 * 0.45), 0.0, 1.0) ** 2.0
        h += amp * ridge

    # Keep Y < 130m submerged harbor basin; rise coastal headlands smoothly behind Y = 175m
    rear_headland = np.clip((yy - 165.0) / 480.0, 0.0, 1.0) ** 1.35
    flank_headland = np.clip((np.abs(xx) - 240.0) / 460.0, 0.0, 1.0) ** 1.40 * np.clip((yy + 80.0) / 260.0, 0.0, 1.0)
    m_mask = np.clip(np.maximum(rear_headland, flank_headland * 0.68), 0.0, 1.0)
    zz = -14.0 + m_mask * (84.0 * h + 22.0) + z_off
    # Flat reclaimed harbor embankment shelf behind quay wall (`Y = -8..+152m, X = -170..+170m`)
    quay_mask = np.exp(-((xx / 172.0) ** 8)) * np.exp(-(((yy - 70.0) / 84.0) ** 8))
    zz = zz * (1.0 - quay_mask) + (-0.65 + z_off) * quay_mask

    bm_t = bmesh.new()
    verts = [[bm_t.verts.new((float(xx[j, i]), float(yy[j, i]), float(zz[j, i]))) for i in range(nx)] for j in range(ny)]
    for j in range(ny - 1):
        for i in range(nx - 1):
            bm_t.faces.new([verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]])
    t_mesh = bpy.data.meshes.new("CG1_CoastalTerrainMesh")
    bm_t.to_mesh(t_mesh)
    bm_t.free()
    t_mesh.shade_smooth()
    t_mesh.materials.append(_make_coastal_rock_mat())
    col.objects.link(bpy.data.objects.new("CG1_CoastalTerrain", t_mesh))

    # 3. Heavy Board-Formed Concrete Harbor Quay Seawall & Reclaimed `340m x 164m` Freight Terminal Apron!
    #    ZERO bare flat slabs: dual-scale scanned PBR concrete seawall + dark asphalt apron + recessed steel seams!
    apron_w, apron_d = 340.0, 160.0
    apron_cy = 68.0
    _add_box_obj(col, "CG1_QuaySeawallBase", (0.0, apron_cy, -5.2 + z_off), (apron_w + 4.0, apron_d + 4.0, 9.8),
                 mats["cg1_concrete_dark"], bevel_w=0.35)
    _add_box_obj(col, "CG1_ApronTarmac", (0.0, apron_cy, -0.35 + z_off), (apron_w, apron_d, 0.70),
                 mats["cg1_asphalt_deck"], bevel_w=0.14)

    # Architectural quay wall buttresses, expansion joint seams & yellow lane markings
    cb = cg1.CargoHubBuilder("CG1_QuayDetails")
    # Recessed expansion seams across the 340m freight apron
    for sx in range(-144, 150, 24):
        cb.box((float(sx), apron_cy, 0.015), (0.30, apron_d - 4.0, 0.03), "mk_steel_dark", bucket="raw")
    for sy in range(0, 145, 24):
        cb.box((0.0, float(sy), 0.015), (apron_w - 4.0, 0.30, 0.03), "mk_steel_dark", bucket="raw")
    # Crisp main central freight avenue yellow safety borders leading through the Customs Arch!
    for lx in (-9.6, +9.6):
        cb.hazard_stripe_band((lx, -10.5, 0.02), (lx, +112.0, 0.02), width=0.45, height=0.03, stripe_len=1.4)
    # Heavy waterfront quay seawall concrete coping beam + rubber marine fenders along Y = -12m!
    cb.chamfer_box((0.0, -12.2, -0.35), (apron_w + 4.0, 2.2, 1.35), cut=0.22, mat="cg1_concrete_brutalist", bucket="monolith")
    cb.hazard_stripe_band((-166.0, -11.4, 0.35), (+166.0, -11.4, 0.35), width=0.52, height=0.04, stripe_len=1.6)
    for bx in range(-156, 160, 16):
        if -42 <= bx <= 42:
            continue
        cb.chamfer_box((float(bx), -13.6, -3.5), (2.4, 1.4, 6.2), cut=0.22, mat="cg1_concrete_brutalist", bucket="monolith")
        cb.cylinder((float(bx), -14.3, -3.2), 0.42, 4.8, "cg1_rubber_fender", segs=12, bucket="smooth")
    # Continuous waterside crane bogie rails embedded flush along the quay apron (Y = -16.0 & Y = +1.0)
    for ry in (-16.0, +1.0):
        for off in (-0.42, +0.42):
            cb.ibeam((-112.0, ry + off, 0.08), (+112.0, ry + off, 0.08), 0.22, 0.16, mat="cg1_gunmetal_heavy", bucket="mech")
    q_obj = bpy.data.objects.new("CG1_QuayDetails", cb.finish(mats))
    q_obj.location = Vector((0.0, 0.0, z_off))
    col.objects.link(q_obj)


# ==============================================================================================
# 4. Shared 340m Intermodal Freight Spaceport Composer (Used for Shots 1 & 2)
# ==============================================================================================
def compose_340m_intermodal_port(
    col: bpy.types.Collection,
    cache: dict[str, bpy.types.Mesh],
    mats: dict[str, bpy.types.Material],
    wyverns: WyvernFreighterCache,
) -> tuple[mk.MicroAssembler, int]:
    """Composes the full 340m Coastal Intermodal Freight Spaceport with zero floating props."""
    asm = mk.MicroAssembler(cache, collection=col, mat_overrides=mats)
    build_coastal_harbor_environment(col, mats, z_off=0.0)

    # 1. ONE UNIFIED 76m x 44m Heavy Dual-Freighter Cargo Deck jutting over the deep harbor water!
    #    Zero split seam! Connects seamlessly to the concrete seawall quay at Y = -12m!
    deck_y = -34.0
    asm.stamp("cg1_unified_heavy_cargo_deck_76m", loc=(0.0, deck_y, 0.0), rot_deg=(0.0, 0.0, 0.0))

    # TWO Real Sculpted 171k-tri Wyvern V4.5s parked cleanly on deployed 5-part landing gear on twin PAD 01 berths!
    w_tris = 0
    w_tris += wyverns.place(col, (-18.5, deck_y - 1.5, 0.03), yaw_deg=-32.0, scale=1.0, tag="Wyvern_BerthA")
    w_tris += wyverns.place(col, (+18.5, deck_y - 1.5, 0.03), yaw_deg=+24.0, scale=1.0, tag="Wyvern_BerthB")

    # 2. THREE Towering 48m Cantilevered Ship-to-Shore Mag-Lift Port Cranes!
    #    Twin hero cranes on the quay rails arching directly over Berth A & Berth B, plus west auxiliary crane!
    asm.stamp("cg1_cantilever_port_crane_48m", loc=(-21.5, -7.5, 0.0), rot_deg=(0.0, 0.0, 0.0))
    asm.stamp("cg1_cantilever_port_crane_48m", loc=(+21.5, -7.5, 0.0), rot_deg=(0.0, 0.0, 0.0))
    asm.stamp("cg1_cantilever_port_crane_48m", loc=(-82.0, -7.5, 0.0), rot_deg=(0.0, 0.0, 0.0))

    # 3. Purpose-Sculpted 38m Canted Port Dispatch & Manifest Control Tower overlooking the entire harbor!
    asm.stamp("cg1_freight_dispatch_tower_38m", loc=(-46.0, +14.0, 0.0), rot_deg=(0.0, 0.0, -18.0))

    # 4. 28m Armored Orbital Freight Scanner & Customs Security Gate straddling the central freight avenue!
    asm.stamp("cg1_customs_inspection_arch_28m", loc=(0.0, +24.0, 0.0), rot_deg=(0.0, 0.0, 0.0))

    # 5. Towering 44m Automated Vertical Container Rack Vaults forming disciplined intermodal port blocks!
    for vx, vy, vyaw in (
        (-58.0, +46.0, 0.0),
        (-108.0, +46.0, 0.0),
        (+58.0, +46.0, 0.0),
        (+108.0, +46.0, 0.0),
        (-44.0, +106.0, 0.0),
        (+44.0, +106.0, 0.0),
        (+96.0, +106.0, 0.0),
        (-96.0, +106.0, 0.0),
    ):
        asm.stamp("cg1_automated_container_vault_44m", loc=(vx, vy, 0.0), rot_deg=(0.0, 0.0, vyaw))

    # Central rear Sorting Warehouse terminal building anchoring the avenue at Y = +108m
    asm.stamp("cg1_sorting_warehouse_interior_44m", loc=(0.0, +110.0, 0.0), rot_deg=(0.0, 0.0, 180.0))

    # 6. Continuous 240m Elevated Dual-Track Freight Mag-Rail Viaduct (`5 x 48m` seamless spans at Y = +74m)!
    for vx in (-96.0, -48.0, 0.0, +48.0, +96.0):
        asm.stamp("cg1_intermodal_magrail_viaduct_48m", loc=(vx, +74.0, 0.0), rot_deg=(0.0, 0.0, 0.0))

    # 7. Armored Bulk Cryo-Fluid & Pressurized Freight Manifold Bays flanking the waterfront!
    asm.stamp("cg1_bulk_cryo_transfer_bay_28m", loc=(+66.0, +4.0, 0.0), rot_deg=(0.0, 0.0, -90.0))
    asm.stamp("cg1_bulk_cryo_transfer_bay_28m", loc=(+116.0, +4.0, 0.0), rot_deg=(0.0, 0.0, -90.0))

    # 8. Rich Multi-Color ISO Freight Pod Staging Clusters grounded 100% solidly ON the concrete quay & apron (ZERO overhang!)
    for cx, cy, cyaw in (
        (-56.0, -2.5, 0.0),     # West quay staging solidly on concrete seawall apron (Y >= -11m!)
        (+48.0, -2.5, 0.0),     # East quay staging solidly on concrete seawall apron!
        (-28.0, +18.0, 0.0),
        (+28.0, +18.0, 0.0),
        (-28.0, +46.0, 0.0),
        (+28.0, +46.0, 0.0),
        (+82.0, +18.0, 90.0),
        (-74.0, +16.0, 0.0),
        (-134.0, +16.0, 0.0),
        (+134.0, +46.0, 0.0),
    ):
        asm.stamp("cg1_iso_freight_pod_cluster_16m", loc=(cx, cy, 0.0), rot_deg=(0.0, 0.0, cyaw))

    # 9. Concentrated `industrial_heavy` Micro-Kit Perimeter Dressing (Floodlights, Pipe Gantries, Strobes!)
    for fx, fy, fyaw in (
        (-36.0, -10.5, 25.0),
        (+36.0, -10.5, -25.0),
        (-14.0, +8.0, 15.0),
        (+14.0, +8.0, -15.0),
        (-42.0, +30.0, 0.0),
        (+42.0, +30.0, 0.0),
    ):
        asm.stamp("mk_floodlight_bank__industrial_heavy", loc=(fx, fy, 0.0), rot_deg=(0.0, 0.0, fyaw), scale=1.55)
    for bx in (-34.0, -12.0, +12.0, +34.0):
        asm.stamp("mk_deck_strobe_bollard", loc=(bx, -11.8, 0.36), scale=1.25)
    # Pipe-carrier trusses & cryo-sphere skids linking the Cryo Bay toward the quay!
    for px in (+48.0, +53.5):
        asm.stamp("mk_warren_truss_4m__industrial_heavy", loc=(px, -4.5, 4.6), rot_deg=(0.0, 0.0, 0.0), scale=(1.4, 1.1, 1.1))
    asm.stamp("mk_cryo_sphere_cluster", loc=(+48.0, +2.0, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=1.65)
    asm.stamp("mk_comms_dish_assembly__industrial_heavy", loc=(+96.0, +22.0, 0.0), rot_deg=(0.0, 0.0, -35.0), scale=1.6)

    return asm, w_tris


def setup_port_dusk_lighting(lcol: bpy.types.Collection, sc: bpy.types.Scene) -> None:
    """Crisp overcast/golden-dusk coastal-industrial sun + cool maritime sky fill + warm deck work floods."""
    set_coastal_dusk_world(
        sc,
        horizon_rgb=(0.82, 0.56, 0.36),
        mid_rgb=(0.28, 0.38, 0.52),
        zenith_rgb=(0.07, 0.13, 0.24),
        ground_rgb=(0.04, 0.06, 0.08),
        strength=0.92,
    )
    # Low crisp golden-dusk coastal sun raking across concrete piers, crane latticework & ISO container ribs!
    sun = add_light(lcol, "PortGoldenSun", "SUN", (-280, -170, 88), energy=5.4, color=(1.00, 0.78, 0.52), angle_deg=1.4)
    aim_light(sun, (0.0, 12.0, 6.0))
    # Cool overcast maritime sky bounce so shadowed concrete & steel stay legible and rich
    fill = add_light(lcol, "MaritimeSkyFill", "SUN", (220, -140, 150), energy=1.15, color=(0.56, 0.76, 1.00), angle_deg=8.0)
    aim_light(fill, (0.0, 10.0, 0.0))

    # Bright overhead work-flood lighting illuminating BOTH Wyvern V4.5 freighter berths, cranes & customs lane!
    sp_a = add_light(lcol, "BerthAFlood", "SPOT", (-22.0, -12.0, 26.0), energy=260000.0, color=(1.00, 0.90, 0.74), size=2.4, spot_deg=92.0)
    aim_light(sp_a, (-18.5, -35.5, 1.5))
    sp_b = add_light(lcol, "BerthBFlood", "SPOT", (+22.0, -12.0, 26.0), energy=260000.0, color=(1.00, 0.90, 0.74), size=2.4, spot_deg=92.0)
    aim_light(sp_b, (+18.5, -35.5, 1.5))
    sp_c = add_light(lcol, "CustomsFlood", "SPOT", (0.0, +4.0, 24.0), energy=210000.0, color=(0.82, 0.92, 1.00), size=2.2, spot_deg=88.0)
    aim_light(sp_c, (0.0, +24.0, 4.0))
    add_light(lcol, "VaultWarmWest", "POINT", (-58.0, +32.0, 16.0), energy=180000.0, color=(1.00, 0.74, 0.42), size=6.0)
    add_light(lcol, "VaultWarmEast", "POINT", (+58.0, +32.0, 16.0), energy=180000.0, color=(1.00, 0.74, 0.42), size=6.0)
    add_light(lcol, "DispatchCabGlow", "POINT", (-46.0, +10.0, 27.0), energy=48000.0, color=(1.00, 0.78, 0.44), size=3.5)
    add_mist_box(lcol, center=(0.0, 80.0, 28.0), size=(2100.0, 2100.0, 260.0), color=(0.58, 0.62, 0.68), density=0.00022, anisotropy=0.58)


# ==============================================================================================
# 5. SHOT 1: Wide Aerial Golden-Dusk Hero Vista (`cg1_1_intermodal_cargo_port_hero.jpg`)
# ==============================================================================================
def render_1_cargo_port_hero(cache, palettes, wyverns, samples: int) -> dict[str, Any]:
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_caches(sc)
    col = bpy.data.collections.new("CargoPortHero")
    sc.collection.children.link(col)
    mats = palettes["harbor_port"]

    asm, w_tris = compose_340m_intermodal_port(col, cache, mats, wyverns)

    lcol = bpy.data.collections.new("HeroLights")
    sc.collection.children.link(lcol)
    setup_port_dusk_lighting(lcol, sc)

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.06)
    set_camera(sc, eye=(-108.0, -138.0, 50.0), target=(4.0, 12.0, 13.0), lens=26.5)
    out = os.path.join(OUT_DIR, "cg1_1_intermodal_cargo_port_hero.jpg")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)

    st = asm.stats()
    st["wyvern_tris"] = w_tris
    st["elapsed_s"] = round(time.time() - t0, 2)
    print(f"[preview_cargo_hub_v1] [1/4] Saved {out} in {st['elapsed_s']}s | {st}", flush=True)
    return st


# ==============================================================================================
# 6. SHOT 2: Low-Angle Loading Berth Scale (`cg1_2_loading_berth_wyvern_scale.jpg`)
# ==============================================================================================
def render_2_loading_berth_scale(cache, palettes, wyverns, samples: int) -> dict[str, Any]:
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_caches(sc)
    col = bpy.data.collections.new("LoadingBerthScale")
    sc.collection.children.link(col)
    mats = palettes["harbor_port"]

    asm, w_tris = compose_340m_intermodal_port(col, cache, mats, wyverns)

    # Extra close-up foreground deck-side logistics storytelling props grounded 100% ON the 76m deck!
    asm.stamp("cg1_iso_freight_pod_cluster_16m", loc=(-33.5, -21.0, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=0.56)
    asm.stamp("mk_pipe_bundle_4m", loc=(-35.5, -36.0, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=1.25)
    asm.stamp("mk_deck_strobe_bollard", loc=(-33.5, -45.5, 0.0), scale=1.20)
    asm.stamp("mk_deck_strobe_bollard", loc=(-6.5, -49.5, 0.0), scale=1.20)

    lcol = bpy.data.collections.new("BerthLights")
    sc.collection.children.link(lcol)
    setup_port_dusk_lighting(lcol, sc)
    # Dedicated warm deck key light skimming across Wyvern V4.5 hull, landing gear & overhead suspended ISO pod!
    sp_hero = add_light(lcol, "WyvernDeckKey", "SPOT", (-36.0, -56.0, 14.0), energy=150000.0, color=(1.00, 0.88, 0.70), size=2.2, spot_deg=86.0)
    aim_light(sp_hero, (-16.0, -32.0, 4.0))
    sp_pod = add_light(lcol, "CranePodRim", "SPOT", (-12.0, -48.0, 22.0), energy=120000.0, color=(0.82, 0.92, 1.00), size=2.0, spot_deg=76.0)
    aim_light(sp_pod, (-20.0, -28.0, 13.0))

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.04)
    # Standing low on the unified 76m cargo deck right beside Berth A's Wyvern V4.5, looking up under the 48m crane boom!
    set_camera(sc, eye=(-33.5, -52.5, 2.8), target=(+4.0, -14.0, 12.2), lens=21.5)
    out = os.path.join(OUT_DIR, "cg1_2_loading_berth_wyvern_scale.jpg")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)

    st = asm.stats()
    st["wyvern_tris"] = w_tris
    st["elapsed_s"] = round(time.time() - t0, 2)
    print(f"[preview_cargo_hub_v1] [2/4] Saved {out} in {st['elapsed_s']}s | {st}", flush=True)
    return st


# ==============================================================================================
# 7. SHOT 3: Soaring 16m Automated Sorting Warehouse Interior (`cg1_3_sorting_warehouse_interior.jpg`)
# ==============================================================================================
def render_3_sorting_warehouse_interior(cache, palettes, wyverns, samples: int) -> dict[str, Any]:
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_caches(sc)
    col = bpy.data.collections.new("SortingWarehouseInt")
    sc.collection.children.link(col)
    imats = palettes["interior"]
    emats = palettes["harbor_port"]
    asm = mk.MicroAssembler(cache, collection=col, mat_overrides=imats)
    easm = mk.MicroAssembler(cache, collection=col, mat_overrides=emats)

    # 1. Soaring 44m x 24m x 16m Automated Freight Sorting & Loading Warehouse Interior!
    asm.stamp("cg1_sorting_warehouse_interior_44m", loc=(0.0, 0.0, 0.0))

    # 2. Foreground Navigable Logistics Dressing: `industrial_heavy` Manifest Desks (LOG-09/PRT-03) & Matte Seating!
    asm.stamp("cg1_manifest_console_ind", loc=(-3.65, -10.8, 0.0), rot_deg=(0.0, 0.0, -34.0), scale=1.02)
    asm.stamp("mk_int_ergo_chair", loc=(-2.85, -11.75, 0.0), rot_deg=(0.0, 0.0, 146.0), scale=1.0)
    asm.stamp("cg1_manifest_console_ind", loc=(+3.95, -8.2, 0.0), rot_deg=(0.0, 0.0, +28.0), scale=1.00)
    asm.stamp("mk_int_ergo_chair", loc=(+3.25, -9.2, 0.0), rot_deg=(0.0, 0.0, -152.0), scale=1.0)
    # Flanking `industrial_heavy` stair flight ascending to the east elevated inspection catwalk (`Z = 5.35m`)
    asm.stamp("mk_stair_flight_4m", loc=(+4.4, -15.2, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=(1.0, 1.15, 1.48))
    asm.stamp("mk_switchgear_box", loc=(-5.8, -14.0, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=1.18)
    asm.stamp("mk_switchgear_box", loc=(+5.8, -11.8, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=1.18)
    # Strapped pallet cluster & rolling safety bollards near the loading threshold (clear of central walk aisle!)
    asm.stamp("mk_deck_strobe_bollard", loc=(-6.2, +19.5, 0.0), scale=1.15)
    asm.stamp("mk_deck_strobe_bollard", loc=(+6.2, +19.5, 0.0), scale=1.15)
    asm.stamp("mk_floodlight_bank__industrial_heavy", loc=(-4.6, +17.5, 5.4), rot_deg=(0.0, 0.0, -25.0), scale=0.85)
    asm.stamp("mk_floodlight_bank__industrial_heavy", loc=(+4.6, +17.5, 5.4), rot_deg=(0.0, 0.0, +25.0), scale=0.85)

    # 3. Exterior Cargo Deck + Real Sculpted Wyvern V4.5 + Towering 48m Port Crane Framed Through Open `HANGAR BAY 01`!
    #    rot_deg=(0,0,0) places the rear blast deflectors BEHIND the Wyvern (+Y) so the entire ship & landing gear read unobstructed!
    _add_box_obj(col, "WhExtApron", (0.0, 74.0, -0.45), (260.0, 120.0, 0.90), emats["cg1_asphalt_deck"])
    easm.stamp("cg1_unified_heavy_cargo_deck_76m", loc=(+18.5, 48.0, 0.0), rot_deg=(0.0, 0.0, 0.0))
    # Real sculpted Wyvern V4.5 parked prominently right on Berth A outside the open freight bay mouth!
    w_tris = wyverns.place(col, (-0.2, 46.5, 0.03), yaw_deg=128.0, scale=1.0, tag="Wyvern_WarehouseBay")
    # Towering 48m cantilevered amber port crane & container vaults visible in the golden-dusk sky outside!
    easm.stamp("cg1_cantilever_port_crane_48m", loc=(-22.0, 76.0, 0.0), rot_deg=(0.0, 0.0, 0.0))
    easm.stamp("cg1_cantilever_port_crane_48m", loc=(+26.0, 78.0, 0.0), rot_deg=(0.0, 0.0, 0.0))
    easm.stamp("cg1_automated_container_vault_44m", loc=(-46.0, 96.0, 0.0), rot_deg=(0.0, 0.0, 180.0))
    easm.stamp("cg1_freight_dispatch_tower_38m", loc=(+36.0, 92.0, 0.0), rot_deg=(0.0, 0.0, 165.0))

    # 4. Lighting: Warm High-Bay Warehouse Work Floods + Golden Dusk Sun Pouring Through Bay Mouth!
    #    ALL interior fill/key lights use `hide_glossy=True`!
    lcol = bpy.data.collections.new("WarehouseLights")
    sc.collection.children.link(lcol)
    set_coastal_dusk_world(
        sc,
        horizon_rgb=(0.82, 0.56, 0.36),
        mid_rgb=(0.28, 0.38, 0.52),
        zenith_rgb=(0.07, 0.13, 0.24),
        ground_rgb=(0.04, 0.06, 0.08),
        strength=0.95,
    )
    sun = add_light(lcol, "WhExtSun", "SUN", (-140, 160, 76), energy=5.2, color=(1.00, 0.78, 0.50), angle_deg=1.5)
    aim_light(sun, (0.0, 22.0, 2.0))

    # High-bay overhead warehouse work lights casting crisp pools over the suspended ISO pod & container racks
    for ly in (-12.0, -3.0, +6.0, +15.0):
        add_light(lcol, f"WhHighBay_{ly}", "AREA", (0.0, ly, 14.3), energy=9500.0,
                  color=(1.00, 0.91, 0.76), size=6.0, size_y=3.2, hide_glossy=True)
    # Cool steel-blue architectural fill along catwalks & side racking bays
    for sx in (-7.2, +7.2):
        for ly in (-8.0, +8.0):
            add_light(lcol, f"WhRackFill_{sx}_{ly}", "POINT", (sx, ly, 8.2), energy=2600.0,
                      color=(0.74, 0.86, 1.00), size=2.4, hide_glossy=True)
    # Warm console task glow on foreground manifest desk
    add_light(lcol, "WhDeskKey", "POINT", (-2.6, -11.2, 2.8), energy=900.0, color=(1.00, 0.82, 0.56), size=1.2, hide_glossy=True)
    # Exterior berth key lighting the docked Wyvern V4.5 cleanly through the portal!
    add_light(lcol, "WhExtWyvernKey", "AREA", (2.0, 44.0, 22.0), energy=260000.0,
              color=(1.00, 0.86, 0.66), size=26.0, size_y=26.0, hide_glossy=True)

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.04)
    set_camera(sc, eye=(-1.9, -17.2, 2.75), target=(+0.4, +24.0, 5.15), lens=20.0)
    out = os.path.join(OUT_DIR, "cg1_3_sorting_warehouse_interior.jpg")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)

    st = asm.stats()
    st["wyvern_tris"] = w_tris
    st["elapsed_s"] = round(time.time() - t0, 2)
    print(f"[preview_cargo_hub_v1] [3/4] Saved {out} in {st['elapsed_s']}s | {st}", flush=True)
    return st


# ==============================================================================================
# 8. SHOT 4: Cantilevered Port Dispatch Control Tower Interior (`cg1_4_dispatch_control_tower_interior.jpg`)
# ==============================================================================================
def render_4_dispatch_control_interior(cache, palettes, wyverns, samples: int) -> dict[str, Any]:
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_caches(sc)
    col = bpy.data.collections.new("DispatchControlInt")
    sc.collection.children.link(col)
    imats = palettes["interior"]
    emats = palettes["harbor_port"]
    asm = mk.MicroAssembler(cache, collection=col, mat_overrides=imats)
    easm = mk.MicroAssembler(cache, collection=col, mat_overrides=emats)

    # 1. Navigable 20m x 12m x 6m Cantilevered Port Dispatch & Manifest Control Room (`cg1_clear_glass`!)
    asm.stamp("cg1_dispatch_control_interior_20m", loc=(0.0, 0.0, 0.0))

    # 2. Interior Dressing: `industrial_heavy` & `core_luxury` Dispatch Consoles (LOG-09/PRT-03/NAV-01) + Matte Seats!
    # Left forward window-side Freight Dispatch Console (LOG-09 + PRT-03 + ENG-02)
    asm.stamp("cg1_manifest_console_ind", loc=(-4.4, 3.1, 0.0), rot_deg=(0.0, 0.0, -20.0), scale=0.98)
    asm.stamp("mk_int_ergo_chair", loc=(-3.9, 2.05, 0.0), rot_deg=(0.0, 0.0, 160.0), scale=1.0)
    # Right forward window-side Port Traffic Control Console
    asm.stamp("cg1_manifest_console_ind", loc=(+4.4, 3.1, 0.0), rot_deg=(0.0, 0.0, +20.0), scale=0.98)
    asm.stamp("mk_int_ergo_chair", loc=(+3.9, 2.05, 0.0), rot_deg=(0.0, 0.0, -160.0), scale=1.0)
    # Central forward sleek `core_luxury` Chief Dispatcher Desk (PRT-03 + NAV-01 + COM-11 frameless glass OLEDs!)
    asm.stamp("mk_int_tactical_console__core_luxury", loc=(0.0, 2.65, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=1.00)
    asm.stamp("mk_int_ergo_chair", loc=(0.0, 1.50, 0.0), rot_deg=(0.0, 0.0, 180.0), scale=1.0)
    # Mid-left supervisor manifest terminal angled sharply toward camera so crisp LOG-09/PRT-03 screens pop!
    asm.stamp("cg1_manifest_console_ind", loc=(-5.8, -0.85, 0.34), rot_deg=(0.0, 0.0, -58.0), scale=0.94)
    asm.stamp("mk_int_ergo_chair", loc=(-4.85, -1.45, 0.34), rot_deg=(0.0, 0.0, 124.0), scale=0.98)
    # Mid-right `core_luxury` operations supervisor terminal on raised dais
    asm.stamp("mk_int_tactical_console__core_luxury", loc=(+5.8, -1.0, 0.34), rot_deg=(0.0, 0.0, +52.0), scale=0.92)
    asm.stamp("mk_int_ergo_chair", loc=(+4.9, -1.65, 0.34), rot_deg=(0.0, 0.0, -126.0), scale=0.98)
    # Industrial structural wall panels & overhead floodlight accents on side piers
    asm.stamp("mk_armor_panel_4m__industrial_heavy", loc=(-9.8, -4.4, 0.34), rot_deg=(0.0, 0.0, 90.0), scale=0.96)
    asm.stamp("mk_armor_panel_4m__industrial_heavy", loc=(+9.8, -4.4, 0.34), rot_deg=(0.0, 0.0, -90.0), scale=0.96)
    for fx in (-5.6, +5.6):
        asm.stamp("mk_floodlight_bank__industrial_heavy", loc=(fx, 3.6, 5.45), rot_deg=(0.0, 180.0, 0.0), scale=0.72)

    # 3. Commanding UNOBSTRUCTED Exterior Harbor & Freight Spaceport Vista Outside Crystal-Clear Canted Glass!
    #    ext_z = -6.2m places BOTH docked Wyvern V4.5s, the unified 76m cargo deck, twin 48m amber port cranes,
    #    suspended ISO pods, flanking 44m container vaults & golden harbor water cleanly above the consoles & sill!
    ext_z = -6.2
    # Harbor water plane extending out to the horizon!
    bm_w = bmesh.new()
    bmesh.ops.create_grid(bm_w, x_segments=12, y_segments=12, size=1800.0)
    w_mesh = bpy.data.meshes.new("CG1_DispatchWaterMesh")
    bm_w.to_mesh(w_mesh)
    bm_w.free()
    w_mesh.shade_smooth()
    w_mesh.materials.append(_make_harbor_water_mat())
    w_obj = bpy.data.objects.new("CG1_DispatchWater", w_mesh)
    w_obj.location = Vector((0.0, 260.0, ext_z - 5.6))
    col.objects.link(w_obj)

    # Reclaimed concrete quay apron behind the cantilevered waterfront cargo deck (Y = -20..+36m)
    _add_box_obj(col, "DispatchExtApron", (0.0, 10.0, ext_z - 0.55), (340.0, 62.0, 1.10), emats["cg1_asphalt_deck"])
    # ONE unified 76m Heavy Dual-Freighter Cargo Deck right below the panoramic glass (`Y = +58m`)!
    # rot_deg=(0,0,0) keeps the near side wide open so BOTH docked Wyvern V4.5s & PAD 01 reticles shine clearly!
    deck_y = 58.0
    easm.stamp("cg1_unified_heavy_cargo_deck_76m", loc=(0.0, deck_y, ext_z), rot_deg=(0.0, 0.0, 0.0))
    # BOTH Real Sculpted 171k-tri Wyvern V4.5s on deployed 5-part landing gear prominently visible on twin PAD 01 berths!
    w_tris = 0
    w_tris += wyverns.place(col, (-18.5, deck_y - 1.5, ext_z + 0.03), yaw_deg=142.0, scale=1.0, tag="Wyvern_DispBerthA")
    w_tris += wyverns.place(col, (+18.5, deck_y - 1.5, ext_z + 0.03), yaw_deg=-148.0, scale=1.0, tag="Wyvern_DispBerthB")
    # Twin 48m Cantilevered Safety-Amber Port Cranes straddling the far berth edge, arching booms right over BOTH Wyverns!
    easm.stamp("cg1_cantilever_port_crane_48m", loc=(-24.0, 84.0, ext_z), rot_deg=(0.0, 0.0, 0.0))
    easm.stamp("cg1_cantilever_port_crane_48m", loc=(+24.0, 84.0, ext_z), rot_deg=(0.0, 0.0, 0.0))
    # Flanking 44m Automated Container Rack Vaults, ISO Pod Clusters & Bulk Cryo Bay framing left & right edges!
    easm.stamp("cg1_automated_container_vault_44m", loc=(-74.0, 64.0, ext_z), rot_deg=(0.0, 0.0, 26.0))
    easm.stamp("cg1_automated_container_vault_44m", loc=(+74.0, 64.0, ext_z), rot_deg=(0.0, 0.0, -26.0))
    easm.stamp("cg1_iso_freight_pod_cluster_16m", loc=(-52.0, 32.0, ext_z), rot_deg=(0.0, 0.0, 12.0))
    easm.stamp("cg1_iso_freight_pod_cluster_16m", loc=(+52.0, 32.0, ext_z), rot_deg=(0.0, 0.0, -12.0))
    easm.stamp("cg1_bulk_cryo_transfer_bay_28m", loc=(+62.0, 102.0, ext_z), rot_deg=(0.0, 0.0, 90.0))
    # Distant Mag-Rail Viaduct linking the far west & east terminal wings (zero sightline obstruction!)
    easm.stamp("cg1_intermodal_magrail_viaduct_48m", loc=(-72.0, 112.0, ext_z), rot_deg=(0.0, 0.0, 14.0))
    easm.stamp("cg1_intermodal_magrail_viaduct_48m", loc=(+72.0, 112.0, ext_z), rot_deg=(0.0, 0.0, -14.0))

    # 4. Lighting: EVERY SINGLE interior & exterior fill light sets `hide_glossy=True` (ZERO glass orbs!)
    lcol = bpy.data.collections.new("DispatchLights")
    sc.collection.children.link(lcol)
    set_coastal_dusk_world(
        sc,
        horizon_rgb=(0.82, 0.56, 0.36),
        mid_rgb=(0.28, 0.38, 0.52),
        zenith_rgb=(0.07, 0.13, 0.24),
        ground_rgb=(0.04, 0.06, 0.08),
        strength=0.95,
    )
    sun = add_light(lcol, "DispExtSun", "SUN", (-180, 210, 86), energy=5.4, color=(1.00, 0.78, 0.50), angle_deg=1.5)
    aim_light(sun, (0.0, 58.0, ext_z + 6.0))

    # Balanced dispatch room architectural lighting — 100% `hide_glossy=True`!
    for cx in (-4.4, 0.0, +4.4):
        for cy in (-2.0, +2.2):
            add_light(lcol, f"DispCeil_{cx}_{cy}", "AREA", (cx, cy, 5.45),
                      energy=620.0, color=(0.76, 0.88, 1.00), size=2.6, size_y=2.2, hide_glossy=True)
    add_light(lcol, "DispWarmLeft", "POINT", (-5.2, 0.8, 2.7), energy=720.0, color=(1.00, 0.72, 0.38), size=1.4, hide_glossy=True)
    add_light(lcol, "DispWarmRight", "POINT", (+5.2, 1.2, 2.7), energy=680.0, color=(1.00, 0.74, 0.40), size=1.4, hide_glossy=True)
    add_light(lcol, "DispCenterKey", "POINT", (0.0, 0.2, 3.2), energy=540.0, color=(0.88, 0.94, 1.00), size=1.2, hide_glossy=True)

    # Bright exterior cargo deck floods illuminating BOTH Wyverns & cranes cleanly through the window (also `hide_glossy=True`!)
    add_light(lcol, "DispExtDeckA", "AREA", (-18.5, 56.0, ext_z + 24.0), energy=320000.0,
              color=(1.00, 0.88, 0.68), size=28.0, size_y=28.0, hide_glossy=True)
    add_light(lcol, "DispExtDeckB", "AREA", (+18.5, 56.0, ext_z + 24.0), energy=320000.0,
              color=(1.00, 0.88, 0.68), size=28.0, size_y=28.0, hide_glossy=True)

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.06)
    set_camera(sc, eye=(-2.4, -4.45, 2.95), target=(+0.4, +24.0, +0.35), lens=18.5)
    out = os.path.join(OUT_DIR, "cg1_4_dispatch_control_tower_interior.jpg")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)

    st = asm.stats()
    st["wyvern_tris"] = w_tris
    st["elapsed_s"] = round(time.time() - t0, 2)
    print(f"[preview_cargo_hub_v1] [4/4] Saved {out} in {st['elapsed_s']}s | {st}", flush=True)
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

    # 1. Build 2 cohesive intermodal logistics palettes (harbor_port / interior)
    palettes = {
        "harbor_port": cg1.build_cargo_hub_v1_materials("harbor_port"),
        "interior": cg1.build_cargo_hub_v1_materials("interior"),
    }

    # 2. Build (and optionally export) all 10 Cargo Hub v1 GLB modules + manifest!
    export_dir = None if args.skip_export else OUT_DIR
    cache, manifest = cg1.build_cargo_hub_v1_kit_cache(
        palettes["harbor_port"], export_dir=export_dir, verbose=True,
    )

    # 3. Build `industrial_heavy` + `core_luxury` `micro_kit_variants` + complementary `micro_kit` parts + dispatch consoles!
    cache.update(cg1.build_cargo_variants_cache(palettes["harbor_port"], cultures=("industrial_heavy", "core_luxury"), verbose=True))
    cache.update(mk.build_micro_kit_cache(palettes["harbor_port"], part_ids=EXTRA_MK_PARTS, verbose=False))
    cache["cg1_manifest_console_ind"] = build_manifest_console_industrial(palettes["interior"])
    cache["cg1_dispatch_console_lux"] = build_dispatch_console_luxury(palettes["interior"])

    # 4. Load real sculpted 171k-tri Wyvern V4.5 + all 5 deployed landing gear GLBs
    wyverns = WyvernFreighterCache()

    dispatch = {
        1: render_1_cargo_port_hero,
        2: render_2_loading_berth_scale,
        3: render_3_sorting_warehouse_interior,
        4: render_4_dispatch_control_interior,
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
    rpath = os.path.join(OUT_DIR, "cargo_hub_v1_render_report.json")
    with open(rpath, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    print(f"[preview_cargo_hub_v1] ALL DONE in {report['total_elapsed_s']}s | Report: {rpath}", flush=True)


if __name__ == "__main__":
    main()

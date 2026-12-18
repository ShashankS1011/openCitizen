#!/usr/bin/env python3
"""Renders SpaceGame's PBR Material & Weathering Matrix Showcase on Cycles GPU.

Renders SourceAssets/pbr_library/pbr_matrix_showcase.jpg showing:
  - Top half (3 rows x 5 cols): All 15 real CC0 scanned PBR materials on bevelled
    architectural test corners + displaced spheres.
  - Bottom half (Cols 1-4, 3 rows): 4 Climates (arid, arctic, volcanic, temperate)
    x 3 Wealth/Condition tiers (0.10 Derelict, 0.50 Frontier, 0.95 Pristine) on
    identical bevelled adobe/steel architectural corners.
  - Bottom-right hero (Col 5): Sci-Fi Starport Landing Pad sample (real scanned
    asphalt + 2048x2048 RGBA octagonal sci-fi pad markings — ZERO helicopter 'H'!)
    + architectural glass & emissive beacon strip test.

Usage (on NVIDIA GPU cloud worker via Tools/cloud_gpu.py):
  python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_pbr_matrix.py \
      --sync-out SourceAssets/pbr_library -- --samples 64
"""

from __future__ import annotations

import argparse
import math
import os
import sys
from pathlib import Path

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from loc_kit.pbr_materials import (  # noqa: E402
    PBR_LIB_DIR,
    enable_gpu_cycles,
    get_emissive_material,
    get_glass_material,
    get_layered_material,
    list_available_materials,
    make_scifi_pad_material,
)

DEFAULT_OUT = PBR_LIB_DIR / "pbr_matrix_showcase.jpg"

CANONICAL_15 = [
    "adobe_plaster",
    "corrugated_rust",
    "sandstone_block",
    "weathered_wood",
    "canvas_tarp",
    "desert_dirt",
    "cliff_rock",
    "red_cliff_rock",
    "concrete_brutalist",
    "painted_steel",
    "dark_metal",
    "rusty_grate",
    "interior_plaster",
    "brushed_titanium",
    "asphalt_pad",
]


def _clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _new_mesh_obj(name: str, bm: bmesh.types.BMesh, mat=None, location=(0, 0, 0), rotation=(0, 0, 0)):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    for p in mesh.polygons:
        p.use_smooth = True
    if mat is not None:
        if isinstance(mat, (list, tuple)):
            for m in mat:
                mesh.materials.append(m)
        else:
            mesh.materials.append(mat)
    return obj


def _add_box(bm: bmesh.types.BMesh, x0, y0, z0, x1, y1, z1, mat_idx: int = 0):
    verts = [
        bm.verts.new((x0, y0, z0)),
        bm.verts.new((x1, y0, z0)),
        bm.verts.new((x1, y1, z0)),
        bm.verts.new((x0, y1, z0)),
        bm.verts.new((x0, y0, z1)),
        bm.verts.new((x1, y0, z1)),
        bm.verts.new((x1, y1, z1)),
        bm.verts.new((x0, y1, z1)),
    ]
    faces = [
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (2, 3, 7, 6),
        (1, 2, 6, 5),
        (3, 0, 4, 7),
    ]
    created = []
    for f in faces:
        face = bm.faces.new([verts[i] for i in f])
        face.material_index = mat_idx
        created.append(face)
    return created


def _bevel_bmesh(bm: bmesh.types.BMesh, offset: float = 0.025, segments: int = 2):
    bmesh.ops.bevel(
        bm,
        geom=list(bm.edges),
        offset=offset,
        offset_type="OFFSET",
        segments=segments,
        profile=0.5,
        affect="EDGES",
        clamp_overlap=True,
    )


def _add_label(text: str, location: tuple[float, float, float], size: float, mat, align_x: str = "CENTER"):
    curve = bpy.data.curves.new(name=f"txt_{text}", type="FONT")
    curve.body = text
    curve.align_x = align_x
    curve.align_y = "CENTER"
    curve.size = size
    curve.extrude = 0.008
    obj = bpy.data.objects.new(f"lbl_{text}", curve)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector(location)
    # Tilt slightly so label faces the angled studio camera cleanly
    obj.rotation_euler = Euler((math.radians(32.0), 0.0, 0.0), "XYZ")
    curve.materials.append(mat)
    return obj


def _make_base_specimen(name: str, mat, center: tuple[float, float, float], plinth_mat):
    """Builds a bevelled L-wall + stepped ledge + subdivided sphere on a dark plinth."""
    cx, cy, cz = center

    # Dark studio plinth
    bm_p = bmesh.new()
    _add_box(bm_p, -0.92, -0.82, 0.0, 0.92, 0.82, 0.14)
    _bevel_bmesh(bm_p, 0.015, 2)
    _new_mesh_obj(f"{name}_plinth", bm_p, plinth_mat, location=(cx, cy, cz))

    # Bevelled architectural corner block (back wall + side return + top cornice ledge)
    bm_w = bmesh.new()
    _add_box(bm_w, -0.78, 0.18, 0.14, 0.78, 0.64, 1.38)    # back wall
    _add_box(bm_w, -0.78, -0.58, 0.14, -0.34, 0.22, 1.18)  # left return wall (creates AO corner!)
    _add_box(bm_w, -0.82, 0.12, 1.34, 0.82, 0.68, 1.48)    # top cornice overhang
    _add_box(bm_w, -0.36, -0.20, 0.14, 0.22, 0.20, 0.44)   # low bench/step in crevice
    _bevel_bmesh(bm_w, 0.024, 2)
    _new_mesh_obj(f"{name}_wall", bm_w, mat, location=(cx, cy, cz))

    # Subdivided smooth sphere sitting in front-right of corner to test curvature & triplanar blend
    bm_s = bmesh.new()
    bmesh.ops.create_icosphere(bm_s, subdivisions=4, radius=0.38)
    _new_mesh_obj(f"{name}_sphere", bm_s, mat, location=(cx + 0.30, cy - 0.28, cz + 0.52))


def _make_weathering_corner(
    name: str,
    adobe_mat,
    steel_mat,
    plinth_mat,
    center: tuple[float, float, float],
):
    """Identical bevelled adobe + steel architectural corner to showcase Climate x Wealth."""
    cx, cy, cz = center

    # Plinth
    bm_p = bmesh.new()
    _add_box(bm_p, -0.92, -0.82, 0.0, 0.92, 0.82, 0.14)
    _bevel_bmesh(bm_p, 0.015, 2)
    _new_mesh_obj(f"{name}_plinth", bm_p, plinth_mat, location=(cx, cy, cz))

    # Main bevelled adobe L-corner with parapet shelf & doorway recess
    bm_a = bmesh.new()
    _add_box(bm_a, -0.80, 0.18, 0.14, 0.80, 0.66, 1.50, mat_idx=0)   # main back wall
    _add_box(bm_a, -0.80, -0.64, 0.14, -0.32, 0.24, 1.30, mat_idx=0) # left buttress wall
    _add_box(bm_a, -0.84, 0.10, 1.44, 0.84, 0.70, 1.60, mat_idx=0)   # wide top parapet ledge
    _add_box(bm_a, -0.36, -0.58, 0.14, 0.72, 0.22, 0.36, mat_idx=0)  # courtyard floor step
    _bevel_bmesh(bm_a, 0.028, 2)
    _new_mesh_obj(f"{name}_adobe", bm_a, adobe_mat, location=(cx, cy, cz))

    # Industrial steel bulkhead, angled canopy & vertical rib column (shows metal wear + climate)
    bm_s = bmesh.new()
    _add_box(bm_s, 0.12, -0.14, 0.36, 0.68, 0.20, 1.24, mat_idx=0)   # recessed steel hatch/doorframe
    _add_box(bm_s, -0.34, -0.22, 1.10, 0.74, 0.22, 1.26, mat_idx=0)  # steel canopy awning ledge
    _add_box(bm_s, -0.34, -0.60, 0.36, -0.18, -0.44, 1.32, mat_idx=0) # corner steel strut
    _bevel_bmesh(bm_s, 0.016, 2)
    _new_mesh_obj(f"{name}_steel", bm_s, steel_mat, location=(cx, cy, cz))


def _make_pad_hero(center: tuple[float, float, float], plinth_mat):
    """Builds the hero Sci-Fi Starport Landing Pad + Glass & Emissive Beacon sample."""
    cx, cy, cz = center

    pad_mat = make_scifi_pad_material("hero_scifi_pad", climate="arid", wealth=0.58)
    glass_mat = get_glass_material("hero_arch_glass", tint=(0.72, 0.88, 0.96), roughness=0.07)
    beacon_amber = get_emissive_material("hero_beacon_amber", (1.0, 0.56, 0.12), strength=8.0)
    beacon_cyan = get_emissive_material("hero_beacon_cyan", (0.18, 0.85, 1.0), strength=7.0)
    rim_mat = get_layered_material("hero_pad_rim", "dark_metal", climate="arid", climate_amount=0.25, wealth=0.55)

    # Angled display base so camera gets an unmistakable view of the 2048x2048 pad markings
    tilt_x = math.radians(-26.0)

    # Outer metal frame deck
    bm_rim = bmesh.new()
    _add_box(bm_rim, -1.68, -1.68, -0.18, 1.68, 1.68, 0.0)
    _bevel_bmesh(bm_rim, 0.03, 2)
    _new_mesh_obj("hero_pad_rim", bm_rim, rim_mat, location=(cx, cy, cz + 0.95), rotation=(tilt_x, 0, 0))

    # UV-mapped landing pad surface (clean 0..1 UVs for scifi_pad_markings.png)
    bm_pad = bmesh.new()
    uv_layer = bm_pad.loops.layers.uv.new("UVMap")
    s = 1.56
    v0 = bm_pad.verts.new((-s, -s, 0.008))
    v1 = bm_pad.verts.new(( s, -s, 0.008))
    v2 = bm_pad.verts.new(( s,  s, 0.008))
    v3 = bm_pad.verts.new((-s,  s, 0.008))
    face = bm_pad.faces.new((v0, v1, v2, v3))
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(face.loops, uvs):
        loop[uv_layer].uv = uv
    _new_mesh_obj("hero_pad_deck", bm_pad, pad_mat, location=(cx, cy, cz + 0.95), rotation=(tilt_x, 0, 0))

    # Corner emissive approach beacons around the pad rim
    for sx in (-1.58, 1.58):
        for sy in (-1.58, 1.58):
            bm_b = bmesh.new()
            _add_box(bm_b, sx - 0.08, sy - 0.08, 0.0, sx + 0.08, sy + 0.08, 0.14)
            _bevel_bmesh(bm_b, 0.015, 1)
            _new_mesh_obj(
                f"hero_beacon_{sx:.1f}_{sy:.1f}",
                bm_b,
                beacon_amber if sy < 0 else beacon_cyan,
                location=(cx, cy, cz + 0.95),
                rotation=(tilt_x, 0, 0),
            )

    # Small architectural glass canopy panel + glowing interior backing below pad to showcase glass+emissive
    bm_g = bmesh.new()
    _add_box(bm_g, -1.45, -0.05, 0.0, 1.45, 0.05, 0.52)
    _bevel_bmesh(bm_g, 0.008, 1)
    _new_mesh_obj("hero_glass_pane", bm_g, glass_mat, location=(cx, cy - 2.35, cz + 0.20))

    bm_e = bmesh.new()
    _add_box(bm_e, -1.10, 0.25, 0.14, 1.10, 0.34, 0.36)
    _new_mesh_obj("hero_glass_backlight", bm_e, beacon_cyan, location=(cx, cy - 2.15, cz + 0.18))


def _setup_lighting_and_camera(scene):
    # Clean physical studio world (subtle cool-neutral fill so shadows read crisply)
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.14, 0.16, 0.19, 1.0)
    bg.inputs["Strength"].default_value = 0.65
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm raking key Sun light (reveals normal maps, micro-bump, metallic sheen & crevice AO)
    key_data = bpy.data.lights.new("KeySun", type="SUN")
    key_data.energy = 3.6
    key_data.color = (1.0, 0.95, 0.88)
    key_data.angle = math.radians(2.8)
    key_obj = bpy.data.objects.new("KeySun", key_data)
    scene.collection.objects.link(key_obj)
    key_obj.rotation_euler = Euler((math.radians(46.0), math.radians(14.0), math.radians(-34.0)), "XYZ")

    # Cool soft rim/fill Area light from opposite side
    fill_data = bpy.data.lights.new("FillArea", type="AREA")
    fill_data.energy = 1400.0
    fill_data.color = (0.76, 0.86, 1.0)
    fill_data.size = 16.0
    fill_obj = bpy.data.objects.new("FillArea", fill_data)
    scene.collection.objects.link(fill_obj)
    fill_obj.location = Vector((-10.0, 8.0, 12.0))
    direction = Vector((0.0, 0.0, 0.5)) - fill_obj.location
    fill_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    # Low-distortion telephoto camera framed squarely over the entire showcase board
    cam_data = bpy.data.cameras.new("MatrixCam")
    cam_data.lens = 58.0
    cam_data.clip_start = 0.5
    cam_data.clip_end = 250.0
    cam_obj = bpy.data.objects.new("MatrixCam", cam_data)
    scene.collection.objects.link(cam_obj)

    target = Vector((-0.2, -0.3, 0.35))
    cam_obj.location = Vector((-0.2, -31.0, 35.0))
    cam_obj.rotation_euler = (target - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj


def _audit_textures() -> tuple[int, list[str]]:
    """Verifies every loaded texture has valid non-zero dimensions (zero missing pink shaders!)."""
    missing = []
    valid = 0
    for img in bpy.data.images:
        if img.source != "FILE":
            continue
        if img.size[0] <= 0 or img.size[1] <= 0:
            missing.append(f"{img.name} ({img.filepath})")
        else:
            valid += 1
    return valid, missing


def build_and_render(out_path: Path, samples: int = 64, width: int = 1920, height: int = 1440):
    _clear_scene()
    scene = bpy.context.scene
    enable_gpu_cycles(scene, samples=samples, width=width, height=height)

    # Dark matte slate studio floor & plinth materials
    floor_mat = bpy.data.materials.new("StudioFloor")
    floor_mat.use_nodes = True
    f_bsdf = floor_mat.node_tree.nodes.get("Principled BSDF")
    f_bsdf.inputs["Base Color"].default_value = (0.045, 0.048, 0.054, 1.0)
    f_bsdf.inputs["Roughness"].default_value = 0.88

    plinth_mat = bpy.data.materials.new("StudioPlinth")
    plinth_mat.use_nodes = True
    p_bsdf = plinth_mat.node_tree.nodes.get("Principled BSDF")
    p_bsdf.inputs["Base Color"].default_value = (0.08, 0.085, 0.095, 1.0)
    p_bsdf.inputs["Roughness"].default_value = 0.72

    lbl_mat = get_emissive_material("LabelWhite", (0.96, 0.95, 0.92), strength=1.6)
    hdr_mat = get_emissive_material("HeaderAmber", (1.0, 0.76, 0.34), strength=2.0)

    # Studio backdrop floor plane
    bm_fl = bmesh.new()
    _add_box(bm_fl, -26.0, -24.0, -0.10, 26.0, 24.0, 0.0)
    _new_mesh_obj("StudioFloorPlane", bm_fl, floor_mat)

    # Verify all 15 canonical materials exist in manifest
    avail = list_available_materials()
    for mid in CANONICAL_15:
        if mid not in avail:
            raise RuntimeError(f"Canonical material '{mid}' missing from manifest.json!")

    # -----------------------------------------------------------------------
    # TOP SECTION (Rows 0-2, Cols 0-4): All 15 Canonical Real Scanned PBR Sets
    # -----------------------------------------------------------------------
    dx = 2.65
    dy = 3.35
    x_start = -5.30
    y_top = 8.40

    _add_label(
        "15 REAL CC0 SCANNED PBR MATERIALS (POLY HAVEN 2K, TRIPLANAR + CYCLES AGX)",
        (0.0, y_top + 2.45, 0.14),
        0.44,
        hdr_mat,
    )

    for idx, mat_id in enumerate(CANONICAL_15):
        col = idx % 5
        row = idx // 5
        cx = x_start + col * dx
        cy = y_top - row * dy

        mat = get_layered_material(
            f"mat_base_{mat_id}",
            mat_id,
            climate="none",
            climate_amount=0.0,
            wealth=0.65,
            wear=0.30,
            uv_scale=1.0,
            triplanar=True,
        )
        _make_base_specimen(f"spec_{mat_id}", mat, (cx, cy, 0.0), plinth_mat)
        _add_label(mat_id, (cx, cy - 1.18, 0.10), 0.26, lbl_mat)

    # -----------------------------------------------------------------------
    # BOTTOM SECTION (Rows 0-2, Cols 0-3): 4 Climates x 3 Wealth/Condition Tiers
    # -----------------------------------------------------------------------
    climates = ["arid", "arctic", "volcanic", "temperate"]
    wealth_rows = [
        ("DERELICT\n(0.10)", 0.10, 0.88),
        ("FRONTIER\n(0.50)", 0.50, 0.45),
        ("PRISTINE\n(0.95)", 0.95, 0.06),
    ]

    y_bot_start = -3.35
    x_bot_start = -5.30

    _add_label(
        "CLIMATE x WEALTH MATRIX (ADOBE + STEEL)",
        (-1.32, y_bot_start + 3.00, 0.14),
        0.40,
        hdr_mat,
    )

    for c_idx, clim in enumerate(climates):
        cx = x_bot_start + c_idx * dx
        _add_label(clim.upper(), (cx, y_bot_start + 2.20, 0.12), 0.30, hdr_mat)

    for w_idx, (w_label, w_val, wear_val) in enumerate(wealth_rows):
        cy = y_bot_start - w_idx * dy
        _add_label(w_label, (x_bot_start - 1.45, cy, 0.12), 0.28, lbl_mat, align_x="RIGHT")
        for c_idx, clim in enumerate(climates):
            cx = x_bot_start + c_idx * dx
            m_adobe = get_layered_material(
                f"mat_mtx_adobe_{clim}_{w_idx}",
                "adobe_plaster",
                tint=(0.94, 0.84, 0.70),
                climate=clim,
                climate_amount=0.52,
                wealth=w_val,
                wear=wear_val,
            )
            m_steel = get_layered_material(
                f"mat_mtx_steel_{clim}_{w_idx}",
                "painted_steel",
                tint=(0.76, 0.80, 0.84),
                climate=clim,
                climate_amount=0.52,
                wealth=w_val,
                wear=wear_val,
            )
            _make_weathering_corner(f"mtx_{clim}_{w_idx}", m_adobe, m_steel, plinth_mat, (cx, cy, 0.0))

    # -----------------------------------------------------------------------
    # BOTTOM-RIGHT HERO: Sci-Fi Landing Pad + Glass/Emissive Showcase
    # -----------------------------------------------------------------------
    pad_cx = x_bot_start + 4 * dx + 0.95
    pad_cy = y_bot_start - 0.85 * dy
    _add_label("SCI-FI LANDING PAD (ZERO 'H')", (pad_cx, y_bot_start + 2.20, 0.14), 0.34, hdr_mat)
    _make_pad_hero((pad_cx, pad_cy, 0.0), plinth_mat)
    _add_label("REAL ASPHALT + 2K DECAL + GLASS", (pad_cx, pad_cy - 3.65, 0.12), 0.25, lbl_mat)

    _setup_lighting_and_camera(scene)

    # Audit every loaded image before rendering to guarantee zero missing/pink textures
    valid_imgs, missing_imgs = _audit_textures()
    print(f"[preview_pbr_matrix] Texture audit: {valid_imgs} loaded cleanly, {len(missing_imgs)} missing", flush=True)
    if missing_imgs:
        raise RuntimeError(f"Missing/unloaded textures detected: {missing_imgs}")

    # Render JPEG
    out_path.parent.mkdir(parents=True, exist_ok=True)
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92
    scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)
    print(f"[preview_pbr_matrix] Rendered showcase to {out_path}", flush=True)


def _parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser(description="Render PBR Material & Weathering Matrix Showcase")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="Output JPEG path")
    parser.add_argument("--samples", type=int, default=64, help="Cycles samples (default: 64)")
    parser.add_argument("--width", type=int, default=1920, help="Render width (default: 1920)")
    parser.add_argument("--height", type=int, default=1440, help="Render height (default: 1440)")
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = _parse_args()
    build_and_render(Path(args.out), samples=args.samples, width=args.width, height=args.height)

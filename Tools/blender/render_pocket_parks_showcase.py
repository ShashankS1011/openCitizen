#!/usr/bin/env python3
"""Render Blender Cycles GPU ground-truth visual showcase sheets for:
  1. `pocket_parks_blender_showcase.jpg` (3x2 grid, 6 panels @ 960x540 -> < 850 KB JPEG):
     - Panel 1: Port Meridian — Elevated 3/4 Overview of dense triangular grid-intersection plazas & pocket parks
     - Panel 2: Port Meridian — Eye-Level Pocket Park & Gilded Astrolabe Statue (West Harbor Ridge)
     - Panel 3: Port Meridian — Eye-Level Civic Plaza & Kinetic Wind Monument (Crescent Capitol)
     - Panel 4: Mos Karran — Elevated 3/4 Overview of filled desert sandstone plazas & tight medina wedges
     - Panel 5: Mos Karran — Eye-Level Desert Pocket Plaza & Civic Obelisk Monument (North Medina)
     - Panel 6: Mos Karran — Eye-Level Tight Medina Wedge Courtyard (Lantern-Lit Desert Rest Nook)
  2. `civic_plaza_statues_t3_sheet.jpg` (3 side-by-side daylight beauty panels -> < 650 KB JPEG):
     - Runs `Tools/blender/loc_kit/civic_plaza_statues_kit.py` to export all 3 custom Tier-3 hero
       statues (`SourceAssets/generated/loc_kit/civic_plaza_statues_kit/*.glb` + `*_c.glb`), then
       imports the exported GLBs onto a subtle chamfered stone plinth in physical daylight!

Uses single-source `Content/Data/material_spec.json` + Poly Haven 2K PBR via
`shared_material_spec_loader.py` (`--parity-mode` enabled by default), real `terrace_field`
heightfield terrain from the site JSONs (zero fake wet-asphalt/sand cheat planes, zero 3D scatter),
and real site JSON practical lights so Blender matches live UE 5.8 1:1.

Usage (AWS Machine #1 Tesla T4 GPU):
  /opt/blender/blender --background --python Tools/blender/render_pocket_parks_showcase.py -- \
    --out-dir SourceAssets/generated/tier3_sheets --samples 56 --parity-mode
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

if "--compose-only" not in sys.argv and "--dry-run" not in sys.argv:
    try:
        import bmesh
        import bpy
        from mathutils import Euler, Matrix, Vector
    except ImportError:
        bmesh = None  # type: ignore
        bpy = None  # type: ignore
        Euler = Matrix = Vector = None  # type: ignore
else:
    bmesh = None  # type: ignore
    bpy = None  # type: ignore
    Euler = Matrix = Vector = None  # type: ignore

import procedural_weathering as pw  # noqa: E402
import shared_material_spec_loader as smsl  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
PLACES_DIR = REPO_ROOT / "Content" / "Places"
GEN_DIR = REPO_ROOT / "SourceAssets" / "generated"
REGISTRY_PATH = GEN_DIR / "modular_master_registry.json"
DEFAULT_OUT_DIR = GEN_DIR / "tier3_sheets"
STATUE_EXPORT_DIR = GEN_DIR / "loc_kit" / "civic_plaza_statues_kit"


@dataclass(frozen=True)
class PlazaShotSpec:
    shot_id: str
    city: str  # "meridian" | "mos_karran"
    title: str
    subtitle: str
    site_json: str
    eye_xy: tuple[float, float]
    target_xy: tuple[float, float]
    ground_z: float
    eye_height_m: float
    target_height_m: float
    lens_mm: float
    mood: str  # "meridian_daylight" | "desert_golden"
    sun_azimuth_deg: float
    sun_elevation_deg: float
    bubble_radius_m: float = 82.0
    bubble_center_on_target: bool = False


PLAZA_SHOTS: tuple[PlazaShotSpec, ...] = (
    # --- ROW 1: PORT MERIDIAN ---
    PlazaShotSpec(
        shot_id="p1_meridian_overview",
        city="meridian",
        title="1. PORT MERIDIAN — ELEVATED 3/4 OVERVIEW (EAST FOUNDRY WEDGES)",
        subtitle="48 infill instances | non-parallel street wedges filled with paving, marble fountain, astrolabe, wind sculptures & olive trees",
        site_json="meridian_v2.json",
        eye_xy=(1912.0, -310.0),
        target_xy=(1969.0, -263.0),
        ground_z=11.30,
        eye_height_m=44.0,
        target_height_m=3.5,
        lens_mm=30.0,
        mood="meridian_daylight",
        sun_azimuth_deg=210.0,
        sun_elevation_deg=32.0,
        bubble_radius_m=125.0,
        bubble_center_on_target=True,
    ),
    PlazaShotSpec(
        shot_id="p2_meridian_astrolabe_park",
        city="meridian",
        title="2. PORT MERIDIAN — EYE-LEVEL POCKET PARK & ASTROLABE (WEST HARBOR)",
        subtitle="1.68m eye-level | gilded astrolabe centerpiece, sculpted olive planters, civic benches, streetlamp & hillside townhomes",
        site_json="meridian_v2.json",
        eye_xy=(-1664.2, 521.8),
        target_xy=(-1650.5, 525.8),
        ground_z=27.40,
        eye_height_m=1.68,
        target_height_m=2.35,
        lens_mm=28.0,
        mood="meridian_daylight",
        sun_azimuth_deg=225.0,
        sun_elevation_deg=28.0,
        bubble_radius_m=85.0,
        bubble_center_on_target=True,
    ),
    PlazaShotSpec(
        shot_id="p3_meridian_capitol_plaza",
        city="meridian",
        title="3. PORT MERIDIAN — EYE-LEVEL CIVIC PLAZA & WIND MONUMENT (CAPITOL)",
        subtitle="1.68m eye-level | kinetic wind sculpture, olive planter, civic bench, tall streetlamp, terraced habitats & maglev viaduct",
        site_json="meridian_v2.json",
        eye_xy=(426.2, 807.5),
        target_xy=(434.2, 820.5),
        ground_z=7.71,
        eye_height_m=1.68,
        target_height_m=2.75,
        lens_mm=27.0,
        mood="meridian_daylight",
        sun_azimuth_deg=178.0,
        sun_elevation_deg=29.0,
        bubble_radius_m=88.0,
        bubble_center_on_target=True,
    ),
    # --- ROW 2: MOS KARRAN ---
    PlazaShotSpec(
        shot_id="p4_mos_karran_overview",
        city="mos_karran",
        title="4. MOS KARRAN — ELEVATED 3/4 OVERVIEW (WALLED MEDINA PLAZAS)",
        subtitle="76 infill instances | golden-hour desert sandstone plaza tiles, cistern monuments, amphitheater benches & tight medina wedges",
        site_json="mos_karran_v2.json",
        eye_xy=(8.0, 214.0),
        target_xy=(54.0, 260.0),
        ground_z=14.38,
        eye_height_m=42.0,
        target_height_m=2.5,
        lens_mm=30.0,
        mood="desert_golden",
        sun_azimuth_deg=195.0,
        sun_elevation_deg=27.0,
        bubble_radius_m=110.0,
        bubble_center_on_target=True,
    ),
    PlazaShotSpec(
        shot_id="p5_mos_karran_monument_plaza",
        city="mos_karran",
        title="5. MOS KARRAN — EYE-LEVEL DESERT POCKET PLAZA & MONUMENT",
        subtitle="1.68m golden-hour | stepped plaza monument, sandstone tiles, civic planter benches, desert lantern & adobe bazaar stalls",
        site_json="mos_karran_v2.json",
        eye_xy=(161.2, 270.4),
        target_xy=(168.0, 281.2),
        ground_z=14.55,
        eye_height_m=1.68,
        target_height_m=2.45,
        lens_mm=26.0,
        mood="desert_golden",
        sun_azimuth_deg=188.0,
        sun_elevation_deg=24.0,
        bubble_radius_m=72.0,
        bubble_center_on_target=True,
    ),
    PlazaShotSpec(
        shot_id="p6_mos_karran_tight_wedge",
        city="mos_karran",
        title="6. MOS KARRAN — EYE-LEVEL TIGHT MEDINA WEDGE COURTYARD",
        subtitle="1.68m golden-hour | narrow triangular bare patch converted into cozy lantern-lit sandstone rest nook with bench & lamp arch",
        site_json="mos_karran_v2.json",
        eye_xy=(-66.8, -256.8),
        target_xy=(-56.5, -262.8),
        ground_z=2.57,
        eye_height_m=1.68,
        target_height_m=2.05,
        lens_mm=26.0,
        mood="desert_golden",
        sun_azimuth_deg=265.0,
        sun_elevation_deg=25.0,
        bubble_radius_m=68.0,
        bubble_center_on_target=True,
    ),
)


@dataclass(frozen=True)
class StatueHeroSpec:
    part_id: str
    title: str
    subtitle: str
    biome: str  # "temperate" | "arid"
    cam_dist_m: float
    cam_height_m: float
    target_z_m: float
    azimuth_deg: float  # degrees clockwise from +Y (front of statue)
    lens_mm: float = 50.0


STATUE_HERO_SPECS: tuple[StatueHeroSpec, ...] = (
    StatueHeroSpec(
        part_id="statue_meridian_navigator_monument_6m",
        title="1. MERIDIAN NAVIGATOR MONUMENT (6.2m)",
        subtitle="Tiered granite/limestone plinth | bronze Navigator + gilded orbital astrolabe rings",
        biome="temperate",
        cam_dist_m=9.6,
        cam_height_m=2.65,
        target_z_m=2.95,
        azimuth_deg=32.0,
    ),
    StatueHeroSpec(
        part_id="statue_concord_founder_obelisk_7m",
        title="2. CONCORD FOUNDER OBELISK (7.2m)",
        subtitle="Stepped civic pedestal | fluted granite shaft, bronze ribs & twin-wing crest",
        biome="temperate",
        cam_dist_m=11.0,
        cam_height_m=3.10,
        target_z_m=3.45,
        azimuth_deg=28.0,
    ),
    StatueHeroSpec(
        part_id="statue_kharis_waterbearer_fountain_5m",
        title="3. KHARIS WATERBEARER FOUNTAIN (5.2m)",
        subtitle="Carved sandstone octagonal basin | mineral-teal water, bronze figure & sun-dial arc",
        biome="arid",
        cam_dist_m=8.6,
        cam_height_m=2.55,
        target_z_m=2.45,
        azimuth_deg=34.0,
    ),
)


# ---------------------------------------------------------------------------
# GLB Index & Terrain Field Helper
# ---------------------------------------------------------------------------
def build_glb_index() -> dict[str, Path]:
    idx: dict[str, Path] = {}
    if REGISTRY_PATH.is_file():
        reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        for kit in reg.get("modular_kits", []):
            for p in kit.get("parts", []):
                glb = REPO_ROOT / p["visual_glb"]
                if glb.is_file():
                    idx[p["id"]] = glb
    for g in GEN_DIR.rglob("*.glb"):
        idx.setdefault(g.stem, g)
    return idx


def sample_terrace_field(tf: dict[str, Any], x: float, y: float) -> float:
    ox = float(tf["origin_x_m"])
    oy = float(tf["origin_y_m"])
    res = float(tf["grid_res_m"])
    gw = int(tf["grid_w"])
    gh = int(tf["grid_h"])
    hs = tf["heights_m"]
    fx = (x - ox) / res
    fy = (y - oy) / res
    ix = max(0, min(gw - 2, int(math.floor(fx))))
    iy = max(0, min(gh - 2, int(math.floor(fy))))
    tx = max(0.0, min(1.0, fx - ix))
    ty = max(0.0, min(1.0, fy - iy))
    h00 = float(hs[iy * gw + ix])
    h10 = float(hs[iy * gw + ix + 1])
    h01 = float(hs[(iy + 1) * gw + ix])
    h11 = float(hs[(iy + 1) * gw + ix + 1])
    return (h00 * (1.0 - tx) + h10 * tx) * (1.0 - ty) + (h01 * (1.0 - tx) + h11 * tx) * ty


def build_terrace_terrain_mesh(
    site_doc: dict[str, Any],
    origin_xy: tuple[float, float],
    ground_z: float,
    radius_m: float,
    mood: str,
    paving_pts: list[tuple[float, float, float]],
    *,
    profile: dict[str, Any] | None = None,
) -> Any | None:
    """Builds the real UE 5.8 `terrace_field` heightmesh under the city bubble so bare terrain
    between street slabs & buildings renders authentically instead of sky void (zero fake wet planes)."""
    tf = site_doc.get("terrace_field")
    if not tf or not tf.get("heights_m"):
        return None
    ox, oy = origin_xy
    step = 4.0
    half = radius_m * 1.15
    nx = int(math.ceil((2.0 * half) / step))
    ny = nx

    bm = bmesh.new()
    grid_verts: list[list[Any]] = []
    for iy in range(ny + 1):
        row_v = []
        ly = -half + iy * step
        wy = oy + ly
        for ix in range(nx + 1):
            lx = -half + ix * step
            wx = ox + lx
            wz = sample_terrace_field(tf, wx, wy) - 0.14
            # Ensure terrain sits cleanly beneath nearby paving/road tiles (zero z-fighting)
            for px, py, pz in paving_pts:
                if abs(wx - px) < 14.0 and abs(wy - py) < 14.0:
                    d2 = (wx - px) ** 2 + (wy - py) ** 2
                    if d2 < 14.0 * 14.0:
                        wz = min(wz, pz - 0.16)
            row_v.append(bm.verts.new((lx, ly, wz - ground_z)))
        grid_verts.append(row_v)

    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new((
                grid_verts[iy][ix],
                grid_verts[iy][ix + 1],
                grid_verts[iy + 1][ix + 1],
                grid_verts[iy + 1][ix],
            ))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("SiteTerraceTerrain")
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))

    spec_mi = "MI_PBR_DesertDirt" if mood == "desert_golden" else "MI_PBR_CliffRock"
    mat = smsl.build_cycles_material(
        spec_mi,
        mat_name=f"SiteTerraceTerrain_{spec_mi}",
        weathering_profile=profile,
        ground_z=0.0,
    )
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("SiteTerraceTerrain", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Cycles OPTIX + Physical Daylight / Golden-Hour Lighting
# ---------------------------------------------------------------------------
def setup_cycles(width: int, height: int, samples: int, exposure: float, *, subtle_bloom: bool = True) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.022
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 4
    sc.cycles.transparent_max_bounces = 6
    sc.cycles.volume_bounces = 0
    sc.cycles.sample_clamp_direct = 12.0
    sc.cycles.sample_clamp_indirect = 6.0
    sc.cycles.use_denoising = True

    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA", "METAL"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                if any(d.type == dev_type for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = (d.type == dev_type)
                    sc.cycles.device = "GPU"
                    sc.cycles.denoiser = "OPENIMAGEDENOISE"
                    print(f"[Cycles] Active GPU backend: {dev_type} (OIDN)", flush=True)
                    break
            except Exception:
                continue
    except Exception:
        sc.cycles.device = "CPU"

    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"

    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        sc.view_settings.view_transform = "Filmic"
    sc.view_settings.exposure = exposure

    if subtle_bloom:
        try:
            sc.use_nodes = True
            nt = sc.node_tree
            if nt is not None:
                rl = next((n for n in nt.nodes if n.type == "R_LAYERS"), None)
                comp = next((n for n in nt.nodes if n.type == "COMPOSITE"), None)
                if rl and comp:
                    glare = nt.nodes.new("CompositorNodeGlare")
                    glare.glare_type = "FOG_GLOW"
                    glare.quality = "MEDIUM"
                    glare.threshold = 2.8
                    glare.mix = -0.72
                    glare.size = 6
                    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
                    nt.links.new(glare.outputs["Image"], comp.inputs["Image"])
        except Exception:
            pass


def setup_physical_sky(
    mood: str,
    sun_azimuth_deg: float,
    sun_elevation_deg: float,
    *,
    bg_strength: float = 0.16,
) -> None:
    sc = bpy.context.scene
    world = bpy.data.worlds.new(f"World_{mood}")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    for st in ("MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "NISHITA", "HOSEK_WILKIE"):
        try:
            sky.sky_type = st
            break
        except Exception:
            continue

    is_desert = mood == "desert_golden"
    params = (
        ("sun_disc", True),
        ("sun_size", math.radians(1.2 if is_desert else 0.85)),
        ("sun_intensity", 0.68 if is_desert else 0.62),
        ("sun_elevation", math.radians(sun_elevation_deg)),
        ("sun_rotation", math.radians(sun_azimuth_deg)),
        ("altitude", 350.0 if is_desert else 120.0),
        ("air_density", 1.70 if is_desert else 1.25),
        ("dust_density", 3.40 if is_desert else 1.15),
        ("ozone_density", 0.85 if is_desert else 1.35),
    )
    for attr, val in params:
        if hasattr(sky, attr):
            try:
                setattr(sky, attr, val)
            except Exception:
                pass
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = bg_strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    sc.world = world


# ---------------------------------------------------------------------------
# Site Bubble Loader (Parity Mode + Linked Mesh Instancing + Real Site Lights)
# ---------------------------------------------------------------------------
def _apply_fallback_materials_to_template(
    pid: str,
    parts: list[tuple[Any, Matrix]],
    mood: str,
    palette_name: str,
    profile: dict[str, Any],
    *,
    parity_mode: bool = True,
) -> None:
    smsl_mood = "desert_golden" if mood == "desert_golden" else "meridian_dusk"
    fallback = None
    for mesh_data, _ in parts:
        needs_fix = (len(mesh_data.materials) == 0)
        if not needs_fix and len(mesh_data.materials) == 1:
            m0 = mesh_data.materials[0]
            if m0 is None or m0.name.startswith(("Material", "glTF_not_exported")):
                needs_fix = True
            elif pid.startswith("fs_") and m0.use_nodes and m0.node_tree:
                for n in m0.node_tree.nodes:
                    if n.type in ("VERTEX_COLOR", "ATTRIBUTE"):
                        needs_fix = True
                        break
        if needs_fix:
            if fallback is None:
                if parity_mode:
                    # Single-material structural lamp posts & banner pylons should be dark weathered metal, not whole-mesh emissive!
                    if any(tok in pid.lower() for tok in ("lantern_post", "street_lantern", "holo_banner_pylon")):
                        fallback = smsl.build_cycles_material(
                            "MI_PBR_ForgedGunmetal", weathering_profile=profile, ground_z=0.0,
                        )
                    else:
                        fallback = smsl.build_cycles_material_for_street_part(
                            pid, palette_name, smsl_mood, weathering_profile=profile, ground_z=0.0,
                        )
                else:
                    fallback = pw.build_architectural_fallback_material(
                        pid, palette_name, smsl_mood, profile, ground_z=0.0,
                    )
            mesh_data.materials.clear()
            mesh_data.materials.append(fallback)


def load_plaza_bubble(
    shot: PlazaShotSpec,
    site_doc: dict[str, Any],
    glb_index: dict[str, Path],
    *,
    parity_mode: bool = True,
) -> dict[str, Any]:
    cx, cy = shot.target_xy if shot.bubble_center_on_target else shot.eye_xy
    gz = shot.ground_z
    r2 = shot.bubble_radius_m * shot.bubble_radius_m

    smsl_mood = "desert_golden" if shot.mood == "desert_golden" else "meridian_dusk"
    pbr_theme = "kharis" if shot.mood == "desert_golden" else "market"
    # Clean civic weathering profile (no wet rain puddles in sunny parks!)
    prof = dict(pw.resolve_street_weathering(shot.shot_id, smsl_mood, weathering_mode="weathered"))
    if shot.mood == "meridian_daylight":
        prof["WetPuddleSheen"] = 0.0
        prof["DirtGrime"] = 0.22
        prof["FloorScuffDust"] = 0.20

    bp = site_doc["block_part_ids"]
    pal_names = site_doc.get("palette_names", [])
    infill_start = int(site_doc.get("plaza_void_infill_report", {}).get("instance_start_index", 10**9))

    selected_rows: list[tuple[bool, str, str, float, float, float, float, float, float, float]] = []
    unique_keys: set[tuple[str, str]] = set()
    paving_pts: list[tuple[float, float, float]] = []

    for idx, row in enumerate(site_doc.get("instances", [])):
        x, y, z = float(row[2]), float(row[3]), float(row[4])
        dx, dy = x - cx, y - cy
        if dx * dx + dy * dy > r2:
            continue
        pid = bp[int(row[0])]
        pidx = int(row[1]) if len(row) >= 2 else -1
        pal_name = str(pal_names[pidx]) if (0 <= pidx < len(pal_names)) else ""
        yaw = float(row[5])
        pitch = float(row[6]) if len(row) >= 7 else 0.0
        roll = float(row[7]) if len(row) >= 8 else 0.0
        scale = float(row[8]) if len(row) >= 9 else 1.0
        is_infill = idx >= infill_start
        selected_rows.append((is_infill, pid, pal_name, x, y, z, yaw, pitch, roll, scale))
        unique_keys.add((pid, pal_name))
        if any(k in pid for k in ("tile", "street", "road", "pad", "deckway", "plinth")):
            paving_pts.append((x, y, z))

    raw_glb_parts: dict[str, list[tuple[Any, Matrix]]] = {}
    templates: dict[tuple[str, str], list[tuple[Any, Matrix]]] = {}
    missing_pids: list[str] = []
    sc = bpy.context.scene

    for pid in sorted({k[0] for k in unique_keys}):
        glb = glb_index.get(pid)
        if glb is None or not glb.is_file():
            missing_pids.append(pid)
            continue
        before = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=str(glb))
        except Exception as exc:
            print(f"[WARN] Failed importing {glb.name}: {exc}", flush=True)
            continue
        bpy.context.view_layer.update()
        added = [o for o in bpy.data.objects if o not in before]
        parts: list[tuple[Any, Matrix]] = []
        for obj in added:
            if obj.type == "MESH" and obj.data is not None:
                parts.append((obj.data, obj.matrix_world.copy()))
        for obj in added:
            bpy.data.objects.remove(obj, do_unlink=True)
        raw_glb_parts[pid] = parts

    by_pid_pals: dict[str, list[str]] = {}
    for pid, pal_name in sorted(unique_keys):
        by_pid_pals.setdefault(pid, []).append(pal_name)

    for pid, pals in by_pid_pals.items():
        base_parts = raw_glb_parts.get(pid)
        if not base_parts:
            continue
        for pi_idx, pal_name in enumerate(pals):
            pal_parts = base_parts if pi_idx == 0 else [(md.copy(), lm.copy()) for md, lm in base_parts]
            _apply_fallback_materials_to_template(
                pid, pal_parts, shot.mood, pal_name, prof, parity_mode=parity_mode,
            )
            templates[(pid, pal_name)] = pal_parts

    placed_insts = 0
    infill_insts = 0
    statue_insts = 0
    for idx, (is_infill, pid, pal_name, x, y, z, yaw, pitch, roll, scale) in enumerate(selected_rows):
        parts = templates.get((pid, pal_name))
        if not parts:
            continue
        m_trans = Matrix.Translation((x - cx, y - cy, z - gz))
        m_rot = Euler((math.radians(roll), math.radians(pitch), math.radians(yaw)), "XYZ").to_matrix().to_4x4()
        m_scl = Matrix.Scale(scale, 4)
        m_world = m_trans @ m_rot @ m_scl
        for pi, (mesh_data, local_mat) in enumerate(parts):
            obj = bpy.data.objects.new(f"{pid}_{idx}_{pi}", mesh_data)
            obj.matrix_world = m_world @ local_mat
            sc.collection.objects.link(obj)
        placed_insts += 1
        if is_infill:
            infill_insts += 1
            if any(k in pid for k in ("astrolabe", "fountain", "wind_sculpture", "monolith", "jet_basin", "monument", "cistern", "banner_pylon", "statue")):
                statue_insts += 1

    # Upgrade materials strictly from canonical Content/Data/material_spec.json
    if parity_mode:
        w_stats = smsl.upgrade_scene_materials_from_spec(
            prof, pbr_theme=pbr_theme, mood=smsl_mood, shot_id=shot.shot_id, ground_z=0.0,
        )
    else:
        w_stats = pw.upgrade_untextured_glb_materials_and_weather(
            prof, mood=smsl_mood, shot_id=shot.shot_id, ground_z=0.0,
        )

    # Real site terrace_field heightmesh terrain under the bubble (zero fake wet planes)
    build_terrace_terrain_mesh(
        site_doc, (cx, cy), gz, shot.bubble_radius_m, shot.mood, paving_pts, profile=prof,
    )

    # Real site JSON practical lights within bubble
    light_count = 0
    for li, lt in enumerate(site_doc.get("lights", [])):
        pt = lt.get("point")
        if not pt or len(pt) < 3:
            continue
        lx, ly, lz = float(pt[0]), float(pt[1]), float(pt[2])
        if (lx - cx) ** 2 + (ly - cy) ** 2 > (shot.bubble_radius_m * 0.90) ** 2:
            continue
        kind = str(lt.get("kind", ""))
        col = lt.get("colour") or lt.get("color") or [1.0, 0.78, 0.42]
        lumens = float(lt.get("lumens_suggested") or lt.get("intensity") or 42000.0)
        energy = max(240.0, min(2200.0, lumens / 45.0))
        if kind == "interior_warm_glow":
            energy *= 0.45
        ld = bpy.data.lights.new(f"SiteLight_{li}_{kind}", type="POINT")
        ld.color = (float(col[0]), float(col[1]), float(col[2]))
        ld.energy = energy
        ld.shadow_soft_size = 0.40
        lo = bpy.data.objects.new(f"SiteLight_{li}", ld)
        lo.location = (lx - cx, ly - cy, lz - gz)
        sc.collection.objects.link(lo)
        light_count += 1

    if missing_pids:
        print(f"[WARN] {shot.shot_id}: {len(missing_pids)} missing GLBs: {missing_pids[:6]}", flush=True)

    return {
        "placed_instances": placed_insts,
        "infill_instances": infill_insts,
        "statue_instances": statue_insts,
        "unique_glbs": len(raw_glb_parts),
        "site_lights": light_count,
        "upgraded_spec_mats": w_stats.get("upgraded_spec", w_stats.get("upgraded_flat", 0)),
        "weathered_mats": w_stats.get("weathered", 0),
        "parity_mode": parity_mode,
    }


def render_plaza_shot(
    shot: PlazaShotSpec,
    site_doc: dict[str, Any],
    glb_index: dict[str, Path],
    out_png: Path,
    *,
    width: int,
    height: int,
    samples: int,
    parity_mode: bool = True,
) -> dict[str, Any]:
    t0 = time.time()
    exposure = -1.50 if shot.mood == "meridian_daylight" else -1.35
    setup_cycles(width, height, samples, exposure=exposure, subtle_bloom=True)
    setup_physical_sky(shot.mood, shot.sun_azimuth_deg, shot.sun_elevation_deg, bg_strength=0.16)
    stats = load_plaza_bubble(shot, site_doc, glb_index, parity_mode=parity_mode)

    cx, cy = shot.target_xy if shot.bubble_center_on_target else shot.eye_xy
    sc = bpy.context.scene
    cam_data = bpy.data.cameras.new(f"Cam_{shot.shot_id}")
    cam_data.lens = shot.lens_mm
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.1
    cam_data.clip_end = 600.0
    cam_obj = bpy.data.objects.new(f"Cam_{shot.shot_id}", cam_data)
    sc.collection.objects.link(cam_obj)
    sc.camera = cam_obj

    eye_local = Vector((shot.eye_xy[0] - cx, shot.eye_xy[1] - cy, shot.eye_height_m))
    tgt_local = Vector((shot.target_xy[0] - cx, shot.target_xy[1] - cy, shot.target_height_m))
    cam_obj.location = eye_local
    cam_obj.rotation_euler = (tgt_local - eye_local).normalized().to_track_quat("-Z", "Y").to_euler()

    out_png.parent.mkdir(parents=True, exist_ok=True)
    sc.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)

    dt = time.time() - t0
    stats["render_sec"] = round(dt, 1)
    print(
        f"[PocketParks] {shot.shot_id} rendered in {dt:.1f}s | insts={stats['placed_instances']} "
        f"(infill={stats['infill_instances']}, statues={stats['statue_instances']}, lights={stats['site_lights']})",
        flush=True,
    )
    return stats


# ---------------------------------------------------------------------------
# Sheet 2: Export & Render 3 Custom Tier-3 Civic Plaza Statues in Daylight
# ---------------------------------------------------------------------------
def export_and_render_statues(
    panels_dir: Path,
    *,
    width: int,
    height: int,
    samples: int,
    skip_export: bool = False,
) -> dict[str, Any]:
    from loc_kit import civic_plaza_statues_kit as cpsk

    manifest: dict[str, Any] = {}
    if not skip_export:
        print(f"[Statues] Exporting all 3 Tier-3 hero statues to {STATUE_EXPORT_DIR} ...", flush=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mats = cpsk.build_statue_materials(twilight=False)
        _cache, manifest = cpsk.build_civic_plaza_statues_cache(
            mats, export_dir=str(STATUE_EXPORT_DIR), verbose=True,
        )
    else:
        mpath = STATUE_EXPORT_DIR / "civic_plaza_statues_kit_manifest.json"
        if mpath.is_file():
            manifest = json.loads(mpath.read_text(encoding="utf-8"))

    by_id_meta = {m["id"]: m for m in manifest.get("modules", [])}
    out_stats: dict[str, Any] = {}

    for spec in STATUE_HERO_SPECS:
        t0 = time.time()
        glb_path = STATUE_EXPORT_DIR / f"{spec.part_id}.glb"
        if not glb_path.is_file():
            raise FileNotFoundError(f"Missing exported statue GLB: {glb_path}")

        is_arid = spec.biome == "arid"
        setup_cycles(width, height, samples, exposure=(-1.45 if is_arid else -1.55), subtle_bloom=True)
        # Front-3/4 sunlight (azimuth ~55 deg from +Y, shining right onto the +Y front face of each statue!)
        setup_physical_sky(
            "desert_golden" if is_arid else "meridian_daylight",
            sun_azimuth_deg=(62.0 if is_arid else 54.0),
            sun_elevation_deg=(28.0 if is_arid else 32.0),
            bg_strength=0.22,
        )

        # Build canonical 3-layer Cycles PBR materials BEFORE glTF import so the importer
        # cannot collide on `cps_*` material names with its raw COLOR_0 vertex-color stubs!
        statue_mats = cpsk.build_statue_materials(twilight=False)

        # Import REAL exported GLB to verify exact exported mesh, bounds & multi-material slots
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(glb_path))
        bpy.context.view_layer.update()
        imported = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]

        # Re-bind each multi-material slot to its full 3-layer Cycles PBR material
        for obj in imported:
            for si, m in enumerate(obj.data.materials):
                if m is None:
                    continue
                base_slot = m.name.split(".", 1)[0]
                if base_slot in statue_mats:
                    obj.data.materials[si] = statue_mats[base_slot]

        # Subtle chamfered stone presentation plinth & wide matte courtyard floor (flush at z=0.0)
        sc = bpy.context.scene
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=3.15, depth=0.14, location=(0.0, 0.0, -0.07))
        plinth = bpy.context.active_object
        plinth.name = "HeroStonePlinth"
        bev = plinth.modifiers.new("Bevel", "BEVEL")
        bev.width = 0.025
        bev.segments = 2
        plinth_mi = "MI_PBR_WarmSandstone" if is_arid else "MI_PBR_LimestoneClad"
        plinth.data.materials.append(smsl.build_cycles_material(plinth_mi, mat_name=f"Plinth_{plinth_mi}"))

        bpy.ops.mesh.primitive_plane_add(size=120.0, location=(0.0, 0.0, -0.14))
        floor = bpy.context.active_object
        floor.name = "HeroCourtyardFloor"
        floor_mi = "MI_PBR_DesertDirt" if is_arid else "MI_PBR_SealedConcrete"
        floor.data.materials.append(smsl.build_cycles_material(floor_mi, mat_name=f"Floor_{floor_mi}"))

        # Soft fill area light on shadow side so dark bronze folds & verdigris crevices read cleanly
        fill_ang = math.radians(spec.azimuth_deg - 68.0)
        fill_d = bpy.data.lights.new("SoftSkyFill", type="AREA")
        fill_d.energy = 1100.0
        fill_d.size = 5.5
        fill_d.color = (0.86, 0.92, 1.0) if not is_arid else (1.0, 0.90, 0.76)
        fill_o = bpy.data.objects.new("SoftSkyFill", fill_d)
        fill_o.location = (math.sin(fill_ang) * 7.5, math.cos(fill_ang) * 7.5, 4.2)
        fill_o.rotation_euler = (Vector((0.0, 0.0, spec.target_z_m)) - fill_o.location).normalized().to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(fill_o)

        # Front-3/4 portrait camera looking toward statue's +Y front face
        cam_data = bpy.data.cameras.new(f"Cam_{spec.part_id}")
        cam_data.lens = spec.lens_mm
        cam_data.sensor_width = 36.0
        cam_data.sensor_fit = "HORIZONTAL"
        cam_obj = bpy.data.objects.new(f"Cam_{spec.part_id}", cam_data)
        sc.collection.objects.link(cam_obj)
        sc.camera = cam_obj

        az = math.radians(spec.azimuth_deg)
        eye = Vector((math.sin(az) * spec.cam_dist_m, math.cos(az) * spec.cam_dist_m, spec.cam_height_m))
        tgt = Vector((0.0, 0.0, spec.target_z_m))
        cam_obj.location = eye
        cam_obj.rotation_euler = (tgt - eye).normalized().to_track_quat("-Z", "Y").to_euler()

        out_png = panels_dir / f"{spec.part_id}.png"
        out_png.parent.mkdir(parents=True, exist_ok=True)
        sc.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)

        dt = time.time() - t0
        meta = by_id_meta.get(spec.part_id, {})
        out_stats[spec.part_id] = {
            "tris": meta.get("tris", 0),
            "size_m": meta.get("size_m", []),
            "collision_tris": meta.get("collision_tris", 0),
            "render_sec": round(dt, 1),
        }
        print(
            f"[Statues] Rendered {spec.part_id} in {dt:.1f}s | tris={meta.get('tris', 0):,} | size={meta.get('size_m')}",
            flush=True,
        )
    return out_stats


# ---------------------------------------------------------------------------
# Sheet Compositors (PIL -> Crisp Budgeted JPEGs)
# ---------------------------------------------------------------------------
def _load_fonts():
    from PIL import ImageFont

    def _font(sz: int, bold: bool = True):
        cands = (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ) if bold else (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        )
        for fp in cands:
            if os.path.exists(fp):
                try:
                    return ImageFont.truetype(fp, sz)
                except Exception:
                    pass
        return ImageFont.load_default()

    return _font


def _save_budgeted_jpeg(canvas, out_jpg: Path, max_kb: int, qualities: tuple[int, ...] = (90, 86, 82, 78, 74)) -> None:
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    for q in qualities:
        canvas.save(out_jpg, format="JPEG", quality=q, optimize=True)
        if out_jpg.stat().st_size <= max_kb * 1024:
            break
    print(
        f"[Sheet] Saved {out_jpg} ({canvas.size[0]}x{canvas.size[1]}, {out_jpg.stat().st_size // 1024} KB, max={max_kb} KB)",
        flush=True,
    )


def compose_pocket_parks_3x2_sheet(
    panels_dir: Path,
    report_shots: dict[str, Any],
    out_jpg: Path,
    *,
    panel_w: int = 960,
    panel_h: int = 540,
) -> None:
    from PIL import Image, ImageDraw

    _font = _load_fonts()
    pad = 12
    top_hdr = 74
    cell_hdr = 44
    n_cols, n_rows = 3, 2
    W = pad * (n_cols + 1) + panel_w * n_cols
    H = top_hdr + pad * (n_rows + 1) + (cell_hdr + panel_h) * n_rows

    canvas = Image.new("RGB", (W, H), (10, 14, 20))
    dr = ImageDraw.Draw(canvas)

    dr.rectangle([0, 0, W, top_hdr], fill=(16, 22, 32))
    dr.rectangle([0, top_hdr - 3, W, top_hdr], fill=(64, 198, 240))
    dr.text(
        (18, 10),
        "PORT MERIDIAN & MOS KARRAN — PROCEDURAL POCKET PARKS, TRIANGULAR WEDGES & CIVIC PLAZAS (CYCLES PARITY)",
        fill=(244, 248, 255),
        font=_font(24, True),
    )
    dr.text(
        (18, 43),
        "Single-source material_spec.json PBR + real meridian_v2.json & mos_karran_v2.json plaza_void_infill_report instances + real terrace_field terrain | Zero Blender cheats",
        fill=(168, 192, 214),
        font=_font(14, False),
    )

    f_title = _font(14, True)
    f_sub = _font(11, False)
    f_badge = _font(11, True)

    for idx, shot in enumerate(PLAZA_SHOTS):
        r, c = divmod(idx, n_cols)
        x0 = pad + c * (panel_w + pad)
        y0 = top_hdr + pad + r * (cell_hdr + panel_h + pad)
        accent = (238, 162, 66) if shot.city == "mos_karran" else (64, 198, 240)

        dr.rectangle([x0, y0, x0 + panel_w, y0 + cell_hdr], fill=(20, 27, 38))
        dr.rectangle([x0, y0, x0 + 5, y0 + cell_hdr], fill=accent)
        dr.text((x0 + 12, y0 + 5), shot.title, fill=(242, 246, 252), font=f_title)
        dr.text((x0 + 12, y0 + 25), shot.subtitle, fill=(158, 182, 206), font=f_sub)

        st = report_shots.get(shot.shot_id, {})
        badge = f"INST:{st.get('placed_instances', 0)} | INFILL:{st.get('infill_instances', 0)} | ST:{st.get('statue_instances', 0)}"
        bw = dr.textlength(badge, font=f_badge)
        dr.text((x0 + panel_w - bw - 10, y0 + 6), badge, fill=accent, font=f_badge)

        png_path = panels_dir / f"{shot.shot_id}.png"
        if png_path.is_file():
            im = Image.open(png_path).convert("RGB")
            if im.size != (panel_w, panel_h):
                im = im.resize((panel_w, panel_h), Image.LANCZOS)
            canvas.paste(im, (x0, y0 + cell_hdr))
        dr.rectangle([x0, y0, x0 + panel_w - 1, y0 + cell_hdr + panel_h - 1], outline=(48, 62, 82), width=1)

    _save_budgeted_jpeg(canvas, out_jpg, max_kb=835, qualities=(88, 84, 80, 76, 72))


def compose_statues_3x1_sheet(
    panels_dir: Path,
    statue_stats: dict[str, Any],
    out_jpg: Path,
    *,
    panel_w: int = 640,
    panel_h: int = 780,
) -> None:
    from PIL import Image, ImageDraw

    _font = _load_fonts()
    pad = 12
    top_hdr = 72
    cell_hdr = 48
    n_cols = 3
    W = pad * (n_cols + 1) + panel_w * n_cols
    H = top_hdr + pad * 2 + cell_hdr + panel_h

    canvas = Image.new("RGB", (W, H), (10, 14, 20))
    dr = ImageDraw.Draw(canvas)

    dr.rectangle([0, 0, W, top_hdr], fill=(16, 22, 32))
    dr.rectangle([0, top_hdr - 3, W, top_hdr], fill=(236, 178, 72))
    dr.text(
        (18, 10),
        "CUSTOM TIER-3 HERO CIVIC PLAZA STATUES KIT — DAYLIGHT BEAUTY SHEET (CYCLES OPTIX)",
        fill=(244, 248, 255),
        font=_font(23, True),
    )
    dr.text(
        (18, 42),
        "Exported Nanite-ready GLBs + _c.glb colliders (Tools/blender/loc_kit/civic_plaza_statues_kit.py) | 100% opaque layered PBR | flush z_min=0.0 plinths",
        fill=(168, 192, 214),
        font=_font(13, False),
    )

    f_title = _font(14, True)
    f_sub = _font(11, False)
    f_badge = _font(11, True)

    for idx, spec in enumerate(STATUE_HERO_SPECS):
        x0 = pad + idx * (panel_w + pad)
        y0 = top_hdr + pad
        accent = (238, 162, 66) if spec.biome == "arid" else (74, 204, 244)

        dr.rectangle([x0, y0, x0 + panel_w, y0 + cell_hdr], fill=(20, 27, 38))
        dr.rectangle([x0, y0, x0 + 5, y0 + cell_hdr], fill=accent)
        dr.text((x0 + 12, y0 + 6), spec.title, fill=(242, 246, 252), font=f_title)
        dr.text((x0 + 12, y0 + 27), spec.subtitle, fill=(158, 182, 206), font=f_sub)

        st = statue_stats.get(spec.part_id, {})
        tris = st.get("tris", 0)
        sz = st.get("size_m") or []
        badge = f"{tris:,} tris" + (f" | {sz[0]:.1f}x{sz[1]:.1f}x{sz[2]:.1f}m" if len(sz) == 3 else "")
        bw = dr.textlength(badge, font=f_badge)
        dr.text((x0 + panel_w - bw - 10, y0 + 7), badge, fill=accent, font=f_badge)

        png_path = panels_dir / f"{spec.part_id}.png"
        if png_path.is_file():
            im = Image.open(png_path).convert("RGB")
            if im.size != (panel_w, panel_h):
                im = im.resize((panel_w, panel_h), Image.LANCZOS)
            canvas.paste(im, (x0, y0 + cell_hdr))
        dr.rectangle([x0, y0, x0 + panel_w - 1, y0 + cell_hdr + panel_h - 1], outline=(48, 62, 82), width=1)

    _save_budgeted_jpeg(canvas, out_jpg, max_kb=620, qualities=(90, 86, 82, 78))


# ---------------------------------------------------------------------------
# CLI & Main Entrypoint
# ---------------------------------------------------------------------------
def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    if argv is None:
        raw = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    else:
        raw = list(argv)
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    p.add_argument("--work-dir", default=str(GEN_DIR / "pocket_parks_showcase"))
    p.add_argument("--samples", type=int, default=56)
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--height", type=int, default=540)
    p.add_argument("--statue-width", type=int, default=640)
    p.add_argument("--statue-height", type=int, default=780)
    p.add_argument("--only", choices=("all", "parks", "statues"), default="all")
    p.add_argument("--shots", default="", help="Optional comma-separated shot_ids to render (e.g. p2_meridian_astrolabe_park,p6_mos_karran_tight_wedge)")
    p.add_argument("--parity-mode", action="store_true", default=True)
    p.add_argument("--no-parity-mode", dest="parity_mode", action="store_false")
    p.add_argument("--skip-existing", action="store_true")
    p.add_argument("--skip-statue-export", action="store_true")
    p.add_argument("--compose-only", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    return p.parse_args(raw)


def run_dry_check() -> dict[str, Any]:
    glb_idx = build_glb_index()
    shots_info = {}
    for s in PLAZA_SHOTS:
        jp = PLACES_DIR / s.site_json
        shots_info[s.shot_id] = {
            "city": s.city,
            "site_json_exists": jp.is_file(),
            "eye_xy": s.eye_xy,
            "target_xy": s.target_xy,
            "eye_height_m": s.eye_height_m,
            "mood": s.mood,
        }
    return {
        "indexed_glbs": len(glb_idx),
        "plaza_shots": shots_info,
        "statue_heroes": [s.part_id for s in STATUE_HERO_SPECS],
        "spec_summary": smsl.summarize_spec_parity(),
    }


def _compose_sheets(args: argparse.Namespace, work_dir: Path, out_dir: Path) -> None:
    panels_dir = work_dir / "panels"
    rep_path = work_dir / "pocket_parks_render_report.json"
    rep = json.loads(rep_path.read_text(encoding="utf-8")) if rep_path.is_file() else {}
    if args.only in ("all", "parks"):
        compose_pocket_parks_3x2_sheet(
            panels_dir,
            rep.get("plaza_shots", {}),
            out_dir / "pocket_parks_blender_showcase.jpg",
            panel_w=args.width,
            panel_h=args.height,
        )
    if args.only in ("all", "statues"):
        compose_statues_3x1_sheet(
            panels_dir,
            rep.get("statues", {}),
            out_dir / "civic_plaza_statues_t3_sheet.jpg",
            panel_w=args.statue_width,
            panel_h=args.statue_height,
        )


def main() -> int:
    args = _parse_args()
    if args.dry_run:
        print(json.dumps(run_dry_check(), indent=2))
        return 0

    out_dir = Path(args.out_dir)
    work_dir = Path(args.work_dir)
    panels_dir = work_dir / "panels"
    out_dir.mkdir(parents=True, exist_ok=True)
    panels_dir.mkdir(parents=True, exist_ok=True)

    if args.compose_only:
        _compose_sheets(args, work_dir, out_dir)
        return 0

    rep_path = work_dir / "pocket_parks_render_report.json"
    report: dict[str, Any] = (
        json.loads(rep_path.read_text(encoding="utf-8"))
        if rep_path.is_file()
        else {"parity_mode": args.parity_mode, "plaza_shots": {}, "statues": {}}
    )
    report["parity_mode"] = args.parity_mode

    if args.only in ("all", "parks"):
        glb_index = build_glb_index()
        print(f"[PocketParks] Indexed {len(glb_index)} Tier-3 GLBs", flush=True)
        site_cache: dict[str, dict[str, Any]] = {}
        wanted = {s.strip() for s in args.shots.split(",") if s.strip()} if args.shots else None
        for shot in PLAZA_SHOTS:
            if wanted is not None and shot.shot_id not in wanted:
                continue
            out_png = panels_dir / f"{shot.shot_id}.png"
            if args.skip_existing and out_png.is_file() and shot.shot_id in report.get("plaza_shots", {}):
                print(f"[PocketParks] Skipping existing {shot.shot_id}", flush=True)
                continue
            if shot.site_json not in site_cache:
                site_cache[shot.site_json] = json.loads((PLACES_DIR / shot.site_json).read_text(encoding="utf-8"))
            st = render_plaza_shot(
                shot,
                site_cache[shot.site_json],
                glb_index,
                out_png,
                width=args.width,
                height=args.height,
                samples=args.samples,
                parity_mode=args.parity_mode,
            )
            report.setdefault("plaza_shots", {})[shot.shot_id] = st
            rep_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    if args.only in ("all", "statues"):
        st_stats = export_and_render_statues(
            panels_dir,
            width=args.statue_width,
            height=args.statue_height,
            samples=max(args.samples, 56),
            skip_export=args.skip_statue_export,
        )
        report["statues"] = st_stats
        rep_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    try:
        import PIL  # noqa: F401
        _compose_sheets(args, work_dir, out_dir)
    except ImportError:
        py_bin = "/usr/bin/python3" if os.path.exists("/usr/bin/python3") else "python3"
        subprocess.run(
            [
                py_bin,
                str(Path(__file__).resolve()),
                "--compose-only",
                "--out-dir", str(out_dir),
                "--work-dir", str(work_dir),
                "--width", str(args.width),
                "--height", str(args.height),
                "--statue-width", str(args.statue_width),
                "--statue-height", str(args.statue_height),
                "--only", args.only,
            ],
            check=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

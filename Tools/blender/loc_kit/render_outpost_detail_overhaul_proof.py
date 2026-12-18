#!/usr/bin/env python3
"""Track M1 — Systematic Outpost & Megastructure "Big-Block" Detail Overhaul:
Batch GLB Re-Exporter + Camera-Locked BEFORE vs. AFTER Cycles OptiX Proof Renderer.

Modes:
  1. `--phase before`:
       Imports the EXISTING unmodified GLBs from `SourceAssets/generated/loc_kit/`,
       records BEFORE triangle/material metrics, and renders 6 camera-locked close-up / 3/4
       proof frames (`before_01..06.jpg`) into `SourceAssets/generated/outpost_detail_overhaul/`.
  2. `--phase export`:
       Runs all 9 upgraded kit generators in isolated factory scenes (preserving exact part
       names, pivots, footprints, walkable clearances & canonical `ARD35_MIL45_*` slots),
       and writes `export_summary.json`. Supports `--kits mine_v3,military_v4_5,...`.
  3. `--phase after`:
       Imports the NEWLY RE-EXPORTED GLBs under the EXACT SAME cameras, lighting & PBR shader
       enhancement, renders `after_01..06.jpg`, records `after_metrics.json`, and composes:
         - 6 crisp side-by-side BEFORE | AFTER comparison JPEGs (`pair_01..06_*.jpg`, < 480 KB)
         - 2 crisp 6-up comparison contact sheets (`sheet_1_*.jpg`, `sheet_2_*.jpg`, <= 1400x1000, < 480 KB)

ALWAYS run on live AWS NVIDIA L4 GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/render_outpost_detail_overhaul_proof.py \
      --sync-in SourceAssets/generated/loc_kit \
      --sync-out SourceAssets/generated/outpost_detail_overhaul -- --phase before --samples 48
"""

from __future__ import annotations

import argparse
import gc
import io
import json
import math
import os
import struct
import sys
import time
from pathlib import Path
from typing import Any

try:
    import bpy
    from mathutils import Euler, Vector
except ImportError:
    bpy = None  # type: ignore[assignment]
    Euler = None  # type: ignore[assignment]
    Vector = None  # type: ignore[assignment]

THIS_DIR = Path(__file__).resolve().parent
REPO_ROOT = THIS_DIR.parents[2]
if str(THIS_DIR.parent) not in sys.path:
    sys.path.insert(0, str(THIS_DIR.parent))

LOC_KIT_DIR = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit"
OUT_DIR = REPO_ROOT / "SourceAssets" / "generated" / "outpost_detail_overhaul"

ALL_KIT_IDS: list[str] = [
    "mine_v3",
    "mine_pit_kit",
    "military_v4_5",
    "refinery_v3",
    "starport_town_v2",
    "cargo_hub_v1",
    "arden_outpost_v1",
    "homestead_v3",
    "groundworks_kit",
]


# ---------------------------------------------------------------------------
# 6 Camera-Locked BEFORE vs. AFTER Showcase Scenes (All Major Overhaul Targets!)
# ---------------------------------------------------------------------------
SCENES: list[dict[str, Any]] = [
    {
        "idx": 1,
        "slug": "mining_bore_gantry",
        "title": "01. Mining Pit Bore Gantry Piers & Retaining Pit",
        "subtitle": "Deepvein Gorge / Crimson Maw: Bore Bridge Piers, Diagonal Struts, Viaduct Pier & Pit Retaining Wall",
        "eye": (80.0, -56.0, 26.0),
        "target": (22.0, 2.0, 26.0),
        "lens": 34.0,
        "sun_az_deg": 48.0,
        "sun_el_deg": 28.0,
        "ground_color": (0.24, 0.16, 0.12),
        "assets": [
            {"glb": "mine_v3/mn3_excavator_bore_bridge_84m.glb", "loc": (0.0, 0.0, 28.0), "rot": (0.0, 0.0, 0.0), "scale": 1.0},
            {"glb": "military_v4_5/m45_viaduct_pier_64m.glb", "loc": (58.0, 22.0, 44.0), "rot": (0.0, 0.0, 25.0), "scale": 0.62},
            {"glb": "mine_pit_kit/mp_pit_retaining_bench_32m.glb", "loc": (12.0, 28.0, 20.0), "rot": (0.0, 0.0, 0.0), "scale": 1.0},
            {"glb": "mine_pit_kit/mp_pit_corner_buttress_16m.glb", "loc": (-18.0, 26.0, 20.0), "rot": (0.0, 0.0, 0.0), "scale": 1.0},
        ],
    },
    {
        "idx": 2,
        "slug": "military_medium_fortress",
        "title": "02. Medium Military Fortress Blank Flank Walls",
        "subtitle": "Fort Dust-7 / Fort Halcyon: Garrison Hangar Monolith East+Rear Flanks, Roof & Command Bunker",
        "eye": (74.0, 52.0, 23.0),
        "target": (8.0, 6.0, 10.5),
        "lens": 35.0,
        "sun_az_deg": -125.0,
        "sun_el_deg": 26.0,
        "ground_color": (0.20, 0.21, 0.18),
        "assets": [
            {"glb": "military_v4_5/m45_garrison_hangar_monolith.glb", "loc": (0.0, 0.0, 0.0), "rot": (0.0, 0.0, 0.0), "scale": 1.0},
            {"glb": "military_v4_5/m45_outpost_command_bunker.glb", "loc": (54.0, 14.0, 0.0), "rot": (0.0, 0.0, 135.0), "scale": 1.0},
            {"glb": "military_v4_5/m45_squadron_hangar_34m.glb", "loc": (-22.0, 46.0, 0.0), "rot": (0.0, 0.0, -90.0), "scale": 0.92},
        ],
    },
    {
        "idx": 3,
        "slug": "military_citadel_bastion",
        "title": "03. Grand Military Citadel Bastion & Trench Cowl",
        "subtitle": "Citadel Vanguard / Red-Bastion: 320m Sloped Bastion Flank, 220m Upper Citadel, Trench Cowl & Viaduct Pier",
        "eye": (185.0, -108.0, 48.0),
        "target": (80.0, 12.0, 26.0),
        "lens": 34.0,
        "sun_az_deg": 42.0,
        "sun_el_deg": 27.0,
        "ground_color": (0.18, 0.20, 0.17),
        "assets": [
            {"glb": "military_v4_5/m45_grand_bastion_monolith_320m.glb", "loc": (0.0, 0.0, 0.0), "rot": (0.0, 0.0, 0.0), "scale": 1.0},
            {"glb": "military_v4_5/m45_grand_upper_citadel_220m.glb", "loc": (0.0, 20.0, 32.0), "rot": (0.0, 0.0, 0.0), "scale": 1.0},
            {"glb": "military_v4_5/m4_hangar_trench_cowl_64m.glb", "loc": (62.0, -48.0, 0.0), "rot": (0.0, 0.0, -20.0), "scale": 1.0},
            {"glb": "military_v4_5/m45_viaduct_pier_64m.glb", "loc": (124.0, -58.0, 40.0), "rot": (0.0, 0.0, 18.0), "scale": 0.58},
        ],
    },
    {
        "idx": 4,
        "slug": "refinery_crane_smelter",
        "title": "04. Refinery Smelter Flanks, Straddle Crane & Cryo Plinth",
        "subtitle": "Red-Slag Smelter: 96m Smelter Sloped Flank, 42m Crane A-Frame Legs & 32m Cryo Containment Bund",
        "eye": (114.0, -78.0, 28.0),
        "target": (46.0, -10.0, 18.0),
        "lens": 35.0,
        "sun_az_deg": 52.0,
        "sun_el_deg": 27.0,
        "ground_color": (0.21, 0.16, 0.13),
        "assets": [
            {"glb": "refinery_v3/rf3_smelter_bastion_96m.glb", "loc": (0.0, 0.0, 0.0), "rot": (0.0, 0.0, 0.0), "scale": 1.0},
            {"glb": "refinery_v3/rf3_straddle_gantry_crane_42m.glb", "loc": (72.0, -12.0, 0.0), "rot": (0.0, 0.0, 72.0), "scale": 1.0},
            {"glb": "refinery_v3/rf3_cryo_tank_monolith_32m.glb", "loc": (50.0, -46.0, 0.0), "rot": (0.0, 0.0, 22.0), "scale": 1.0},
        ],
    },
    {
        "idx": 5,
        "slug": "starport_cargo_flanks",
        "title": "05. Cargo Vault Shear Wall, Trade Hall Flank & Port Crane",
        "subtitle": "Osprey Freight / Kharis Starport: 44m Container Vault End Wall, 32m Trade Hall Side Wall & 48m Crane",
        "eye": (22.0, -82.0, 21.0),
        "target": (4.0, -2.0, 12.5),
        "lens": 33.0,
        "sun_az_deg": 55.0,
        "sun_el_deg": 28.0,
        "ground_color": (0.20, 0.19, 0.17),
        "assets": [
            {"glb": "cargo_hub_v1/cg1_automated_container_vault_44m.glb", "loc": (0.0, 10.0, 0.0), "rot": (0.0, 0.0, -32.0), "scale": 1.0},
            {"glb": "starport_town_v2/st2_customs_trade_hall_interior_32m.glb", "loc": (40.0, -14.0, 0.0), "rot": (0.0, 0.0, -22.0), "scale": 1.0},
            {"glb": "cargo_hub_v1/cg1_cantilever_port_crane_48m.glb", "loc": (-40.0, -8.0, 0.0), "rot": (0.0, 0.0, 22.0), "scale": 0.88},
        ],
    },
    {
        "idx": 6,
        "slug": "outpost_groundworks",
        "title": "06. Outpost Cliff Abutment, Pad Skirt, Crusher & Groundworks",
        "subtitle": "Arden & Frontier Sites: 28m Cliff Apron, 22m Homestead Pad Skirt, 52m Ore Crusher & Retaining Walls",
        "eye": (46.0, -64.0, 16.0),
        "target": (-2.0, 0.0, 9.5),
        "lens": 34.0,
        "sun_az_deg": 50.0,
        "sun_el_deg": 26.0,
        "ground_color": (0.17, 0.20, 0.15),
        "assets": [
            {"glb": "arden_outpost_v1/ard_cliff_starport_apron_28m.glb", "loc": (0.0, 4.0, 14.0), "rot": (0.0, 0.0, 16.0), "scale": 1.0},
            {"glb": "mine_v3/mn3_ore_crusher_monolith_52m.glb", "loc": (-34.0, 18.0, 8.8), "rot": (0.0, 0.0, 38.0), "scale": 0.62},
            {"glb": "homestead_v3/hs3_frontier_pad_apron_22m.glb", "loc": (30.0, -10.0, 2.8), "rot": (0.0, 0.0, 45.0), "scale": 1.0},
            {"glb": "groundworks_kit/gw_retaining_embankment_wall_16m.glb", "loc": (4.0, -24.0, 7.5), "rot": (0.0, 0.0, -12.0), "scale": 1.0},
            {"glb": "groundworks_kit/gw_concrete_terrace_pad_24m.glb", "loc": (-22.0, -26.0, 5.76), "rot": (0.0, 0.0, 18.0), "scale": 0.72},
        ],
    },
]


# ---------------------------------------------------------------------------
# Cycles OptiX Setup & Identical Architectural PBR Enhancer for GLB Imports
# ---------------------------------------------------------------------------
def configure_cycles_gpu(scene: bpy.types.Scene, width: int, height: int, samples: int) -> None:
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons.get("cycles")
    gpu_ok = False
    if prefs is not None:
        cp = prefs.preferences
        for dev_type in ("OPTIX", "CUDA"):
            try:
                cp.compute_device_type = dev_type
                cp.get_devices()
                devs = [d for d in cp.devices if d.type == dev_type]
                if devs:
                    for d in cp.devices:
                        d.use = (d.type == dev_type)
                    scene.cycles.device = "GPU"
                    gpu_ok = True
                    print(f"[GPU] Cycles using {dev_type}: {[d.name for d in devs]}", flush=True)
                    break
            except Exception:
                continue
    if not gpu_ok:
        scene.cycles.device = "CPU"
        print("[GPU] Warning: fallback to CPU", flush=True)

    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 88

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = -1.65


def setup_world_and_ground(scene: bpy.types.Scene, sun_az_deg: float, sun_el_deg: float, ground_rgb: tuple[float, float, float]) -> None:
    # Crisp Nishita physical sky with raking sun so 3D architectural relief casts razor shadows!
    world = bpy.data.worlds.new("ProofWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.42
    sky = nt.nodes.new("ShaderNodeTexSky")
    for st in ("MULTIPLE_SCATTERING", "NISHITA", "HOSEK_WILKIE"):
        try:
            sky.sky_type = st
            break
        except Exception:
            continue
    if hasattr(sky, "sun_disc"):
        sky.sun_disc = True
    sky.sun_elevation = math.radians(sun_el_deg)
    sky.sun_rotation = math.radians(sun_az_deg)
    for attr, val in (("air_density", 1.15), ("dust_density", 1.25), ("ozone_density", 1.0)):
        if hasattr(sky, attr):
            setattr(sky, attr, val)
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Matte textured ground plane at Z = 0.0
    bpy.ops.mesh.primitive_plane_add(size=1200.0, location=(0.0, 0.0, 0.0))
    g_obj = bpy.context.active_object
    g_obj.name = "ProofGround"
    gmat = bpy.data.materials.new("ProofGroundMat")
    gmat.use_nodes = True
    gnt = gmat.node_tree
    gbsdf = gnt.nodes.get("Principled BSDF")
    geom = gnt.nodes.new("ShaderNodeNewGeometry")
    noise = gnt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.14
    noise.inputs["Detail"].default_value = 6.0
    mix = gnt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (ground_rgb[0] * 0.72, ground_rgb[1] * 0.72, ground_rgb[2] * 0.72, 1.0)
    mix.inputs[7].default_value = (ground_rgb[0] * 1.18, ground_rgb[1] * 1.18, ground_rgb[2] * 1.18, 1.0)
    gnt.links.new(geom.outputs["Position"], noise.inputs["Vector"])
    gnt.links.new(noise.outputs["Fac"], mix.inputs[0])
    gnt.links.new(mix.outputs[2], gbsdf.inputs["Base Color"])
    gbsdf.inputs["Roughness"].default_value = 0.90
    bump = gnt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.08
    gnt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    gnt.links.new(bump.outputs["Normal"], gbsdf.inputs["Normal"])
    g_obj.data.materials.append(gmat)


def enhance_imported_materials_for_clay_pbr_parity() -> None:
    """Adds subtle identical AO-cavity shading + world micro-grain to ALL imported GLB materials
    (applied identically in BEFORE and AFTER so flat slabs vs 3D details read with razor clarity!)."""
    for mat in bpy.data.materials:
        if mat is None or not mat.use_nodes or mat.name.startswith("ProofGround"):
            continue
        if mat.get("_m1_enhanced"):
            continue
        nt = mat.node_tree
        bsdf = None
        for n in nt.nodes:
            if n.type == "BSDF_PRINCIPLED":
                bsdf = n
                break
        if bsdf is None:
            continue
        # Leave pure emissive / glass / visor slots clean
        lname = mat.name.lower()
        if any(k in lname for k in ("emissive", "emi_", "molten", "flare", "plasma", "laser", "skybeam", "glass", "visor", "water", "window", "alert", "ui_", "signage", "pad_deck", "pad_surface")):
            mat["_m1_enhanced"] = True
            continue
        em_in = bsdf.inputs.get("Emission Strength")
        if em_in is not None and em_in.default_value > 0.25 and not em_in.is_linked:
            mat["_m1_enhanced"] = True
            continue

        base_in = bsdf.inputs["Base Color"]
        if base_in.is_linked:
            mat["_m1_enhanced"] = True
            continue

        orig_col = tuple(base_in.default_value)
        # Legacy PLACEHOLDER-exported GLBs import as unshaded (0.8, 0.8, 0.8) pure white;
        # remap pure placeholder white to crisp mid-tone architectural clay gray so BEFORE shots never blow out!
        if orig_col[0] > 0.72 and orig_col[1] > 0.72 and orig_col[2] > 0.72 and bsdf.inputs["Metallic"].default_value < 0.08:
            orig_col = (0.34, 0.36, 0.39, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.62
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 0.55
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.62
        nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.only_local = False
        ao.inputs["Distance"].default_value = 2.6

        # Darken crevices strongly via AO so 3D trusses, louvers, ribs & seams pop!
        ao_pow = nt.nodes.new("ShaderNodeMath")
        ao_pow.operation = "POWER"
        ao_pow.inputs[1].default_value = 1.65
        nt.links.new(ao.outputs["AO"], ao_pow.inputs[0])

        # Subtle world-space breakup so concrete & painted metal aren't flat plastic
        col_var = nt.nodes.new("ShaderNodeMix")
        col_var.data_type = "RGBA"
        col_var.inputs[6].default_value = (orig_col[0] * 0.86, orig_col[1] * 0.86, orig_col[2] * 0.86, 1.0)
        col_var.inputs[7].default_value = (min(1.0, orig_col[0] * 1.12), min(1.0, orig_col[1] * 1.12), min(1.0, orig_col[2] * 1.12), 1.0)
        nt.links.new(noise.outputs["Fac"], col_var.inputs[0])

        col_ao = nt.nodes.new("ShaderNodeMix")
        col_ao.data_type = "RGBA"
        col_ao.blend_type = "MULTIPLY"
        col_ao.inputs[0].default_value = 0.78
        nt.links.new(col_var.outputs[2], col_ao.inputs[6])
        nt.links.new(ao_pow.outputs["Value"], col_ao.inputs[7])
        nt.links.new(col_ao.outputs[2], base_in)

        if not bsdf.inputs["Normal"].is_linked:
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.18
            bump.inputs["Distance"].default_value = 0.03
            nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        mat["_m1_enhanced"] = True


def set_camera(scene: bpy.types.Scene, eye: tuple[float, float, float], target: tuple[float, float, float], lens: float) -> None:
    cam_data = bpy.data.cameras.new("ProofCam")
    cam_data.lens = lens
    cam_data.clip_start = 0.5
    cam_data.clip_end = 4000.0
    cam_obj = bpy.data.objects.new("ProofCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector(eye)
    direction = Vector(target) - Vector(eye)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj


def import_glb_at(glb_rel: str, loc: tuple[float, float, float], rot_deg: tuple[float, float, float], scale: float) -> tuple[int, int]:
    """Imports a GLB into the current scene, wraps its root objects under a parent Empty at (loc, rot, scale),
    and returns `(tri_count, mat_slot_count)`."""
    path = LOC_KIT_DIR / glb_rel
    if not path.is_file():
        raise FileNotFoundError(f"Missing GLB: {path}")
    before_objs = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new_objs = [o for o in bpy.data.objects if o not in before_objs]
    roots = [o for o in new_objs if o.parent is None]

    parent = bpy.data.objects.new(f"Inst_{path.stem}", None)
    bpy.context.scene.collection.objects.link(parent)
    parent.location = Vector(loc)
    parent.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    parent.scale = (scale, scale, scale)

    tris = 0
    mats_used: set[str] = set()
    for r in roots:
        r.parent = parent
    for o in new_objs:
        if o.type == "MESH" and o.data is not None:
            o.data.calc_loop_triangles()
            tris += len(o.data.loop_triangles)
            for m in o.data.materials:
                if m is not None:
                    mats_used.add(m.name)
    return tris, len(mats_used)


def render_phase(phase: str, samples: int, width: int, height: int) -> dict[str, Any]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    metrics: dict[str, Any] = {"phase": phase, "scenes": []}
    for sc_spec in SCENES:
        t0 = time.time()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        configure_cycles_gpu(scene, width, height, samples)
        setup_world_and_ground(scene, sc_spec["sun_az_deg"], sc_spec["sun_el_deg"], sc_spec["ground_color"])

        scene_tris = 0
        asset_stats: list[dict[str, Any]] = []
        for a in sc_spec["assets"]:
            tris, n_mats = import_glb_at(a["glb"], a["loc"], a["rot"], a["scale"])
            scene_tris += tris
            asset_stats.append({"glb": a["glb"], "tris": tris, "mats": n_mats})

        enhance_imported_materials_for_clay_pbr_parity()
        set_camera(scene, sc_spec["eye"], sc_spec["target"], sc_spec["lens"])

        out_path = OUT_DIR / f"{phase}_{sc_spec['idx']:02d}_{sc_spec['slug']}.jpg"
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        print(
            f"[PROOF-{phase.upper()}] ({sc_spec['idx']}/6) {out_path.name:40s} | "
            f"{scene_tris:9,d} tris | {dt:.1f}s",
            flush=True,
        )
        metrics["scenes"].append({
            "idx": sc_spec["idx"],
            "slug": sc_spec["slug"],
            "title": sc_spec["title"],
            "subtitle": sc_spec["subtitle"],
            "file": out_path.name,
            "total_tris": scene_tris,
            "assets": asset_stats,
            "render_s": round(dt, 1),
        })
        gc.collect()

    mpath = OUT_DIR / f"{phase}_metrics.json"
    mpath.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    return metrics


# ---------------------------------------------------------------------------
# Batch Re-Export All 9 Upgraded Kits (Zero Collision, Canonical Slots Intact)
# ---------------------------------------------------------------------------
def _glb_quick_stats(glb_path: Path) -> tuple[int, list[str]]:
    """Fast binary glTF 2.0 header parser returning `(material_count, material_names)`."""
    raw = glb_path.read_bytes()
    if len(raw) < 20 or raw[:4] != b"glTF":
        raise RuntimeError(f"Invalid GLB: {glb_path}")
    json_len, json_type = struct.unpack_from("<II", raw, 12)
    if json_type != 0x4E4F534A:
        raise RuntimeError(f"Invalid GLB JSON chunk: {glb_path}")
    j = json.loads(raw[20 : 20 + json_len].decode("utf-8"))
    mats = [str(m.get("name", "")) for m in j.get("materials", [])]
    return len(mats), mats


def run_batch_export(selected_kits: list[str]) -> dict[str, Any]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    summary: dict[str, Any] = {"kits": {}}
    t_all = time.time()

    for kit_id in selected_kits:
        t0 = time.time()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        print(f"\n[EXPORT] === Re-exporting kit: {kit_id} ===", flush=True)
        if kit_id == "mine_v3":
            from loc_kit import mine_v3_kit
            mine_v3_kit.main()
        elif kit_id == "mine_pit_kit":
            from loc_kit import mine_pit_kit
            mine_pit_kit.main()
        elif kit_id == "military_v4_5":
            from loc_kit import preview_arden_v35_hero_megastructures as v35
            v35.export_curated_mil45_hero_glbs()
        elif kit_id == "refinery_v3":
            from loc_kit import refinery_v3_kit
            refinery_v3_kit.main()
        elif kit_id == "starport_town_v2":
            from loc_kit import starport_town_v2_kit
            starport_town_v2_kit.main()
        elif kit_id == "cargo_hub_v1":
            from loc_kit import cargo_hub_v1_kit
            cargo_hub_v1_kit.main()
        elif kit_id == "arden_outpost_v1":
            from loc_kit import arden_outpost_v1_kit
            arden_outpost_v1_kit.main()
        elif kit_id == "homestead_v3":
            from loc_kit import homestead_v3_kit
            homestead_v3_kit.main()
        elif kit_id == "groundworks_kit":
            from loc_kit import groundworks_kit
            groundworks_kit.main()
        else:
            raise ValueError(f"Unknown kit_id: {kit_id}")

        kdir = LOC_KIT_DIR / kit_id
        glbs = sorted(kdir.glob("*.glb"))
        bad_mats = []
        mat_counts = {}
        for g in glbs:
            nm, mnames = _glb_quick_stats(g)
            mat_counts[g.name] = nm
            if nm < 1:
                bad_mats.append(g.name)
        dt = time.time() - t0
        summary["kits"][kit_id] = {
            "glb_count": len(glbs),
            "empty_mat_glbs": bad_mats,
            "elapsed_s": round(dt, 1),
        }
        print(f"[EXPORT] Kit {kit_id} DONE: {len(glbs)} GLBs verified ({len(bad_mats)} empty-mat) in {dt:.1f}s", flush=True)
        gc.collect()

    summary["total_s"] = round(time.time() - t_all, 1)
    (OUT_DIR / "export_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


# ---------------------------------------------------------------------------
# Crisp < 480 KB Side-by-Side BEFORE | AFTER Pairs & 6-Up Contact Sheets
# ---------------------------------------------------------------------------
def _save_jpeg_under_limit(img, out_path: Path, max_bytes: int = 465_000, start_q: int = 88) -> int:
    for q in range(start_q, 45, -4):
        buf = io.BytesIO()
        img.convert("RGB").save(buf, format="JPEG", quality=q, optimize=True, progressive=True)
        data = buf.getvalue()
        if len(data) <= max_bytes:
            out_path.write_bytes(data)
            return len(data)
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="JPEG", quality=48, optimize=True)
    data = buf.getvalue()
    out_path.write_bytes(data)
    return len(data)


def _load_font(size: int):
    from PIL import ImageFont
    for candidate in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ):
        if os.path.isfile(candidate):
            try:
                return ImageFont.truetype(candidate, size)
            except Exception:
                pass
    return ImageFont.load_default()


def compose_comparison_outputs(before_metrics: dict[str, Any], after_metrics: dict[str, Any]) -> None:
    from PIL import Image, ImageDraw

    b_by_idx = {s["idx"]: s for s in before_metrics["scenes"]}
    a_by_idx = {s["idx"]: s for s in after_metrics["scenes"]}

    f_title = _load_font(19)
    f_sub = _load_font(13)
    f_badge = _load_font(15)
    f_sheet_h = _load_font(20)
    f_sheet_row = _load_font(14)

    pair_images: list[tuple[dict[str, Any], Image.Image, Image.Image, int, int]] = []

    for sc in SCENES:
        idx = sc["idx"]
        bm = b_by_idx[idx]
        am = a_by_idx[idx]
        im_b = Image.open(OUT_DIR / bm["file"]).convert("RGB")
        im_a = Image.open(OUT_DIR / am["file"]).convert("RGB")
        bt, at = int(bm["total_tris"]), int(am["total_tris"])
        pair_images.append((sc, im_b, im_a, bt, at))

        # 1. Individual 1400x512 side-by-side BEFORE | AFTER comparison pair (< 480 KB, <= 1400x1000)
        pw, ph = 685, 430
        pad, header_h = 10, 62
        canvas_w = pad * 3 + pw * 2
        canvas_h = header_h + ph + pad * 2
        canvas = Image.new("RGB", (canvas_w, canvas_h), (16, 18, 22))
        draw = ImageDraw.Draw(canvas)

        rb = im_b.resize((pw, ph), Image.Resampling.LANCZOS)
        ra = im_a.resize((pw, ph), Image.Resampling.LANCZOS)
        canvas.paste(rb, (pad, header_h))
        canvas.paste(ra, (pad * 2 + pw, header_h))

        # Header title & delta stats
        pct = ((at - bt) / max(1, bt)) * 100.0
        draw.text((pad + 4, 8), f"{sc['title']}  |  BEFORE vs. AFTER (+{at - bt:,d} tris, {pct:+.0f}%)", fill=(242, 245, 248), font=f_title)
        draw.text((pad + 4, 34), sc["subtitle"], fill=(176, 186, 198), font=f_sub)

        # Corner badges on BEFORE & AFTER panels
        draw.rectangle([pad + 8, header_h + 8, pad + 260, header_h + 36], fill=(120, 26, 26))
        draw.text((pad + 16, header_h + 13), f"BEFORE  ({bt:,d} tris)", fill=(255, 236, 236), font=f_badge)

        ax0 = pad * 2 + pw
        draw.rectangle([ax0 + 8, header_h + 8, ax0 + 275, header_h + 36], fill=(22, 108, 56))
        draw.text((ax0 + 16, header_h + 13), f"AFTER  ({at:,d} tris)", fill=(232, 255, 240), font=f_badge)

        pair_path = OUT_DIR / f"pair_{idx:02d}_{sc['slug']}.jpg"
        nb = _save_jpeg_under_limit(canvas, pair_path, max_bytes=450_000)
        print(f"[PAIR] {pair_path.name:42s} | {canvas_w}x{canvas_h} | {nb / 1024.0:5.1f} KB", flush=True)

    # 2. Two crisp 6-up comparison contact sheets (<= 1400x1000, < 480 KB!)
    sheet_specs = [
        (
            "sheet_1_mining_and_military_overhaul.jpg",
            "TRACK M1 OVERHAUL SHEET 1/2 — MINING PIT GANTRY & MILITARY FORTRESS BIG-BLOCKS (BEFORE vs. AFTER)",
            pair_images[0:3],
        ),
        (
            "sheet_2_refinery_starport_outpost_overhaul.jpg",
            "TRACK M1 OVERHAUL SHEET 2/2 — REFINERY, STARPORT, CARGO, OUTPOST & GROUNDWORKS (BEFORE vs. AFTER)",
            pair_images[3:6],
        ),
    ]
    for s_name, s_title, rows in sheet_specs:
        sw, sh = 1380, 980
        pad = 10
        top_h = 44
        row_label_h = 24
        row_avail = (sh - top_h - pad * 4) // 3
        cell_h = row_avail - row_label_h
        cell_w = (sw - pad * 3) // 2

        sheet = Image.new("RGB", (sw, sh), (14, 16, 20))
        draw = ImageDraw.Draw(sheet)
        draw.rectangle([0, 0, sw, top_h], fill=(24, 28, 36))
        draw.text((14, 11), s_title, fill=(245, 248, 252), font=f_sheet_h)

        for r_i, (sc, im_b, im_a, bt, at) in enumerate(rows):
            y0 = top_h + pad + r_i * (row_avail + pad)
            pct = ((at - bt) / max(1, bt)) * 100.0
            draw.text(
                (pad + 4, y0 + 2),
                f"{sc['title']}  —  {sc['subtitle']}  [{bt:,d} -> {at:,d} tris ({pct:+.0f}%)]",
                fill=(228, 234, 242),
                font=f_sheet_row,
            )
            iy = y0 + row_label_h
            rb = im_b.resize((cell_w, cell_h), Image.Resampling.LANCZOS)
            ra = im_a.resize((cell_w, cell_h), Image.Resampling.LANCZOS)
            sheet.paste(rb, (pad, iy))
            sheet.paste(ra, (pad * 2 + cell_w, iy))

            draw.rectangle([pad + 6, iy + 6, pad + 185, iy + 28], fill=(120, 26, 26))
            draw.text((pad + 12, iy + 9), f"BEFORE ({bt:,d})", fill=(255, 236, 236), font=f_sub)
            ax0 = pad * 2 + cell_w
            draw.rectangle([ax0 + 6, iy + 6, ax0 + 195, iy + 28], fill=(22, 108, 56))
            draw.text((ax0 + 12, iy + 9), f"AFTER ({at:,d})", fill=(232, 255, 240), font=f_sub)

        spath = OUT_DIR / s_name
        nb = _save_jpeg_under_limit(sheet, spath, max_bytes=455_000)
        print(f"[SHEET] {spath.name:44s} | {sw}x{sh} | {nb / 1024.0:5.1f} KB", flush=True)

    # Also ensure raw before_01..06 and after_01..06 are < 480 KB just in case
    for jpg in sorted(OUT_DIR.glob("*.jpg")):
        if jpg.stat().st_size > 475_000:
            im = Image.open(jpg).convert("RGB")
            nb = _save_jpeg_under_limit(im, jpg, max_bytes=450_000)
            print(f"[COMPRESS] {jpg.name:42s} -> {nb / 1024.0:5.1f} KB", flush=True)


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Track M1 Outpost Detail Overhaul Exporter & Proof Renderer")
    ap.add_argument("--phase", choices=("before", "export", "after", "compose"), required=True)
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=800)
    ap.add_argument("--kits", type=str, default=",".join(ALL_KIT_IDS))
    return ap.parse_args(argv)


def main() -> None:
    args = parse_args()
    if args.phase == "before":
        render_phase("before", args.samples, args.width, args.height)
    elif args.phase == "export":
        kits = [k.strip() for k in args.kits.split(",") if k.strip()]
        run_batch_export(kits)
    elif args.phase == "after":
        after_m = render_phase("after", args.samples, args.width, args.height)
        b_path = OUT_DIR / "before_metrics.json"
        if b_path.is_file():
            before_m = json.loads(b_path.read_text(encoding="utf-8"))
            try:
                compose_comparison_outputs(before_m, after_m)
            except ImportError as exc:
                print(f"[INFO] Pillow not in Blender Python ({exc}); run local compose script after sync!", flush=True)
        else:
            print("[WARN] before_metrics.json not found; skipping side-by-side composition", flush=True)
    elif args.phase == "compose":
        before_m = json.loads((OUT_DIR / "before_metrics.json").read_text(encoding="utf-8"))
        after_m = json.loads((OUT_DIR / "after_metrics.json").read_text(encoding="utf-8"))
        compose_comparison_outputs(before_m, after_m)


if __name__ == "__main__":
    main()

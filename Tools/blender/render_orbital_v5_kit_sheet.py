#!/usr/bin/env python3
"""Renders a crisp 10-panel (5x2) Metal/Cycles Zero-G Space Showcase Sheet for `orbital_v5_kit`
(NO studio floor — true 360° zero-G orbital key + planetary albedo bounce lighting!).
"""

from __future__ import annotations

import json
import math
import os
import sys
import tempfile
from pathlib import Path

import bpy  # type: ignore[import-not-found]
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
LOC_KIT = HERE / "loc_kit"
PROJECT = HERE.parents[1]
for p in (str(HERE), str(LOC_KIT)):
    if p not in sys.path:
        sys.path.insert(0, p)

import orbital_v5_kit as orb5  # noqa: E402
import tier3_qa_gate as qa  # noqa: E402

KIT_DIR = PROJECT / "SourceAssets" / "generated" / "loc_kit" / "orbital_v5_kit"
OUT_SHEET = PROJECT / "SourceAssets" / "generated" / "tier3_sheets" / "orbital_v5_kit_sheet.jpg"

# Per-module hero framing: (az_deg, el_deg, dist_mult, lens_mm)
CAMERA_PRESETS: dict[str, tuple[float, float, float, float]] = {
    "orb5_ring_arc_heavy_90deg":           (-38.0,  26.0, 1.85, 36.0),
    "orb5_ring_endcap_bulkhead":           ( 34.0,  18.0, 2.05, 40.0),
    "orb5_ring_thruster_nacelle_pod":      ( 38.0,  22.0, 2.10, 42.0),
    "orb5_central_axle_hub_core":          (-36.0,  20.0, 2.35, 38.0),
    "orb5_radial_spoke_truss_72m":         (-34.0,  22.0, 1.75, 38.0),
    "orb5_twin_blade_spire_180m":          (-42.0,  12.0, 2.45, 32.0),
    "orb5_ventral_keel_tank_spire_210m":   (-35.0,  10.0, 2.50, 32.0),
    "orb5_axial_cargo_rack_boom_180m":     (-32.0,  20.0, 1.72, 34.0),
    "orb5_parallel_hangar_dock_wings_130m":(-42.0, -24.0, 1.85, 36.0),  # Underside ventral 3/4 check!
    "orb5_outrigger_dock_arm_120m":        (-34.0,  24.0, 1.65, 36.0),
}


def setup_zero_g_cycles(cell_w: int, cell_h: int, samples: int = 24) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev in ("METAL", "OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dev
                prefs.get_devices()
                if any(d.type == dev for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = True
                    sc.cycles.device = "GPU"
                    break
            except Exception:
                continue
    except Exception:
        sc.cycles.device = "CPU"

    sc.render.resolution_x = cell_w
    sc.render.resolution_y = cell_h
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    try:
        sc.view_settings.view_transform = "AgX"
    except Exception:
        sc.view_settings.view_transform = "Filmic"
    sc.view_settings.exposure = 0.35

    world = bpy.data.worlds.new("Orb5ZeroGWorld")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg is not None:
        bg.inputs[0].default_value = (0.018, 0.024, 0.036, 1.0)
        bg.inputs[1].default_value = 0.85
    sc.world = world


def add_sun(name: str, direction: tuple[float, float, float], energy: float, color: tuple[float, float, float], angle_deg: float = 1.8) -> None:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle_deg)
    lo = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(lo)
    lo.rotation_euler = Vector(direction).normalized().to_track_quat("-Z", "Y").to_euler()


def render_sheet(samples: int = 24, cell_w: int = 560, cell_h: int = 400) -> None:
    mf = json.loads((KIT_DIR / "orbital_v5_kit_manifest.json").read_text(encoding="utf-8"))
    modules = mf["modules"]
    n_cols, n_rows = 5, 2
    header_h = 52
    panel_hdr_h = 26
    pad = 8
    sheet_w = pad + n_cols * (cell_w + pad)
    sheet_h = header_h + pad + n_rows * (panel_hdr_h + cell_h + pad)

    canvas = np.full((sheet_h, sheet_w, 3), (10, 13, 19), dtype=np.uint8)
    canvas[:header_h, :, :] = (16, 22, 32)
    qa._draw_text_np(
        canvas, 16, 16,
        f"ORBITAL V5 TRUE-360 ZERO-G EXTERIOR KIT | 10 MODULES | {mf['total_unique_tris']:,} TRIS",
        color=(232, 240, 248), scale=2,
    )

    OUT_SHEET.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmpd:
        for idx, mod in enumerate(modules):
            mid = mod["id"]
            glb_path = KIT_DIR / mod["glb"]
            setup_zero_g_cycles(cell_w, cell_h, samples=samples)
            bpy.ops.import_scene.gltf(filepath=str(glb_path))
            meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
            if not meshes:
                continue

            # Rebind full high-craft scanned CC0 + aerospace panel-seam PBR shaders!
            rich_mats = orb5.build_orb5_materials()
            for o in meshes:
                for slot in o.material_slots:
                    if slot.material is None:
                        continue
                    base_name = slot.material.name.split(".")[0]
                    if base_name in rich_mats:
                        slot.material = rich_mats[base_name]

            # Compute world bounds
            mins = Vector((1e9, 1e9, 1e9))
            maxs = Vector((-1e9, -1e9, -1e9))
            for o in meshes:
                for corner in o.bound_box:
                    wc = o.matrix_world @ Vector(corner)
                    mins.x, mins.y, mins.z = min(mins.x, wc.x), min(mins.y, wc.y), min(mins.z, wc.z)
                    maxs.x, maxs.y, maxs.z = max(maxs.x, wc.x), max(maxs.y, wc.y), max(maxs.z, wc.z)
            center = (mins + maxs) * 0.5
            ext = maxs - mins
            radius = max(ext.length * 0.5, 1.0)

            az_deg, el_deg, dist_mult, lens_mm = CAMERA_PRESETS.get(mid, (-36.0, 22.0, 1.65, 38.0))
            az, el = math.radians(az_deg), math.radians(el_deg)
            dist = radius * dist_mult
            cam_loc = center + Vector((
                math.cos(el) * math.cos(az) * dist,
                math.cos(el) * math.sin(az) * dist,
                math.sin(el) * dist,
            ))

            # Orbital sun key + warm/cool planetary limb bounce from BELOW to inspect true 360° ventral sculpting!
            add_sun("SolarKey", (-0.65, -0.55, -0.52), 4.8, (1.00, 0.96, 0.90), angle_deg=1.4)
            add_sun("PlanetRim", (0.55, 0.45, 0.70), 1.6, (0.52, 0.72, 1.00), angle_deg=18.0)
            add_sun("WarmBounce", (0.25, -0.80, 0.40), 1.1, (1.00, 0.76, 0.54), angle_deg=25.0)

            cd = bpy.data.cameras.new("Cam")
            cd.lens = lens_mm
            cd.clip_start = 0.2
            cd.clip_end = 10000.0
            co = bpy.data.objects.new("Cam", cd)
            bpy.context.scene.collection.objects.link(co)
            co.location = cam_loc
            co.rotation_euler = (center - cam_loc).normalized().to_track_quat("-Z", "Y").to_euler()
            bpy.context.scene.camera = co

            out_png = os.path.join(tmpd, f"{mid}.png")
            bpy.context.scene.render.filepath = out_png
            bpy.ops.render.render(write_still=True)

            img = bpy.data.images.load(out_png)
            px = np.asarray(img.pixels[:], dtype=np.float32).reshape((cell_h, cell_w, 4))
            rgb = np.flipud(np.clip(px[:, :, :3] * 255.0, 0, 255).astype(np.uint8))
            bpy.data.images.remove(img)

            col = idx % n_cols
            row = idx // n_cols
            x0 = pad + col * (cell_w + pad)
            y0 = header_h + pad + row * (panel_hdr_h + cell_h + pad)
            canvas[y0 : y0 + panel_hdr_h, x0 : x0 + cell_w] = (20, 28, 40)
            label = f"{idx+1:02d}. {mid.replace('orb5_', '')} ({mod['tris']//1000}k)"
            qa._draw_text_np(canvas, x0 + 8, y0 + 7, label[:44], color=(224, 234, 246), scale=1)
            canvas[y0 + panel_hdr_h : y0 + panel_hdr_h + cell_h, x0 : x0 + cell_w] = rgb

    # Save canvas JPEG using native Blender Image API (zero PIL dependency!)
    h, w, _ = canvas.shape
    out_img = bpy.data.images.new("Orb5KitSheet", width=w, height=h, alpha=False)
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.flipud(canvas).astype(np.float32) / 255.0
    out_img.pixels.foreach_set(rgba.ravel())
    sc = bpy.context.scene
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 88
    out_img.save_render(str(OUT_SHEET), scene=sc)
    bpy.data.images.remove(out_img)
    print(f"[orb5_sheet] Saved 10-panel sheet -> {OUT_SHEET} ({OUT_SHEET.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    render_sheet(samples=24)

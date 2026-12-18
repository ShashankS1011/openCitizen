#!/usr/bin/env python3
"""Exports ALL 8 AAA Tier-3 Orbital Station Specialty Hero Kit GLBs (`orbital_v4_specialty_kit`)
+ 2 paired `_c.glb` walkable collision meshes on AWS GPU Blender 5.2.1, validates every exported
GLB through `tier3_qa_gate.py`, and renders a crisp 8-panel Cycles OPTIX studio showcase sheet.

`Tools/blender/export_orbital_v4_specialty_kit.py`

Outputs into `SourceAssets/generated/loc_kit/orbital_v4_specialty_kit/`:
  - 8 visual AAA Tier-3 `.glb` meshes (`orb4_*`, 35k–115k tris each, `0` translucent glass, `z_min == 0.0000`)
  - 2 paired `_c.glb` walkable collision meshes (`orb4_pressurized_galleria_concourse_48m_c.glb`,
    `orb4_capital_hangar_bay_64m_c.glb`)
  - `orbital_v4_specialty_kit_manifest.json`
  - Optional 8-panel Cycles OPTIX studio sheet (`SourceAssets/generated/tier3_sheets/orbital_v4_specialty_sheet.jpg`)

Usage (offline dry-run without Blender):
  python3 Tools/blender/export_orbital_v4_specialty_kit.py --dry-run

Usage (Machine #1 Tesla T4 with GPU lock):
  flock /tmp/blender_gpu.lock /opt/blender/blender --background \\
    --python Tools/blender/export_orbital_v4_specialty_kit.py -- \\
    --qa-json SourceAssets/generated/loc_kit/orbital_v4_specialty_kit/orbital_v4_qa.json \\
    --contact-sheet SourceAssets/generated/tier3_sheets/orbital_v4_specialty_sheet.jpg
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

try:
    import bpy  # type: ignore[import-not-found]
except ImportError:
    bpy = None

HERE = Path(__file__).resolve().parent
LOC_KIT = HERE / "loc_kit"
PROJECT = HERE.parents[1]
for _p in (str(HERE), str(LOC_KIT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import tier3_qa_gate as qa  # noqa: E402

KIT_DIR = "orbital_v4_specialty_kit"
OUT_DIR = PROJECT / "SourceAssets" / "generated" / "loc_kit" / KIT_DIR
DEFAULT_CONTACT_SHEET = PROJECT / "SourceAssets" / "generated" / "tier3_sheets" / "orbital_v4_specialty_sheet.jpg"

# Canonical 8-Asset Manifest:
# (kit_dir, part_id, mount_mode, tier_band, min_tris, max_tris, has_collider, enterable)
ORBITAL_V4_MANIFEST: tuple[tuple[str, str, str, str, int, int, bool, bool], ...] = (
    (KIT_DIR, "orb4_armored_observatory_dome_48m",       "ground", "hero", 65_000,  90_000, False, False),
    (KIT_DIR, "orb4_rotating_hab_ring_segment_30deg",    "ground", "hero", 55_000,  85_000, False, False),
    (KIT_DIR, "orb4_ore_capture_tether_claw_64m",        "ground", "hero", 65_000,  95_000, False, False),
    (KIT_DIR, "orb4_docking_collar_airlock_16m",         "ground", "hero", 35_000,  55_000, False, False),
    (KIT_DIR, "orb4_foldout_thermal_radiator_wing_120m", "ground", "hero", 45_000,  75_000, False, False),
    (KIT_DIR, "orb4_intermodal_container_gantry_60m",    "ground", "hero", 60_000,  90_000, False, False),
    (KIT_DIR, "orb4_pressurized_galleria_concourse_48m", "ground", "hero", 70_000, 100_000, True,  True),
    (KIT_DIR, "orb4_capital_hangar_bay_64m",             "ground", "hero", 80_000, 115_000, True,  True),
)

ORBITAL_V4_PART_IDS: tuple[str, ...] = tuple(row[1] for row in ORBITAL_V4_MANIFEST)

# Per-module bespoke studio hero framing (az_deg, el_deg, dist_mult, z_frac, lens_mm)
# Chosen so EVERY module's full silhouette fits cleanly with zero cropping & hero interiors gleam!
HERO_CAMERA_PRESETS: dict[str, tuple[float, float, float, float, float]] = {
    "orb4_armored_observatory_dome_48m":       (-36.0, 23.0, 2.18, 0.44, 42.0),
    "orb4_rotating_hab_ring_segment_30deg":    (-26.0, 24.0, 2.24, 0.46, 40.0),
    "orb4_ore_capture_tether_claw_64m":        (126.0, 22.0, 2.30, 0.48, 40.0),
    "orb4_docking_collar_airlock_16m":         (134.0, 20.0, 2.34, 0.48, 44.0),
    "orb4_foldout_thermal_radiator_wing_120m": (-30.0, 26.0, 1.62, 0.46, 36.0),
    "orb4_intermodal_container_gantry_60m":    (-36.0, 23.0, 2.22, 0.47, 40.0),
    "orb4_pressurized_galleria_concourse_48m": (-58.0, 13.0, 2.02, 0.42, 36.0),
    "orb4_capital_hangar_bay_64m":             (-56.0, 13.0, 2.08, 0.42, 36.0),
}


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    if argv is not None:
        raw = list(argv)
    elif "--" in sys.argv:
        raw = sys.argv[sys.argv.index("--") + 1 :]
    elif bpy is not None:
        raw = []
    else:
        raw = sys.argv[1:]

    parser = argparse.ArgumentParser(
        description="Export, QA-validate & render 8-panel Cycles OPTIX sheet for orbital_v4_specialty_kit."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Offline dry-run: verify manifest, target selection & collider parity without Blender.",
    )
    parser.add_argument("--parts", nargs="*", default=None, help="Optional subset of orb4_* part IDs.")
    parser.add_argument("--qa-json", default=None, help="Optional output path for tier3_qa_gate JSON report.")
    parser.add_argument(
        "--contact-sheet",
        default=None,
        help="Optional output JPEG path for 8-panel Cycles OPTIX studio showcase sheet.",
    )
    parser.add_argument("--samples", type=int, default=36, help="Cycles OPTIX render samples per panel (default: 36).")
    parser.add_argument(
        "--no-strict-glass",
        action="store_true",
        help="Disable strict raw *_glass slot rejection (default: strict).",
    )
    return parser.parse_args(raw)


def _select_targets(args: argparse.Namespace) -> list[tuple[str, str, str, str, int, int, bool, bool]]:
    wanted = set(args.parts) if args.parts else None
    targets = [row for row in ORBITAL_V4_MANIFEST if wanted is None or row[1] in wanted]
    if not targets:
        raise ValueError(f"No matching orbital_v4_specialty_kit parts for --parts={args.parts}")
    return targets


def render_8panel_studio_sheet(
    glb_paths: list[Path],
    out_jpg: Path,
    *,
    qa_by_id: dict[str, dict[str, Any]],
    samples: int = 36,
    cell_w: int = 640,
    cell_h: int = 440,
    max_bytes: int = 440_000,
) -> dict[str, Any]:
    """Renders a crisp 8-panel (4x2) Cycles OPTIX aerospace studio showcase sheet for ALL 8 modules."""
    import numpy as np
    from mathutils import Vector

    n_cols, n_rows = 4, 2
    header_h = 52
    panel_hdr_h = 26
    pad = 8
    sheet_w = pad + n_cols * (cell_w + pad)
    sheet_h = header_h + pad + n_rows * (panel_hdr_h + cell_h + pad)

    canvas = np.full((sheet_h, sheet_w, 3), (11, 14, 20), dtype=np.uint8)
    canvas[:header_h, :, :] = (18, 24, 34)
    passed_cnt = sum(1 for p in glb_paths if qa_by_id.get(p.stem, {}).get("passed", False))
    qa._draw_text_np(
        canvas,
        16,
        16,
        f"ORBITAL V4 SPECIALTY HERO KIT | 8-PANEL CYCLES OPTIX STUDIO SHEET | {passed_cnt}/{len(glb_paths)} QA PASS",
        color=(230, 238, 248),
        scale=2,
    )

    def _setup_space_studio() -> None:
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
            for dev_type in ("OPTIX", "CUDA", "METAL"):
                try:
                    prefs.compute_device_type = dev_type
                    prefs.get_devices()
                    if any(d.type == dev_type for d in prefs.devices):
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
        sc.view_settings.exposure = 0.48

        # Deep crisp aerospace studio world (cool orbital rim bounce so dark weathered gunmetal gleams!)
        world = bpy.data.worlds.new("OrbitalV4StudioWorld")
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        if bg is not None:
            bg.inputs[0].default_value = (0.052, 0.068, 0.095, 1.0)
            bg.inputs[1].default_value = 1.15
        sc.world = world

        # Large matte dark studio plinth floor at Z=0
        bpy.ops.mesh.primitive_plane_add(size=400.0, location=(0.0, 0.0, -0.02))
        floor = bpy.context.active_object
        fmat = bpy.data.materials.new("Orb4StudioFloor")
        fmat.use_nodes = True
        bsdf = fmat.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (0.045, 0.052, 0.064, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.68
            bsdf.inputs["Metallic"].default_value = 0.12
        floor.data.materials.append(fmat)

    def _add_area(name: str, loc: tuple[float, float, float], tgt: Vector, energy: float, size: float, col: tuple[float, float, float]) -> None:
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = col
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = (tgt - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.collection.objects.link(lo)

    with tempfile.TemporaryDirectory(prefix="orb4_8panel_") as tmp_dir:
        from loc_kit import orbital_v4_specialty_kit as orb4_mod

        for idx, glb_p in enumerate(glb_paths[:8]):
            pid = glb_p.stem
            _setup_space_studio()
            # Build real CC0 PBR + 3D panel seams + 2K signage/UI/pad atlases FIRST so glTF placeholders never shadow them!
            studio_mats = orb4_mod.build_orb4_materials()
            bpy.ops.import_scene.gltf(filepath=str(glb_p))
            meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name != "Plane"]

            for obj in meshes:
                for slot in obj.material_slots:
                    if slot.material is None:
                        continue
                    base_name = slot.material.name.split(".")[0]
                    if base_name in studio_mats:
                        slot.material = studio_mats[base_name]

            bmin = Vector((1e9, 1e9, 1e9))
            bmax = Vector((-1e9, -1e9, -1e9))
            for obj in meshes:
                for corner in obj.bound_box:
                    wc = obj.matrix_world @ Vector(corner)
                    bmin.x, bmin.y, bmin.z = min(bmin.x, wc.x), min(bmin.y, wc.y), min(bmin.z, wc.z)
                    bmax.x, bmax.y, bmax.z = max(bmax.x, wc.x), max(bmax.y, wc.y), max(bmax.z, wc.z)
            if bmin.x > 1e8:
                bmin, bmax = Vector((-10.0, -10.0, 0.0)), Vector((10.0, 10.0, 10.0))
            center = (bmin + bmax) * 0.5
            extent = bmax - bmin
            radius = max(4.0, extent.length * 0.5)

            # Star Citizen 3-point key/fill/rim + subtle under-bounce so overhangs & interior bays gleam!
            az_deg, el_deg, d_mult, z_frac, lens_mm = HERO_CAMERA_PRESETS.get(
                pid, (-35.0, 22.0, 1.90, 0.46, 42.0)
            )
            az = math.radians(az_deg)
            el = math.radians(el_deg)
            dist = radius * d_mult
            tgt = Vector((center.x, center.y, bmin.z + extent.z * z_frac))
            cam_pos = Vector(
                (
                    tgt.x + dist * math.cos(el) * math.sin(az),
                    tgt.y - dist * math.cos(el) * math.cos(az),
                    tgt.z + dist * math.sin(el),
                )
            )
            # Align key/fill/rim relative to camera viewing vector so EVERY angle is dramatically lit!
            fwd = (tgt - cam_pos).normalized()
            right = fwd.cross(Vector((0.0, 0.0, 1.0))).normalized()
            up = Vector((0.0, 0.0, 1.0))

            key_pos = tgt - fwd * (radius * 2.1) - right * (radius * 1.8) + up * (radius * 1.9)
            fill_pos = tgt - fwd * (radius * 2.2) + right * (radius * 2.1) + up * (radius * 0.9)
            rim_pos = tgt + fwd * (radius * 2.4) + right * (radius * 0.7) + up * (radius * 1.8)
            _add_area("Key", tuple(key_pos), tgt, 380.0 * radius * radius, radius * 1.4, (1.00, 0.96, 0.90))
            _add_area("Fill", tuple(fill_pos), tgt, 150.0 * radius * radius, radius * 2.0, (0.74, 0.86, 1.00))
            _add_area("Rim", tuple(rim_pos), tgt, 260.0 * radius * radius, radius * 1.2, (0.90, 0.95, 1.00))

            cam_data = bpy.data.cameras.new("Orb4Cam")
            cam_data.lens = lens_mm
            cam_data.clip_start = 0.2
            cam_data.clip_end = 2500.0
            cam_obj = bpy.data.objects.new("Orb4Cam", cam_data)
            cam_obj.location = cam_pos
            cam_obj.rotation_euler = (tgt - cam_pos).normalized().to_track_quat("-Z", "Y").to_euler()
            bpy.context.scene.collection.objects.link(cam_obj)
            bpy.context.scene.camera = cam_obj

            tmp_png = os.path.join(tmp_dir, f"p{idx}.png")
            bpy.context.scene.render.filepath = tmp_png
            bpy.ops.render.render(write_still=True)

            img = bpy.data.images.load(tmp_png, check_existing=False)
            pix = np.empty(cell_w * cell_h * 4, dtype=np.float32)
            img.pixels.foreach_get(pix)
            bpy.data.images.remove(img)
            tile = np.clip(np.round(pix.reshape(cell_h, cell_w, 4)[::-1, :, :3] * 255.0), 0, 255).astype(np.uint8)

            row_idx = idx // n_cols
            col_idx = idx % n_cols
            x0 = pad + col_idx * (cell_w + pad)
            y_hdr = header_h + pad + row_idx * (panel_hdr_h + cell_h + pad)
            y0 = y_hdr + panel_hdr_h

            qa_r = qa_by_id.get(pid, {})
            badge = "PASS" if qa_r.get("passed", False) else "FAIL"
            b_col = (96, 224, 140) if badge == "PASS" else (244, 88, 88)
            sz = qa_r.get("size_zup", (0.0, 0.0, 0.0))
            tris = qa_r.get("triangles", 0)
            short_name = pid.replace("orb4_", "").upper()
            canvas[y_hdr : y_hdr + panel_hdr_h, x0 : x0 + cell_w] = (22, 28, 38)
            lbl = f"{idx + 1}. {short_name} | {tris // 1000}K | {sz[0]:.0f}X{sz[1]:.0f}X{sz[2]:.0f}M | {badge}"
            qa._draw_text_np(canvas, x0 + 8, y_hdr + 8, lbl, color=b_col, scale=1)
            canvas[y0 : y0 + cell_h, x0 : x0 + cell_w] = tile

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    out_bytes = qa._save_jpeg_under_450kb(str(out_jpg), canvas, max_bytes=max_bytes, start_quality=92)
    print(f"[OrbitalV4Sheet] Rendered 8-panel sheet: {out_jpg} ({out_bytes:,d} bytes)", flush=True)
    return {"sheet_jpg": str(out_jpg), "sheet_bytes": out_bytes, "panels": len(glb_paths[:8])}


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    targets = _select_targets(args)

    if args.dry_run:
        plan_rows: list[dict[str, Any]] = []
        for kit_dir, pid, mount_mode, tier_band, min_t, max_t, has_col, enterable in targets:
            dst_glb = OUT_DIR / f"{pid}.glb"
            col_glb = OUT_DIR / f"{pid}_c.glb"
            plan_rows.append(
                {
                    "kit": kit_dir,
                    "part_id": pid,
                    "mount_mode": mount_mode,
                    "tier_band": tier_band,
                    "min_tris": min_t,
                    "max_tris": max_t,
                    "has_collider": has_col,
                    "enterable": enterable,
                    "glb": str(dst_glb.relative_to(PROJECT)),
                    "collision_glb": str(col_glb.relative_to(PROJECT)) if has_col else None,
                    "glb_exists": dst_glb.exists(),
                    "collision_glb_exists": col_glb.exists() if has_col else False,
                }
            )
        payload = {
            "mode": "dry_run",
            "ok": len(plan_rows) > 0,
            "kit": KIT_DIR,
            "total_targets": len(plan_rows),
            "collider_targets": sum(1 for r in plan_rows if r["has_collider"]),
            "enterable_targets": sum(1 for r in plan_rows if r["enterable"]),
            "contact_sheet_default": str(DEFAULT_CONTACT_SHEET.relative_to(PROJECT)),
            "targets": plan_rows,
        }
        if args.qa_json:
            qa_path = Path(args.qa_json)
            qa_path.parent.mkdir(parents=True, exist_ok=True)
            qa_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(json.dumps(payload, indent=2), flush=True)
        return 0

    if bpy is None:
        raise RuntimeError(
            "Live export requires Blender 5.2.1 (`bpy`). Use `--dry-run` for offline verification."
        )

    from loc_kit import micro_kit as mk
    from loc_kit import orbital_v4_specialty_kit as orb4

    bpy.ops.wm.read_factory_settings(use_empty=True)
    part_ids = [row[1] for row in targets]
    meta_lookup = {row[1]: (row[2], row[3], row[4], row[5], row[6], row[7]) for row in targets}

    exported_records: list[dict[str, Any]] = []
    exported_items: list[tuple[Path, str, str, int, int, bool]] = []
    collider_failures: list[str] = []
    tri_budget_failures: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="orbital_v4_tier3_") as tmp_root:
        stage_dir = os.path.join(tmp_root, KIT_DIR)
        mats = orb4.build_orb4_materials()
        cache, _manifest = orb4.build_orbital_v4_specialty_cache(
            mats, part_ids=part_ids, export_dir=stage_dir, verbose=True
        )

        OUT_DIR.mkdir(parents=True, exist_ok=True)
        src_manifest = Path(stage_dir) / f"{KIT_DIR}_manifest.json"
        if src_manifest.exists():
            shutil.copy2(src_manifest, OUT_DIR / f"{KIT_DIR}_manifest.json")

        for pid in part_ids:
            mount_mode, tier_band, min_t, max_t, has_col, enterable = meta_lookup[pid]
            src_glb = Path(stage_dir) / f"{pid}.glb"
            dst_glb = OUT_DIR / f"{pid}.glb"
            shutil.copy2(src_glb, dst_glb)
            exported_items.append((dst_glb, mount_mode, tier_band, min_t, max_t, has_col))

            col_bytes = 0
            dst_col = OUT_DIR / f"{pid}_c.glb"
            if has_col:
                src_col = Path(stage_dir) / f"{pid}_c.glb"
                if src_col.exists():
                    shutil.copy2(src_col, dst_col)
                    col_bytes = dst_col.stat().st_size
                else:
                    collider_failures.append(f"Missing expected collider GLB: {pid}_c.glb")

            mesh = cache[pid]
            tris = mk._mesh_tri_count(mesh)
            bmin, bmax = mk._mesh_bounds(mesh)
            size_m = [round(bmax[i] - bmin[i], 4) for i in range(3)]
            z_min_v = round(bmin[2], 4)

            if tris < min_t or tris > max_t:
                tri_budget_failures.append(
                    {"part_id": pid, "tris": tris, "min": min_t, "max": max_t}
                )

            rec = {
                "kit": KIT_DIR,
                "part_id": pid,
                "tier_band": tier_band,
                "has_collider": has_col,
                "enterable": enterable,
                "glb": str(dst_glb.relative_to(PROJECT)),
                "collision_glb": str(dst_col.relative_to(PROJECT)) if (has_col and dst_col.exists()) else None,
                "bytes": dst_glb.stat().st_size,
                "collision_bytes": col_bytes,
                "tris": tris,
                "size_m": size_m,
                "z_min": z_min_v,
            }
            exported_records.append(rec)
            print(
                f"[OrbitalV4Export] {pid:42s} | {tris:7,d} tris | "
                f"size={size_m} | z_min={z_min_v:+.4f} | col={col_bytes:,d}B | {rec['bytes']:,d}B",
                flush=True,
            )

    # Validate every exported visual GLB through tier3_qa_gate.py
    qa_results: list[dict[str, Any]] = []
    all_qa_ok = True
    for glb_path, mount_mode, tier_band, min_t, _max_t, _has_col in exported_items:
        res = qa.validate_glb(
            glb_path,
            tier=tier_band,
            min_tris=min_t,
            mount_mode=mount_mode,
            z_tol=0.008,
            bbox_tol=0.05,
            min_materials=4,
            strict_glass=not args.no_strict_glass,
        )
        rdict = {
            "part_id": res.part_id,
            "path": res.path,
            "passed": res.passed,
            "tier_band": res.tier_band,
            "min_tris_required": res.min_tris_required,
            "triangles": res.triangles,
            "z_min": res.z_min,
            "size_zup": list(res.size_zup),
            "material_count": res.material_count,
            "used_materials": res.used_materials,
            "checks": res.checks,
            "errors": res.errors,
            "warnings": res.warnings,
        }
        if not res.passed:
            all_qa_ok = False
        qa_results.append(rdict)

    qa_passed = sum(1 for r in qa_results if r["passed"])
    qa_summary = {
        "ok": all_qa_ok and len(qa_results) > 0,
        "total": len(qa_results),
        "passed": qa_passed,
        "failed": len(qa_results) - qa_passed,
        "results": qa_results,
    }
    overall_ok = (
        bool(qa_summary["ok"])
        and len(collider_failures) == 0
        and len(tri_budget_failures) == 0
    )

    sheet_info: dict[str, Any] | None = None
    if args.contact_sheet:
        qa_by_id = {r["part_id"]: r for r in qa_results}
        sheet_info = render_8panel_studio_sheet(
            [item[0] for item in exported_items],
            Path(args.contact_sheet),
            qa_by_id=qa_by_id,
            samples=args.samples,
            max_bytes=440_000,
        )

    if args.qa_json:
        qa_path = Path(args.qa_json)
        qa_path.parent.mkdir(parents=True, exist_ok=True)
        qa_path.write_text(
            json.dumps(
                {
                    "ok": overall_ok,
                    "kit": KIT_DIR,
                    "exported": exported_records,
                    "qa": qa_summary,
                    "collider_failures": collider_failures,
                    "tri_budget_failures": tri_budget_failures,
                    "contact_sheet": sheet_info,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

    payload = {
        "mode": "export",
        "ok": overall_ok,
        "kit": KIT_DIR,
        "total_exported": len(exported_records),
        "qa_passed": qa_summary["passed"],
        "qa_failed": qa_summary["failed"],
        "collider_failures": collider_failures,
        "tri_budget_failures": tri_budget_failures,
        "contact_sheet": sheet_info,
        "exported": exported_records,
        "qa_results": qa_summary["results"],
    }
    print(json.dumps(payload, indent=2), flush=True)
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

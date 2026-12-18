#!/usr/bin/env python3
"""Track M4 Targeted Kit & Hollowed Shell Exporter + BVH Open-Portal/Shaft/Cavern Verifier
(`Tools/blender/loc_kit/export_m4_kits_and_shells.py`).

Builds, exports, manifest-updates, and BVH-raycast-verifies ALL Track M4 assets on AWS L4 GPU:
  1. `outpost_interior_military_kit` (23 GLBs — flush vestibule + modular elevators + hangar airlock + Tower HQ Bridge)
  2. `outpost_interior_industrial_kit` (18 GLBs — flush decon + 36m Monumental Smelter + 24m Cargo Bay + Mine Elevator)
  3. Hollowed exterior hero shells (5 GLBs across `military_v4_5`, `refinery_v3`, `cargo_hub_v1`):
       - `m45_garrison_hangar_monolith`
       - `m45_garrison_control_tower_32m`
       - `m45_command_monolith_56m`
       - `rf3_smelter_bastion_96m`
       - `cg1_automated_container_vault_44m`

Usage (ALWAYS on AWS NVIDIA L4 — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/export_m4_kits_and_shells.py \\
      --sync-out SourceAssets/generated/loc_kit/outpost_interior_military_kit \\
      --sync-out SourceAssets/generated/loc_kit/outpost_interior_industrial_kit \\
      --sync-out SourceAssets/generated/loc_kit/military_v4_5 \\
      --sync-out SourceAssets/generated/loc_kit/refinery_v3 \\
      --sync-out SourceAssets/generated/loc_kit/cargo_hub_v1
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

from loc_kit import cargo_hub_v1_kit as cg1  # noqa: E402
from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import military_v4_5_composer as m45  # noqa: E402
from loc_kit import outpost_interior_industrial_kit as oii  # noqa: E402
from loc_kit import outpost_interior_military_kit as oim  # noqa: E402
from loc_kit import preview_arden_v35_hero_megastructures as v35  # noqa: E402
from loc_kit import refinery_v3_kit as rf3  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402


def _raycast_clear(mesh: bpy.types.Mesh, p0: tuple[float, float, float], p1: tuple[float, float, float]) -> tuple[bool, str]:
    mesh.calc_loop_triangles()
    verts = [v.co.copy() for v in mesh.vertices]
    tris = [(lt.vertices[0], lt.vertices[1], lt.vertices[2]) for lt in mesh.loop_triangles]
    bvh = BVHTree.FromPolygons(verts, tris)
    orig = Vector(p0)
    delta = Vector(p1) - orig
    dist = delta.length
    if dist < 1e-4:
        return True, "zero_len"
    hit_loc, _hit_norm, hit_idx, hit_dist = bvh.ray_cast(orig, delta / dist, dist)
    if hit_loc is not None:
        return False, f"BLOCKED at {tuple(round(v, 3) for v in hit_loc)} (d={hit_dist:.3f}m / {dist:.2f}m, tri={hit_idx})"
    return True, f"CLEAR ({dist:.2f}m)"


def _export_mesh_and_update_manifest(
    mesh: bpy.types.Mesh,
    glb_path: Path,
    manifest_path: Path,
    pid: str,
) -> dict[str, Any]:
    tmp_obj = bpy.data.objects.new(pid, mesh)
    bpy.context.scene.collection.objects.link(tmp_obj)
    export_glb(tmp_obj, str(glb_path))
    bpy.data.objects.remove(tmp_obj, do_unlink=True)

    tris = mk._mesh_tri_count(mesh)
    verts = len(mesh.vertices)
    bmin, bmax = mk._mesh_bounds(mesh)
    size = [round(bmax[i] - bmin[i], 3) for i in range(3)]
    sz_bytes = glb_path.stat().st_size

    if manifest_path.is_file():
        mf = json.loads(manifest_path.read_text(encoding="utf-8"))
        entries = mf.get("parts") if "parts" in mf else mf.get("modules", [])
        for rec in entries:
            if rec.get("id") == pid:
                if "triangles" in rec:
                    rec["triangles"] = tris
                if "tris" in rec:
                    rec["tris"] = tris
                if "vertices" in rec:
                    rec["vertices"] = verts
                if "verts" in rec:
                    rec["verts"] = verts
                if "size_bytes" in rec:
                    rec["size_bytes"] = sz_bytes
                rec["bounds_min"] = bmin
                rec["bounds_max"] = bmax
                rec["size_m"] = size
                break
        if "total_unique_tris" in mf and entries:
            mf["total_unique_tris"] = sum(int(r.get("triangles", r.get("tris", 0))) for r in entries)
            if "avg_tris_per_module" in mf:
                mf["avg_tris_per_module"] = round(mf["total_unique_tris"] / max(1, len(entries)), 1)
        manifest_path.write_text(json.dumps(mf, indent=2) + "\n", encoding="utf-8")

    return {"id": pid, "tris": tris, "verts": verts, "bytes": sz_bytes, "bounds_min": bmin, "bounds_max": bmax}


def main() -> int:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ray_checks: list[tuple[str, str, bool, str]] = []

    # 1. Export ALL 23 `oim_*` interior parts + manifest!
    print("\n=== [1/5] Exporting `outpost_interior_military_kit` (23 parts) ===", flush=True)
    oim_cache, oim_mf = oim.build_oim_kit_cache(export_dir=oim.OIM_OUT_DIR, verbose=True)
    # BVH check flush vestibule & hangar airlock walk-through paths (ZERO protruding center arch!)
    for pid, lbl, p0, p1 in (
        ("oim_airlock_blast_vestibule_8m", "Flush_Walkthrough_Center", (0.0, -4.5, 1.5), (0.0, +4.5, 1.5)),
        ("oim_airlock_blast_vestibule_8m", "Flush_Clear_Midroom_X", (-2.2, 0.0, 1.5), (+2.2, 0.0, 1.5)),
        ("oim_hangar_access_airlock_12m", "HangarAirlock_Walkthrough", (0.0, -4.5, 1.5), (0.0, +4.5, 1.5)),
        ("oim_elevator_shaft_modular_4m", "ElevShaft_Door_In", (0.0, -2.5, 1.5), (0.0, +0.5, 1.5)),
        ("oim_elevator_shaft_modular_4m", "ElevShaft_Vertical_Clear", (0.0, 0.0, -0.5), (0.0, 0.0, 4.5)),
        ("oim_elevator_shaft_riser_4m",   "ElevRiser_Vertical_Clear", (0.0, 0.0, -0.5), (0.0, 0.0, 4.5)),
        ("oim_control_tower_hq_bridge_16m", "BridgeHQ_ElevDoor_Out", (0.0, +2.0, 1.5), (0.0, -0.6, 1.5)),
    ):
        ok, msg = _raycast_clear(oim_cache[pid], p0, p1)
        ray_checks.append((pid, lbl, ok, msg))
        print(f"    [{'PASS' if ok else 'FAIL'}] {pid}.{lbl}: {msg}", flush=True)

    # 2. Export ALL 18 `oii_*` industrial interior parts + manifest!
    print("\n=== [2/5] Exporting `outpost_interior_industrial_kit` (18 parts) ===", flush=True)
    oii_cache, oii_mf = oii.build_oii_kit_cache(export_dir=oii.OII_OUT_DIR, verbose=True)
    for pid, lbl, p0, p1 in (
        ("oii_miner_locker_and_decon_10m",  "Flush_Decon_Walkthrough", (0.0, -4.5, 1.5), (0.0, +4.5, 1.5)),
        ("oii_monumental_smelter_hall_36m", "Smelter_SouthMouth_In", (0.0, -13.0, 1.8), (0.0, -4.0, 1.8)),
        ("oii_monumental_smelter_hall_36m", "Smelter_WestDoor_In", (-19.0, 0.0, 1.5), (-15.0, 0.0, 1.5)),
        ("oii_monumental_smelter_hall_36m", "Smelter_EastDoor_In", (+19.0, 0.0, 1.5), (+15.0, 0.0, 1.5)),
        ("oii_monumental_smelter_hall_36m", "Smelter_Elev1F_Door", (+6.0, +10.0, 1.5), (+6.0, +13.0, 1.5)),
        ("oii_monumental_smelter_hall_36m", "Smelter_Elev3F_Door", (+6.0, +10.0, 9.5), (+6.0, +13.0, 9.5)),
        ("oii_cargo_loading_bay_24m",       "CargoBay_Mouth_To_Elev", (0.0, -9.0, 1.8), (0.0, +9.0, 1.8)),
        ("oii_cargo_loading_bay_24m",       "CargoBay_West_To_East", (-13.0, 0.0, 1.5), (+13.0, 0.0, 1.5)),
        ("oii_heavy_mine_elevator_cage_6m", "MineCage_Door_In", (0.0, -3.5, 1.5), (0.0, +0.5, 1.5)),
        ("oii_heavy_mine_elevator_cage_6m", "MineCage_Vertical_Clear", (0.0, 0.0, -0.5), (0.0, 0.0, 4.5)),
    ):
        ok, msg = _raycast_clear(oii_cache[pid], p0, p1)
        ray_checks.append((pid, lbl, ok, msg))
        print(f"    [{'PASS' if ok else 'FAIL'}] {pid}.{lbl}: {msg}", flush=True)

    # Clear temporary meshes before exterior shells to keep RAM low
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    # 3. Export 3 Track M4 hollowed `military_v4_5` shells
    print("\n=== [3/5] Rebuilding & Exporting 3 Hollowed `military_v4_5` Hero Shells ===", flush=True)
    mil_mats = v35.build_arden_mil45_palette_v35()
    mil_cache = m45.build_mil45_cache(mil_mats, export_dir=None)
    mil_dir = Path(PROJECT) / "SourceAssets" / "generated" / "loc_kit" / "military_v4_5"
    mil_mf = mil_dir / "military_v4_5_hero_manifest.json"
    mil_rays = {
        "m45_garrison_hangar_monolith": [
            ("DoorA_Front_WalkIn", (-25.5, -18.5, 1.5), (-25.5, -6.0, 1.5)),
            ("DoorB_Wide_Hangar_WalkIn", (+5.0, -2.5, 1.5), (-18.0, -2.5, 1.5)),
            ("Tower_Elev_Shaft_Vertical", (-17.5, +11.5, 1.0), (-17.5, +11.5, 22.0)),
            ("Gallery_2F_HangarView", (-3.0, -2.5, 6.0), (+8.0, -2.5, 6.0)),
        ],
        "m45_garrison_control_tower_32m": [
            ("Ground_Entry_WalkIn", (0.0, -12.0, 1.5), (0.0, +2.0, 1.5)),
            ("Vertical_Elev_Shaft", (0.0, +2.0, 0.5), (0.0, +2.0, 25.5)),
            ("BridgeHQ_Front_360View", (0.0, -2.0, 26.2), (0.0, -12.0, 26.2)),
            ("BridgeHQ_West_360View", (-2.0, -1.0, 26.2), (-12.0, -1.0, 26.2)),
            ("BridgeHQ_East_360View", (+2.0, -1.0, 26.2), (+12.0, -1.0, 26.2)),
        ],
        "m45_command_monolith_56m": [
            ("Ground_Entry_WalkIn", (0.0, -15.0, 1.5), (0.0, +2.0, 1.5)),
            ("Vertical_Elev_Shaft", (0.0, +2.0, 0.5), (0.0, +2.0, 45.5)),
            ("BridgeHQ_Front_360View", (0.0, -2.0, 46.2), (0.0, -16.0, 46.2)),
            ("BridgeHQ_West_360View", (-2.0, -1.0, 46.2), (-16.0, -1.0, 46.2)),
        ],
    }
    for pid, tests in mil_rays.items():
        mesh = mil_cache[pid]
        rec = _export_mesh_and_update_manifest(mesh, mil_dir / f"{pid}.glb", mil_mf, pid)
        print(f"  Exported {pid:34s} | {rec['tris']:9,d} tris | {rec['bytes']//1024:6d} KB", flush=True)
        for lbl, p0, p1 in tests:
            ok, msg = _raycast_clear(mesh, p0, p1)
            ray_checks.append((pid, lbl, ok, msg))
            print(f"    [{'PASS' if ok else 'FAIL'}] {lbl:28s}: {msg}", flush=True)

    # 4. Export hollowed `rf3_smelter_bastion_96m` (colossal 36x24x16m smelter cavern!)
    print("\n=== [4/5] Rebuilding & Exporting Cavern-Hollowed `rf3_smelter_bastion_96m` ===", flush=True)
    rf_mats = rf3.build_refinery_v3_materials("megarefinery")
    rb = rf3.RefineryBuilder("rf3_smelter_bastion_96m")
    rf3.build_rf3_smelter_bastion_96m(rb)
    rf_mesh = rb.finish(rf_mats)
    rf_dir = Path(PROJECT) / "SourceAssets" / "generated" / "loc_kit" / "refinery_v3"
    rec = _export_mesh_and_update_manifest(rf_mesh, rf_dir / "rf3_smelter_bastion_96m.glb", rf_dir / "refinery_v3_manifest.json", "rf3_smelter_bastion_96m")
    print(f"  Exported rf3_smelter_bastion_96m            | {rec['tris']:9,d} tris | {rec['bytes']//1024:6d} KB", flush=True)
    for lbl, p0, p1 in (
        ("Cavern_Entry_NS", (0.0, -24.0, 2.0), (0.0, +15.0, 2.0)),
        ("Cavern_FullSpan_EW_Low", (-17.5, +4.0, 2.0), (+17.5, +4.0, 2.0)),
        ("Cavern_FullSpan_EW_High", (-17.5, +4.0, 12.0), (+17.5, +4.0, 12.0)),
        ("Cavern_Vertical_Height", (0.0, +4.0, 1.0), (0.0, +4.0, 15.5)),
        ("West_Assay_Wing", (-14.0, +4.0, 1.5), (-32.0, +4.0, 1.5)),
        ("East_Workshop_Wing", (+14.0, +4.0, 1.5), (+32.0, +4.0, 1.5)),
        ("North_Elev_Shaft_Vertical", (+6.0, +19.0, 0.5), (+6.0, +19.0, 11.5)),
    ):
        ok, msg = _raycast_clear(rf_mesh, p0, p1)
        ray_checks.append(("rf3_smelter_bastion_96m", lbl, ok, msg))
        print(f"    [{'PASS' if ok else 'FAIL'}] {lbl:28s}: {msg}", flush=True)

    # 5. Export hollowed `cg1_automated_container_vault_44m` (24x16x8m Cargo Bay + Office Wings!)
    print("\n=== [5/5] Rebuilding & Exporting Hollowed `cg1_automated_container_vault_44m` ===", flush=True)
    cg_mats = cg1.build_cargo_hub_v1_materials("harbor_port")
    cb = cg1.CargoHubBuilder("cg1_automated_container_vault_44m")
    cg1.build_cg1_automated_container_vault_44m(cb)
    cg_mesh = cb.finish(cg_mats)
    cg_dir = Path(PROJECT) / "SourceAssets" / "generated" / "loc_kit" / "cargo_hub_v1"
    rec = _export_mesh_and_update_manifest(cg_mesh, cg_dir / "cg1_automated_container_vault_44m.glb", cg_dir / "cargo_hub_v1_manifest.json", "cg1_automated_container_vault_44m")
    print(f"  Exported cg1_automated_container_vault_44m  | {rec['tris']:9,d} tris | {rec['bytes']//1024:6d} KB", flush=True)
    for lbl, p0, p1 in (
        ("CargoBay_Front_To_Elev", (0.0, -13.0, 1.8), (0.0, +10.0, 1.8)),
        ("CargoBay_1F_West_To_East", (-19.5, -1.0, 1.5), (+19.5, -1.0, 1.5)),
        ("CargoBay_2F_West_To_East", (-19.5, -1.0, 5.5), (+19.5, -1.0, 5.5)),
        ("CargoBay_Elev_Vertical", (0.0, +9.0, 0.5), (0.0, +9.0, 7.5)),
    ):
        ok, msg = _raycast_clear(cg_mesh, p0, p1)
        ray_checks.append(("cg1_automated_container_vault_44m", lbl, ok, msg))
        print(f"    [{'PASS' if ok else 'FAIL'}] {lbl:28s}: {msg}", flush=True)

    failed = [c for c in ray_checks if not c[2]]
    print(f"\n=== Track M4 Export & BVH Audit DONE in {time.time()-t0:.1f}s | Raycast PASS: {len(ray_checks)-len(failed)}/{len(ray_checks)} ===", flush=True)
    if failed:
        for pid, lbl, _ok, msg in failed:
            print(f"  FAILURE: {pid}.{lbl} -> {msg}", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

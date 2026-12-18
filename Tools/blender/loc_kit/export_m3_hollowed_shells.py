#!/usr/bin/env python3
"""Track M3 Targeted Exporter & BVH Open-Doorway Raycast Verifier for Hollowed Hero Exterior Shells
(`Tools/blender/loc_kit/export_m3_hollowed_shells.py`).

Rebuilds and exports ONLY the 7 surgically hollowed exterior hero GLBs across 3 kits:
  - `military_v4_5` (4 GLBs, Arden Temperate PBR via `build_arden_mil45_palette_v35`):
      1. `m45_garrison_hangar_monolith`
      2. `m45_outpost_command_bunker`
      3. `m45_grand_bastion_monolith_320m`
      4. `m45_grand_upper_citadel_220m`
  - `refinery_v3` (1 GLB):
      5. `rf3_smelter_bastion_96m`
  - `mine_v3` (2 GLBs):
      6. `mn3_ore_crusher_monolith_52m`
      7. `mn3_mine_portal_tunnel_mouth_24m`

Updates their exact entries in each kit's manifest JSON AND runs a strict Blender BVH raycast
audit through EVERY carved exterior doorway & interior cavity to prove 0 blocking polygons!

Usage (ALWAYS run on live AWS NVIDIA L4 GPU — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/export_m3_hollowed_shells.py \\
      --sync-out SourceAssets/generated/loc_kit/military_v4_5 \\
      --sync-out SourceAssets/generated/loc_kit/refinery_v3 \\
      --sync-out SourceAssets/generated/loc_kit/mine_v3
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

from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import military_v4_5_composer as m45  # noqa: E402
from loc_kit import mine_v3_kit as mn3  # noqa: E402
from loc_kit import preview_arden_v35_hero_megastructures as v35  # noqa: E402
from loc_kit import refinery_v3_kit as rf3  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402


def _raycast_clear(mesh: bpy.types.Mesh, p0: tuple[float, float, float], p1: tuple[float, float, float]) -> tuple[bool, str]:
    """Builds a BVHTree from `mesh` and checks that segment p0->p1 hits ZERO blocking polygons."""
    mesh.calc_loop_triangles()
    verts = [v.co.copy() for v in mesh.vertices]
    tris = [(lt.vertices[0], lt.vertices[1], lt.vertices[2]) for lt in mesh.loop_triangles]
    bvh = BVHTree.FromPolygons(verts, tris)
    orig = Vector(p0)
    delta = Vector(p1) - orig
    dist = delta.length
    if dist < 1e-4:
        return True, "zero_len"
    direction = delta / dist
    hit_loc, _hit_norm, hit_idx, hit_dist = bvh.ray_cast(orig, direction, dist)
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
    exported: list[dict[str, Any]] = []

    # ------------------------------------------------------------------
    # 1. `military_v4_5` (4 hollowed hero shells w/ Arden Temperate PBR)
    # ------------------------------------------------------------------
    print("\n=== [1/3] Rebuilding & Exporting 4 Hollowed `military_v4_5` Hero Shells ===", flush=True)
    mil_mats = v35.build_arden_mil45_palette_v35()
    mil_cache = m45.build_mil45_cache(mil_mats, export_dir=None)
    mil_dir = Path(PROJECT) / "SourceAssets" / "generated" / "loc_kit" / "military_v4_5"
    mil_mf = mil_dir / "military_v4_5_hero_manifest.json"

    mil_rays = {
        "m45_garrison_hangar_monolith": [
            ("DoorA_Front_WalkIn", (-25.5, -18.5, 1.5), (-25.5, -6.0, 1.5)),
            ("DoorB_Hangar_WalkIn", (+5.0, -2.5, 1.5), (-18.0, -2.5, 1.5)),
            ("Wing_1F_Spine_NS", (-25.5, -12.0, 1.5), (-25.5, +16.0, 1.5)),
            ("Wing_2F_Gallery_View", (-3.0, +5.5, 6.0), (+8.0, +5.5, 6.0)),
        ],
        "m45_outpost_command_bunker": [
            ("Front_Porch_WalkIn", (0.0, -11.5, 1.5), (0.0, +4.0, 1.5)),
            ("Upper_2F_Visor_Sightline", (0.0, -3.0, 6.8), (0.0, -12.0, 6.8)),
        ],
        "m45_grand_bastion_monolith_320m": [
            ("Trench_Main_Airlock", (0.0, +16.0, 1.5), (0.0, +34.0, 1.5)),
            ("Trench_Mech_Bay", (+16.0, +16.0, 1.5), (+16.0, +34.0, 1.5)),
            ("Bastion_EastWest_Spine", (-36.0, +42.0, 1.5), (+30.0, +42.0, 1.5)),
            ("Bastion_Rear_TacticalOps", (0.0, +42.0, 1.5), (0.0, +68.0, 1.5)),
            ("Bastion_2F_Gallery_View", (0.0, +26.0, 6.0), (0.0, +14.0, 6.0)),
            ("Bastion_ExpressLift_Vertical", (+15.0, +42.0, 6.0), (+15.0, +42.0, 32.5)),
        ],
        "m45_grand_upper_citadel_220m": [
            ("UpperCitadel_Ops_Clear", (-16.0, -20.0, 2.0), (+16.0, -20.0, 2.0)),
            ("UpperCitadel_Ops_NS", (0.0, -30.0, 2.0), (0.0, +1.0, 2.0)),
        ],
    }
    for pid, tests in mil_rays.items():
        mesh = mil_cache[pid]
        rec = _export_mesh_and_update_manifest(mesh, mil_dir / f"{pid}.glb", mil_mf, pid)
        exported.append(rec)
        print(f"  Exported {pid:34s} | {rec['tris']:9,d} tris | {rec['bytes']//1024:6d} KB", flush=True)
        for label, p0, p1 in tests:
            ok, msg = _raycast_clear(mesh, p0, p1)
            ray_checks.append((pid, label, ok, msg))
            print(f"    [{'PASS' if ok else 'FAIL'}] {label:28s}: {msg}", flush=True)

    # ------------------------------------------------------------------
    # 2. `refinery_v3` (1 hollowed hero shell: `rf3_smelter_bastion_96m`)
    # ------------------------------------------------------------------
    print("\n=== [2/3] Rebuilding & Exporting Hollowed `rf3_smelter_bastion_96m` ===", flush=True)
    rf_mats = rf3.build_refinery_v3_materials("megarefinery")
    rb = rf3.RefineryBuilder("rf3_smelter_bastion_96m")
    rf3.build_rf3_smelter_bastion_96m(rb)
    rf_mesh = rb.finish(rf_mats)
    rf_dir = Path(PROJECT) / "SourceAssets" / "generated" / "loc_kit" / "refinery_v3"
    rec = _export_mesh_and_update_manifest(rf_mesh, rf_dir / "rf3_smelter_bastion_96m.glb", rf_dir / "refinery_v3_manifest.json", "rf3_smelter_bastion_96m")
    exported.append(rec)
    print(f"  Exported rf3_smelter_bastion_96m            | {rec['tris']:9,d} tris | {rec['bytes']//1024:6d} KB", flush=True)
    for label, p0, p1 in (
        ("Central_DriveThrough_Arch", (0.0, -26.0, 1.5), (0.0, +26.0, 1.5)),
        ("West_Wing_Assay_Portal", (-8.0, +6.0, 1.5), (-26.0, +6.0, 1.5)),
        ("East_Wing_Workshop_Portal", (+8.0, -2.0, 1.5), (+34.0, -2.0, 1.5)),
        ("East_Wing_Substation_Run", (+24.0, -2.0, 1.5), (+24.0, +16.0, 1.5)),
    ):
        ok, msg = _raycast_clear(rf_mesh, p0, p1)
        ray_checks.append(("rf3_smelter_bastion_96m", label, ok, msg))
        print(f"    [{'PASS' if ok else 'FAIL'}] {label:28s}: {msg}", flush=True)

    # ------------------------------------------------------------------
    # 3. `mine_v3` (2 hollowed hero shells: crusher + mine tunnel portal)
    # ------------------------------------------------------------------
    print("\n=== [3/3] Rebuilding & Exporting 2 Hollowed `mine_v3` Hero Shells ===", flush=True)
    mn_mats = mn3.build_mine_v3_materials("megamine")
    mn_dir = Path(PROJECT) / "SourceAssets" / "generated" / "loc_kit" / "mine_v3"
    mn_mf = mn_dir / "mine_v3_manifest.json"
    mn_targets = [
        ("mn3_ore_crusher_monolith_52m", mn3.build_mn3_ore_crusher_monolith_52m, [
            ("Front_Haulage_Portal", (0.0, -23.0, 1.5), (0.0, +8.0, 1.5)),
            ("Headhouse_1F_East_Lab", (0.0, +5.0, 1.5), (+11.0, +5.0, 1.5)),
            ("Headhouse_2F_Control", (-5.0, -3.0, 5.5), (+5.0, -3.0, 5.5)),
        ]),
        ("mn3_mine_portal_tunnel_mouth_24m", mn3.build_mn3_mine_portal_tunnel_mouth_24m, [
            ("Tunnel_Mouth_To_Interior", (0.0, -6.0, 1.5), (0.0, +21.0, 1.5)),
        ]),
    ]
    for pid, fn, tests in mn_targets:
        mb = mn3.MineBuilder(pid)
        fn(mb)
        mesh = mb.finish(mn_mats)
        rec = _export_mesh_and_update_manifest(mesh, mn_dir / f"{pid}.glb", mn_mf, pid)
        exported.append(rec)
        print(f"  Exported {pid:34s} | {rec['tris']:9,d} tris | {rec['bytes']//1024:6d} KB", flush=True)
        for label, p0, p1 in tests:
            ok, msg = _raycast_clear(mesh, p0, p1)
            ray_checks.append((pid, label, ok, msg))
            print(f"    [{'PASS' if ok else 'FAIL'}] {label:28s}: {msg}", flush=True)

    failed = [c for c in ray_checks if not c[2]]
    print(f"\n=== Track M3 Hollowed Shell Export DONE in {time.time()-t0:.1f}s | {len(exported)} GLBs | Raycast PASS: {len(ray_checks)-len(failed)}/{len(ray_checks)} ===", flush=True)
    if failed:
        for pid, lbl, _ok, msg in failed:
            print(f"  FAILURE: {pid}.{lbl} -> {msg}", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

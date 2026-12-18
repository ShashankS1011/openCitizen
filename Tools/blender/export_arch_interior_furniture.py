#!/usr/bin/env python3
"""Batch Blender 5.2.1 Exporter + Automated Tier-3 QA Gate for ALL `arch_*` Interior Furniture.

`Tools/blender/export_arch_interior_furniture.py`

Imports BOTH Wave 1A-1 (`ARCH_MERIDIAN_BUILDERS`) and Wave 1A-2 (`ARCH_KHARIS_BUILDERS`)
gracefully, builds each prop in a clean factory-reset Blender 5.2.1 scene using
`FrontierMicroBuilder` (full 38-slot unified superset of `MicroBuilder`), exports each `.glb`
to `SourceAssets/generated/arch_interior_furniture/<part_id>.glb`, writes a manifest JSON,
and automatically executes `tier3_qa_gate.validate_glbs(...)` on every exported `.glb`!

Usage (AWS GPU Blender 5.2.1):
  python3 Tools/cloud_gpu.py blender Tools/blender/export_arch_interior_furniture.py \
    --sync-out SourceAssets/generated/arch_interior_furniture

Optional Blender args (passed after `--`):
  --parts arch_kharis_low_table_cushions,arch_checkout_pos_counter
  --out-dir SourceAssets/generated/arch_interior_furniture
  --skip-qa
  --no-fail-qa
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Callable

try:
    import bpy
except ImportError:
    bpy = None  # Allows pure-Python syntax/registry tests outside Blender

HERE = Path(__file__).resolve().parent
LOC_KIT = HERE / "loc_kit"
PROJECT = HERE.parents[1]
DEFAULT_OUT_DIR = PROJECT / "SourceAssets" / "generated" / "arch_interior_furniture"

if str(LOC_KIT) not in sys.path:
    sys.path.insert(0, str(LOC_KIT))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import tier3_qa_gate as qa  # noqa: E402


def collect_arch_builders() -> tuple[dict[str, Callable[[Any], None]], dict[str, str]]:
    """Gracefully imports both `ARCH_MERIDIAN_BUILDERS` and `ARCH_KHARIS_BUILDERS`.

    Returns `(builders_by_id, source_module_by_id)` and raises ValueError if any part_id overlaps.
    """
    combined: dict[str, Callable[[Any], None]] = {}
    sources: dict[str, str] = {}

    for mod_name, attr_name in (
        ("arch_interior_furniture_meridian", "ARCH_MERIDIAN_BUILDERS"),
        ("arch_interior_furniture_kharis", "ARCH_KHARIS_BUILDERS"),
    ):
        try:
            mod = __import__(mod_name)
        except ImportError as exc:
            print(f"[ArchFurnitureExport] Optional module '{mod_name}' not available ({exc}); continuing.")
            continue
        reg = getattr(mod, attr_name, None)
        if not isinstance(reg, dict):
            print(f"[ArchFurnitureExport] Warning: '{mod_name}.{attr_name}' missing or not a dict.")
            continue
        for pid, fn in reg.items():
            if pid in combined:
                raise ValueError(
                    f"Duplicate arch_* part_id '{pid}' defined in both '{sources[pid]}' and '{mod_name}'!"
                )
            combined[pid] = fn
            sources[pid] = mod_name

    return combined, sources


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    if argv is None:
        raw = list(sys.argv[1:])
        if "--" in raw:
            raw = raw[raw.index("--") + 1 :]
        elif bpy is not None:
            raw = []
    else:
        raw = list(argv)
        if "--" in raw:
            raw = raw[raw.index("--") + 1 :]
    parser = argparse.ArgumentParser(description="Batch export SpaceGame arch_* Tier-3 furniture GLBs.")
    parser.add_argument(
        "--parts",
        default="",
        help="Optional comma-separated subset of arch_* part_ids to export.",
    )
    parser.add_argument(
        "--out-dir",
        default=str(DEFAULT_OUT_DIR),
        help="Destination directory for exported <part_id>.glb files.",
    )
    parser.add_argument(
        "--skip-qa",
        action="store_true",
        help="Skip automated tier3_qa_gate.validate_glbs() pass after export.",
    )
    parser.add_argument(
        "--no-fail-qa",
        action="store_true",
        help="Log QA gate report without raising non-zero exit if a prop fails QA.",
    )
    return parser.parse_args(raw)


def _snap_mesh_z_min_to_zero(mesh: Any, eps: float = 0.0005) -> float:
    """Shifts mesh vertices vertically so z_min == 0.0000 m if bevel rounding drifted z_min."""
    if not mesh.vertices:
        return 0.0
    z_min = min(v.co.z for v in mesh.vertices)
    if abs(z_min) > eps:
        for v in mesh.vertices:
            v.co.z -= z_min
        mesh.update()
        return -z_min
    return 0.0


def main(argv: list[str] | None = None) -> dict[str, Any]:
    if bpy is None:
        raise RuntimeError("Run export_arch_interior_furniture.py inside Blender 5.2.1 (`blender --background --python ...`).")

    args = _parse_args(argv)
    builders, sources = collect_arch_builders()
    if not builders:
        raise RuntimeError("No arch_* interior furniture builders found (neither Meridian nor Kharis modules loaded).")

    if args.parts.strip():
        requested = [p.strip() for p in args.parts.split(",") if p.strip()]
        missing = [p for p in requested if p not in builders]
        if missing:
            raise ValueError(f"Unknown arch_* part_id(s) requested: {missing}")
        target_ids = requested
    else:
        target_ids = sorted(builders.keys())

    out_dir = Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = PROJECT / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    # Import Blender-dependent kit helpers inside main() so module stays pure-Python testable
    from loc_kit import micro_kit as mk
    from loc_kit import micro_kit_frontier as mkf
    from loc_kit.geom import export_glb

    exported_records: list[dict[str, Any]] = []
    exported_glbs: list[Path] = []
    total_tris = 0

    for idx, pid in enumerate(target_ids, 1):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        theme_name = "frontier_arid" if pid.startswith("arch_kharis_") else "studio"
        mats = mkf.build_theme_materials(theme_name)

        mb = mkf.FrontierMicroBuilder(pid)
        builders[pid](mb)
        mesh = mb.finish(mats)
        z_shift = _snap_mesh_z_min_to_zero(mesh)

        tris = mk._mesh_tri_count(mesh)
        verts = len(mesh.vertices)
        bmin, bmax = mk._mesh_bounds(mesh)
        size_m = [round(bmax[i] - bmin[i], 4) for i in range(3)]
        slot_keys = json.loads(mesh.get("mk_slot_keys", "[]"))
        mat_names = [m.name for m in mesh.materials if m is not None]
        total_tris += tris

        tmp_obj = bpy.data.objects.new(pid, mesh)
        bpy.context.scene.collection.objects.link(tmp_obj)
        glb_path = out_dir / f"{pid}.glb"
        export_glb(tmp_obj, str(glb_path))
        bpy.data.objects.remove(tmp_obj, do_unlink=True)

        rec = {
            "index": idx,
            "id": pid,
            "source_module": sources[pid],
            "theme": theme_name,
            "glb": str(glb_path.relative_to(PROJECT)) if glb_path.is_relative_to(PROJECT) else str(glb_path),
            "bytes": glb_path.stat().st_size,
            "tris": tris,
            "verts": verts,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size_m": size_m,
            "z_min": round(bmin[2], 4),
            "z_snap_applied_m": round(z_shift, 5),
            "slot_keys": slot_keys,
            "materials": mat_names,
        }
        exported_records.append(rec)
        exported_glbs.append(glb_path)
        print(
            f"[ArchFurnitureExport] ({idx:02d}/{len(target_ids):02d}) {pid:34s} | "
            f"{tris:6,d} tris | {size_m[0]:.2f}x{size_m[1]:.2f}x{size_m[2]:.2f}m | "
            f"z_min={bmin[2]:+.4f}m | mats={len(mat_names)}",
            flush=True,
        )

    manifest = {
        "library": "SpaceGame_Tier3_ArchInteriorFurniture",
        "version": "1.0",
        "part_count": len(exported_records),
        "total_unique_tris": total_tris,
        "avg_tris_per_part": round(total_tris / max(1, len(exported_records)), 1),
        "parts": exported_records,
    }
    manifest_path = out_dir / "arch_interior_furniture_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(
        f"[ArchFurnitureExport] Manifest written: {manifest_path} "
        f"({len(exported_records)} props, {total_tris:,d} total tris)",
        flush=True,
    )

    qa_report: dict[str, Any] | None = None
    if not args.skip_qa and exported_glbs:
        qa_report = qa.validate_glbs(
            exported_glbs,
            tier="auto",
            mount_mode="ground",
            z_tol=0.008,
            bbox_tol=0.05,
            min_materials=3,
            strict_glass=True,
        )
        qa_path = out_dir / "tier3_qa_report.json"
        qa_path.write_text(json.dumps(qa_report, indent=2), encoding="utf-8")
        print(
            f"[ArchFurnitureExport] Tier-3 QA Gate: {qa_report['passed']}/{qa_report['total']} PASSED "
            f"(failed={qa_report['failed']}) -> {qa_path}",
            flush=True,
        )
        for r in qa_report["results"]:
            if not r["passed"]:
                print(
                    f"  [QA FAIL] {r['part_id']}: tris={r['triangles']} (req>={r['min_tris_required']}), "
                    f"z_min={r['z_min']}, size={r['size_zup']}, errors={r['errors']}",
                    flush=True,
                )
        if not qa_report["ok"] and not args.no_fail_qa:
            raise RuntimeError(
                f"Tier-3 QA Gate failed for {qa_report['failed']}/{qa_report['total']} arch_* furniture GLBs!"
            )

    summary = {
        "ok": True if (qa_report is None or qa_report["ok"] or args.no_fail_qa) else False,
        "exported_count": len(exported_records),
        "total_tris": total_tris,
        "manifest": str(manifest_path),
        "qa_passed": qa_report["passed"] if qa_report else None,
        "qa_total": qa_report["total"] if qa_report else None,
    }
    print(json.dumps(summary, indent=2), flush=True)
    return summary


if __name__ == "__main__":
    main()

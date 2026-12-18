#!/usr/bin/env python3
"""Exports ONLY the 15 Wave 1B-2 Tier-3 interior & civic hero prop GLBs on AWS GPU Blender 5.2.1.

`Tools/blender/export_wave1b_interior_props.py`

Exports into a temporary staging folder and copies ONLY the 15 upgraded `.glb` files into their
canonical `SourceAssets/generated/loc_kit/<kit>/` locations so existing full-kit `*_manifest.json`
files are never clobbered, then validates all 15 exported GLBs with `tier3_qa_gate.py`
(`--strict-glass` enabled, Smart-Object bounding-box parity, ground contact, tri-budget & >=3 mats):

  MicroKitFrontier (5 props — 1,674 live world instances, 4,613 Smart-Object slots):
    1. micro_kit_frontier/mkf_padded_booth_table_4m.glb
    2. micro_kit_frontier/mkf_tool_workbench_4m.glb
    3. micro_kit_frontier/mkf_street_kiosk_counter_4m.glb
    4. micro_kit_frontier/mkf_holo_bounty_jukebox.glb
    5. micro_kit_frontier/mkf_crew_bunk_pod_4m.glb

  MicroKitLivingCivic (7 props — 3,961 live world instances, 2,891 Smart-Object slots):
    6. micro_kit_living_civic/mkl_fire_suppression_cabinet.glb
    7. micro_kit_living_civic/mkl_recycling_compactor_bin.glb
    8. micro_kit_living_civic/mkl_personal_workstation_desk.glb
    9. micro_kit_living_civic/mkl_vending_dispenser_unit.glb
   10. micro_kit_living_civic/mkl_holo_directory_kiosk.glb
   11. micro_kit_living_civic/mkl_lounge_sofa_curved.glb
   12. micro_kit_living_civic/mkl_atrium_planter_bench_4m.glb

  MicroKit Core (3 props — 2,974 live world instances, 1,896 Smart-Object slots):
   13. micro_kit/mk_int_ergo_chair.glb
   14. micro_kit/mk_int_wall_cabinet.glb
   15. micro_kit/mk_int_tactical_console.glb

Usage (ALWAYS on AWS GPU Blender 5.2.1):
  python3 Tools/cloud_gpu.py blender Tools/blender/export_wave1b_interior_props.py \
    --sync-out SourceAssets/generated/loc_kit/micro_kit_frontier/mkf_padded_booth_table_4m.glb \
    --sync-out SourceAssets/generated/loc_kit/micro_kit_frontier/mkf_tool_workbench_4m.glb \
    --sync-out SourceAssets/generated/loc_kit/micro_kit_frontier/mkf_street_kiosk_counter_4m.glb \
    --sync-out SourceAssets/generated/loc_kit/micro_kit_frontier/mkf_holo_bounty_jukebox.glb \
    --sync-out SourceAssets/generated/loc_kit/micro_kit_frontier/mkf_crew_bunk_pod_4m.glb \
    --sync-out SourceAssets/generated/loc_kit/micro_kit_living_civic/mkl_fire_suppression_cabinet.glb \
    --sync-out SourceAssets/generated/loc_kit/micro_kit_living_civic/mkl_recycling_compactor_bin.glb \
    --sync-out SourceAssets/generated/loc_kit/micro_kit_living_civic/mkl_personal_workstation_desk.glb \
    --sync-out SourceAssets/generated/loc_kit/micro_kit_living_civic/mkl_vending_dispenser_unit.glb \
    --sync-out SourceAssets/generated/loc_kit/micro_kit_living_civic/mkl_holo_directory_kiosk.glb \
    --sync-out SourceAssets/generated/loc_kit/micro_kit_living_civic/mkl_lounge_sofa_curved.glb \
    --sync-out SourceAssets/generated/loc_kit/micro_kit_living_civic/mkl_atrium_planter_bench_4m.glb \
    --sync-out SourceAssets/generated/loc_kit/micro_kit/mk_int_ergo_chair.glb \
    --sync-out SourceAssets/generated/loc_kit/micro_kit/mk_int_wall_cabinet.glb \
    --sync-out SourceAssets/generated/loc_kit/micro_kit/mk_int_tactical_console.glb
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
LOC_KIT = HERE / "loc_kit"
PROJECT = HERE.parents[1]
if str(LOC_KIT) not in sys.path:
    sys.path.insert(0, str(LOC_KIT))

import tier3_qa_gate as qa

WAVE1B_INTERIOR_SPECS: tuple[tuple[str, str], ...] = (
    # MicroKitFrontier (5)
    ("micro_kit_frontier", "mkf_padded_booth_table_4m"),
    ("micro_kit_frontier", "mkf_tool_workbench_4m"),
    ("micro_kit_frontier", "mkf_street_kiosk_counter_4m"),
    ("micro_kit_frontier", "mkf_holo_bounty_jukebox"),
    ("micro_kit_frontier", "mkf_crew_bunk_pod_4m"),
    # MicroKitLivingCivic (7)
    ("micro_kit_living_civic", "mkl_fire_suppression_cabinet"),
    ("micro_kit_living_civic", "mkl_recycling_compactor_bin"),
    ("micro_kit_living_civic", "mkl_personal_workstation_desk"),
    ("micro_kit_living_civic", "mkl_vending_dispenser_unit"),
    ("micro_kit_living_civic", "mkl_holo_directory_kiosk"),
    ("micro_kit_living_civic", "mkl_lounge_sofa_curved"),
    ("micro_kit_living_civic", "mkl_atrium_planter_bench_4m"),
    # MicroKit Core (3)
    ("micro_kit", "mk_int_ergo_chair"),
    ("micro_kit", "mk_int_wall_cabinet"),
    ("micro_kit", "mk_int_tactical_console"),
)


def main() -> None:
    import bpy
    import micro_kit as mk
    import micro_kit_frontier as mkf
    import micro_kit_living_civic as mkl

    kit_builders: dict[str, Any] = {
        "micro_kit_frontier": mkf.build_micro_kit_frontier_cache,
        "micro_kit_living_civic": mkl.build_living_civic_cache,
        "micro_kit": mk.build_micro_kit_cache,
    }

    # Optional CLI filter after `--` (e.g. `-- mk_int_ergo_chair mkf_padded_booth_table_4m`)
    only_ids: set[str] = set()
    if "--" in sys.argv:
        idx = sys.argv.index("--")
        only_ids = {arg.strip() for arg in sys.argv[idx + 1 :] if arg.strip() and not arg.startswith("-")}

    selected = [
        (kit_dir, part_id)
        for kit_dir, part_id in WAVE1B_INTERIOR_SPECS
        if not only_ids or part_id in only_ids
    ]

    results: list[dict[str, Any]] = []
    exported_glbs: list[Path] = []

    with tempfile.TemporaryDirectory(prefix="wave1b_tier3_interior_") as tmp_root:
        for kit_dir, part_id in selected:
            build_fn = kit_builders[kit_dir]
            bpy.ops.wm.read_factory_settings(use_empty=True)
            stage_dir = os.path.join(tmp_root, kit_dir)
            cache = build_fn(part_ids=[part_id], export_dir=stage_dir, verbose=True)
            src_glb = Path(stage_dir) / f"{part_id}.glb"
            dst_dir = PROJECT / "SourceAssets" / "generated" / "loc_kit" / kit_dir
            dst_dir.mkdir(parents=True, exist_ok=True)
            dst_glb = dst_dir / f"{part_id}.glb"
            shutil.copy2(src_glb, dst_glb)
            exported_glbs.append(dst_glb)

            mesh = cache[part_id]
            tris = mk._mesh_tri_count(mesh)
            bmin, bmax = mk._mesh_bounds(mesh)
            rec = {
                "kit": kit_dir,
                "part_id": part_id,
                "glb": str(dst_glb.relative_to(PROJECT)),
                "bytes": dst_glb.stat().st_size,
                "tris": tris,
                "size_m": [round(bmax[i] - bmin[i], 4) for i in range(3)],
                "z_min": round(bmin[2], 4),
            }
            results.append(rec)
            print(
                f"[Wave1B-2 Export] {part_id}: {tris:,} tris, {rec['bytes']:,} bytes, "
                f"size={rec['size_m']}, z_min={rec['z_min']}"
            )

    qa_report = qa.validate_glbs(
        exported_glbs,
        tier="auto",
        mount_mode="ground",
        z_tol=0.008,
        bbox_tol=0.05,
        min_materials=3,
        strict_glass=True,
    )

    summary = {
        "ok": bool(qa_report.get("ok")),
        "exported_count": len(results),
        "exported": results,
        "qa_gate": qa_report,
    }
    print(json.dumps(summary, indent=2))
    if not qa_report.get("ok"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Exports ONLY the 4 Tier-3 upgraded hero eye-level street prop GLBs on AWS GPU Blender 5.2.1.

`Tools/blender/export_tier3_eye_level_props.py`

Exports into a temporary staging folder and copies ONLY the 4 `.glb` files into their canonical
`SourceAssets/generated/loc_kit/<kit>/` locations so existing full-kit `*_manifest.json` files
are never clobbered:
  1. micro_kit_frontier/mkf_civic_planter_bench_4m.glb
  2. micro_kit/mk_deck_strobe_bollard.glb
  3. micro_kit_hangar_armory/mkh_deployable_cover_barricade.glb
  4. micro_kit_underworld_grunge/mku_battered_concrete_bollard_row_4m.glb

Usage (ALWAYS on AWS GPU Blender 5.2.1):
  python3 Tools/cloud_gpu.py blender Tools/blender/export_tier3_eye_level_props.py \
    --sync-out SourceAssets/generated/loc_kit/micro_kit_frontier/mkf_civic_planter_bench_4m.glb \
    --sync-out SourceAssets/generated/loc_kit/micro_kit/mk_deck_strobe_bollard.glb \
    --sync-out SourceAssets/generated/loc_kit/micro_kit_hangar_armory/mkh_deployable_cover_barricade.glb \
    --sync-out SourceAssets/generated/loc_kit/micro_kit_underworld_grunge/mku_battered_concrete_bollard_row_4m.glb
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
LOC_KIT = HERE / "loc_kit"
PROJECT = HERE.parents[1]
if str(LOC_KIT) not in sys.path:
    sys.path.insert(0, str(LOC_KIT))

import micro_kit as mk
import micro_kit_frontier as mkf
import micro_kit_hangar_armory as mkh
import micro_kit_underworld_grunge as mku


TARGETS = (
    ("micro_kit_frontier", "mkf_civic_planter_bench_4m", mkf.build_micro_kit_frontier_cache),
    ("micro_kit", "mk_deck_strobe_bollard", mk.build_micro_kit_cache),
    ("micro_kit_hangar_armory", "mkh_deployable_cover_barricade", mkh.build_hangar_armory_cache),
    ("micro_kit_underworld_grunge", "mku_battered_concrete_bollard_row_4m", mku.build_underworld_cache),
)


def main() -> None:
    results = []
    with tempfile.TemporaryDirectory(prefix="tier3_props_") as tmp_root:
        for kit_dir, part_id, build_fn in TARGETS:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            stage_dir = os.path.join(tmp_root, kit_dir)
            cache = build_fn(part_ids=[part_id], export_dir=stage_dir, verbose=True)
            src_glb = Path(stage_dir) / f"{part_id}.glb"
            dst_dir = PROJECT / "SourceAssets" / "generated" / "loc_kit" / kit_dir
            dst_dir.mkdir(parents=True, exist_ok=True)
            dst_glb = dst_dir / f"{part_id}.glb"
            shutil.copy2(src_glb, dst_glb)
            mesh = cache[part_id]
            tris = mk._mesh_tri_count(mesh)
            bmin, bmax = mk._mesh_bounds(mesh)
            results.append(
                {
                    "kit": kit_dir,
                    "part_id": part_id,
                    "glb": str(dst_glb.relative_to(PROJECT)),
                    "bytes": dst_glb.stat().st_size,
                    "tris": tris,
                    "size_m": [round(bmax[i] - bmin[i], 4) for i in range(3)],
                    "z_min": round(bmin[2], 4),
                }
            )
            print(f"[Tier3Export] Exported {part_id}: {tris} tris, {dst_glb.stat().st_size} bytes, size={results[-1]['size_m']}")
    print(json.dumps({"ok": True, "exported": results}, indent=2))


if __name__ == "__main__":
    main()

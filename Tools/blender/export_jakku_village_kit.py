#!/usr/bin/env python3
"""Exports ALL 14 AAA Tier-3 Jakku-Style Poor Desert Village, Scavenger Tarp-Outpost &
Frontier Homestead GLBs + 9 paired `_c.glb` walkable collision meshes on AWS GPU Blender 5.2.1
and validates every exported GLB through `tier3_qa_gate.py`.

`Tools/blender/export_jakku_village_kit.py`

Outputs into `SourceAssets/generated/loc_kit/jakku_village_kit/`:
  - 14 visual AAA Tier-3 `.glb` meshes (`jv_*`, `25k–140k` tris each, `0` translucent glass, `z_min == 0.0`)
  - 9 paired `_c.glb` walkable collision meshes (open enterable doorways & walk-under tarp aisles)
  - `jakku_village_kit_manifest.json`

Usage (offline dry-run without Blender):
  python3 Tools/blender/export_jakku_village_kit.py --dry-run

Usage (live AWS GPU Blender 5.2.1):
  python3 Tools/cloud_gpu.py blender Tools/blender/export_jakku_village_kit.py \\
    --sync-out SourceAssets/generated/loc_kit/jakku_village_kit \\
    --sync-out SourceAssets/generated/tier3_sheets -- \\
    --qa-json SourceAssets/generated/loc_kit/jakku_village_kit/jakku_village_qa.json \\
    --contact-sheet SourceAssets/generated/tier3_sheets/jakku_village_kit_sheet.jpg

Optional flags (pass after `--` under Blender, or directly under python3 `--dry-run`):
  --dry-run                                   Offline manifest/contract check without bpy
  --parts <part_id> ...                       Export a specific subset of `jv_*` part IDs
  --qa-json /path/to/jakku_village_qa.json    Write full tier3_qa_gate JSON report
  --contact-sheet /path/to/sheet.jpg          Render 4-view Cycles OptiX studio sheet (<450 KB)
  --no-strict-glass                           Disable strict raw *_glass rejection (default: strict)
"""

from __future__ import annotations

import argparse
import json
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

KIT_DIR = "jakku_village_kit"
OUT_DIR = PROJECT / "SourceAssets" / "generated" / "loc_kit" / KIT_DIR
DEFAULT_CONTACT_SHEET = PROJECT / "SourceAssets" / "generated" / "tier3_sheets" / "jakku_village_kit_sheet.jpg"

# Canonical 14-Asset Manifest: (kit_dir, part_id, mount_mode, tier_band, has_collider, enterable)
JAKKU_VILLAGE_MANIFEST: tuple[tuple[str, str, str, str, bool, bool], ...] = (
    (KIT_DIR, "jv_tarp_pavilion_market_8m",       "ground", "hero",   True,  True),
    (KIT_DIR, "jv_low_hoop_tent_storage_6m",      "ground", "hero",   True,  False),
    (KIT_DIR, "jv_scrap_trough_bin_4m",           "ground", "medium", False, False),
    (KIT_DIR, "jv_tarp_canopy_cluster_12m",       "ground", "hero",   True,  True),
    (KIT_DIR, "jv_adobe_tarp_hut_enterable_8m",   "ground", "hero",   True,  True),
    (KIT_DIR, "jv_salvage_shelter_shack_6m",      "ground", "hero",   True,  True),
    (KIT_DIR, "jv_water_drum_barrel_cluster_4m",  "ground", "medium", False, False),
    (KIT_DIR, "jv_burlap_sack_cargo_pile_4m",     "ground", "medium", False, False),
    (KIT_DIR, "jv_moisture_still_rig_4m",         "ground", "medium", False, False),
    (KIT_DIR, "jv_salvage_sorting_bench_4m",      "ground", "medium", True,  False),
    (KIT_DIR, "jv_pole_lantern_and_pennant_6m",   "ground", "medium", False, False),
    (KIT_DIR, "jv_sandbag_berm_fence_6m",         "ground", "medium", True,  False),
    (KIT_DIR, "jv_arden_tarp_homestead_tent_8m",  "ground", "hero",   True,  True),
    (KIT_DIR, "jv_arden_timber_lean_to_shack_6m", "ground", "hero",   True,  True),
)

JAKKU_PART_IDS: tuple[str, ...] = tuple(row[1] for row in JAKKU_VILLAGE_MANIFEST)

# 4 signature hero showcases for the 4-view Cycles OptiX studio contact sheet
CONTACT_SHEET_HERO_IDS: tuple[str, ...] = (
    "jv_tarp_pavilion_market_8m",
    "jv_low_hoop_tent_storage_6m",
    "jv_adobe_tarp_hut_enterable_8m",
    "jv_arden_tarp_homestead_tent_8m",
)

TIER3_MIN_TRIS: dict[str, int] = {"medium": 25_000, "hero": 35_000}
TIER3_MAX_TRIS: int = 140_000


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
        description="Export & QA-validate the 14-asset AAA Tier-3 Jakku Village & Frontier Tarp Kit."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Offline dry-run: verify manifest, target selection & collider parity without Blender.",
    )
    parser.add_argument("--parts", nargs="*", default=None, help="Optional subset of jv_* part IDs.")
    parser.add_argument("--qa-json", default=None, help="Optional output path for tier3_qa_gate JSON report.")
    parser.add_argument(
        "--contact-sheet",
        default=None,
        help="Optional output JPEG path for 4-view Cycles OptiX studio contact sheet (<450 KB).",
    )
    parser.add_argument(
        "--no-strict-glass",
        action="store_true",
        help="Disable strict raw *_glass slot rejection (default: strict).",
    )
    return parser.parse_args(raw)


def _select_targets(args: argparse.Namespace) -> list[tuple[str, str, str, str, bool, bool]]:
    wanted = set(args.parts) if args.parts else None
    targets = [row for row in JAKKU_VILLAGE_MANIFEST if wanted is None or row[1] in wanted]
    if not targets:
        raise ValueError(f"No matching jakku_village_kit parts for --parts={args.parts}")
    return targets


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    targets = _select_targets(args)

    if args.dry_run:
        plan_rows: list[dict[str, Any]] = []
        for kit_dir, pid, mount_mode, tier_band, has_col, enterable in targets:
            dst_glb = OUT_DIR / f"{pid}.glb"
            col_glb = OUT_DIR / f"{pid}_c.glb"
            plan_rows.append(
                {
                    "kit": kit_dir,
                    "part_id": pid,
                    "mount_mode": mount_mode,
                    "tier_band": tier_band,
                    "min_tris": TIER3_MIN_TRIS[tier_band],
                    "max_tris": TIER3_MAX_TRIS,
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
            "Live export requires Blender 5.2.1 (`bpy`). Use `--dry-run` for offline pure-Python verification."
        )

    from loc_kit import jakku_village_kit as jv
    from loc_kit import micro_kit as mk

    bpy.ops.wm.read_factory_settings(use_empty=True)
    part_ids = [row[1] for row in targets]
    meta_lookup = {row[1]: (row[2], row[3], row[4], row[5]) for row in targets}

    exported_records: list[dict[str, Any]] = []
    exported_items: list[tuple[Path, str, str, bool]] = []
    collider_failures: list[str] = []
    tri_budget_failures: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="jakku_village_tier3_") as tmp_root:
        stage_dir = os.path.join(tmp_root, KIT_DIR)
        mats = jv.build_jv_materials(twilight=False)
        cache, manifest = jv.build_jakku_village_cache(
            mats, part_ids=part_ids, export_dir=stage_dir, verbose=True
        )

        OUT_DIR.mkdir(parents=True, exist_ok=True)
        # Copy generated manifest
        src_manifest = Path(stage_dir) / f"{KIT_DIR}_manifest.json"
        if src_manifest.exists():
            shutil.copy2(src_manifest, OUT_DIR / f"{KIT_DIR}_manifest.json")

        for pid in part_ids:
            mount_mode, tier_band, has_col, enterable = meta_lookup[pid]
            src_glb = Path(stage_dir) / f"{pid}.glb"
            dst_glb = OUT_DIR / f"{pid}.glb"
            shutil.copy2(src_glb, dst_glb)
            exported_items.append((dst_glb, mount_mode, tier_band, has_col))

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

            min_req = TIER3_MIN_TRIS[tier_band]
            if tris < min_req or tris > TIER3_MAX_TRIS:
                tri_budget_failures.append(
                    {"part_id": pid, "tris": tris, "min": min_req, "max": TIER3_MAX_TRIS}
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
                f"[JakkuVillageExport] {pid:34s} | {tris:7,d} tris | "
                f"size={size_m} | z_min={z_min_v:+.4f} | col={col_bytes:,d}B | {rec['bytes']:,d}B",
                flush=True,
            )

    # Validate every exported visual GLB through tier3_qa_gate.py
    qa_results: list[dict[str, Any]] = []
    all_qa_ok = True
    for glb_path, mount_mode, tier_band, _has_col in exported_items:
        res = qa.validate_glb(
            glb_path,
            tier=tier_band,
            mount_mode=mount_mode,
            z_tol=0.008,
            bbox_tol=0.05,
            min_materials=3,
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
                },
                indent=2,
            ),
            encoding="utf-8",
        )

    if args.contact_sheet:
        exported_by_id = {p.stem: p for p, _mm, _tb, _hc in exported_items}
        picked: list[Path] = [
            exported_by_id[hid] for hid in CONTACT_SHEET_HERO_IDS if hid in exported_by_id
        ]
        for glb_p, _mm, _tb, _hc in exported_items:
            if len(picked) >= 4:
                break
            if glb_p not in picked:
                picked.append(glb_p)
        sheet_out = Path(args.contact_sheet)
        sheet_out.parent.mkdir(parents=True, exist_ok=True)
        qa.render_contact_sheet(
            picked[:4],
            str(sheet_out),
            samples=32,
            max_bytes=440_000,
            qa_kwargs={"mount_mode": "ground", "strict_glass": not args.no_strict_glass},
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
        "exported": exported_records,
        "qa_results": qa_summary["results"],
    }
    print(json.dumps(payload, indent=2), flush=True)
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

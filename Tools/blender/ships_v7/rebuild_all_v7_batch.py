#!/usr/bin/env python3
"""Single-Shot AWS Blender 5.2 OptiX Batch Rebuilder for ALL 8 SpaceGame V7 Hero Ships.

Runs all 8 `build_*_v7.py` ship builders sequentially inside ONE headless Blender 5.2
invocation — eliminating 7x Blender cold-start & shader-compile overhead — while resetting
the scene (`read_factory_settings(use_empty=True)` + orphan purge + `gc.collect()`) between
vessels so host RAM and NVIDIA L4 VRAM stay flat across Bastion, Sovereign & Foundry.

For each built ship, this script:
  1. Exports `{ship_id}.glb`, `{ship_id}_c.glb`, and `{ship_id}_report.json` under
     `SourceAssets/generated/ships_v7/{ship_id}/`.
  2. Optionally renders the 6-angle Blender Cycles OptiX inspection studio JPEGs
     (skip with `--no-render` for fastest `.glb` + `_c.glb` turnaround before UE 5.8 import).
  3. Copies the updated `{ship_id}_report.json` to `Content/Ships/V7/{ship_id}_report.json`.
  4. Writes a consolidated audit summary JSON to
     `SourceAssets/generated/ships_v7/v7_fleet_rebuild_summary.json` recording every ship's
     sightline `clear_pct`, room/light/elevator/stair/prop counts, clearcoat & collision checks.

Usage (AWS NVIDIA L4 GPU via Tools/cloud_gpu.py — NEVER local Mac Blender):
    # Ultra-fast 8-ship GLB + collision + report rebuild (no Cycles JPEGs):
    python3 Tools/cloud_gpu.py blender Tools/blender/ships_v7/rebuild_all_v7_batch.py \\
      --sync-in SourceAssets/generated/ship_textures \\
      --sync-out SourceAssets/generated/ships_v7 \\
      --sync-out Content/Ships/V7 -- --no-render

    # Full 8-ship rebuild + updated 6-angle Cycles OptiX studio sheets:
    python3 Tools/cloud_gpu.py blender Tools/blender/ships_v7/rebuild_all_v7_batch.py \\
      --sync-in SourceAssets/generated/ship_textures \\
      --sync-out SourceAssets/generated/ships_v7 \\
      --sync-out Content/Ships/V7 -- --samples 64

Offline CPU verification (outside Blender):
    python3 Tools/blender/ships_v7/rebuild_all_v7_batch.py --dry-run
"""

from __future__ import annotations

import argparse
import gc
import importlib
import json
import os
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_THIS_DIR = Path(__file__).resolve().parent
_BLENDER_DIR = _THIS_DIR.parent
_PROJECT_ROOT = _BLENDER_DIR.parent.parent
if str(_BLENDER_DIR) not in sys.path:
    sys.path.insert(0, str(_BLENDER_DIR))

try:
    import bpy  # type: ignore[import-not-found]

    _HAS_BLENDER = True
except ImportError:
    bpy = None
    _HAS_BLENDER = False


V7_FLEET_SPECS: tuple[dict[str, str], ...] = (
    {
        "ship_id": "wyvern_v7",
        "module": "ships_v7.build_wyvern_v7",
        "build_fn": "build_wyvern_v7_scene",
        "render_fn": "render_wyvern_v7_inspection_studio",
        "out_dir_attr": "WYVERN_V7_OUT_DIR",
    },
    {
        "ship_id": "shrike_v7",
        "module": "ships_v7.build_shrike_v7",
        "build_fn": "build_shrike_v7_scene",
        "render_fn": "render_shrike_v7_inspection_studio",
        "out_dir_attr": "SHRIKE_V7_OUT_DIR",
    },
    {
        "ship_id": "halcyon_v7",
        "module": "ships_v7.build_halcyon_v7",
        "build_fn": "build_halcyon_v7_scene",
        "render_fn": "render_halcyon_v7_inspection_studio",
        "out_dir_attr": "HALCYON_V7_OUT_DIR",
    },
    {
        "ship_id": "bastion_v7",
        "module": "ships_v7.build_bastion_v7",
        "build_fn": "build_bastion_v7_scene",
        "render_fn": "render_bastion_v7_inspection_studio",
        "out_dir_attr": "BASTION_V7_OUT_DIR",
    },
    {
        "ship_id": "kestrel_v7",
        "module": "ships_v7.build_kestrel_v7",
        "build_fn": "build_kestrel_v7_scene",
        "render_fn": "render_kestrel_v7_inspection_studio",
        "out_dir_attr": "KESTREL_V7_OUT_DIR",
    },
    {
        "ship_id": "sovereign_v7",
        "module": "ships_v7.build_sovereign_v7",
        "build_fn": "build_sovereign_v7_scene",
        "render_fn": "render_sovereign_v7_inspection_studio",
        "out_dir_attr": "SOVEREIGN_V7_OUT_DIR",
    },
    {
        "ship_id": "nightjar_v7",
        "module": "ships_v7.build_nightjar_v7",
        "build_fn": "build_nightjar_v7_scene",
        "render_fn": "render_nightjar_v7_inspection_studio",
        "out_dir_attr": "NIGHTJAR_V7_OUT_DIR",
    },
    {
        "ship_id": "foundry_v7",
        "module": "ships_v7.build_foundry_v7",
        "build_fn": "build_foundry_v7_scene",
        "render_fn": "render_foundry_v7_inspection_studio",
        "out_dir_attr": "FOUNDRY_V7_OUT_DIR",
    },
)

DEFAULT_SUMMARY_PATH = _PROJECT_ROOT / "SourceAssets" / "generated" / "ships_v7" / "v7_fleet_rebuild_summary.json"
CONTENT_SHIPS_V7_DIR = _PROJECT_ROOT / "Content" / "Ships" / "V7"


def _parse_ship_filter(raw_ships: list[str] | None) -> list[dict[str, str]]:
    if not raw_ships:
        return list(V7_FLEET_SPECS)
    wanted: list[str] = []
    for item in raw_ships:
        for tok in item.split(","):
            t = tok.strip().lower()
            if t:
                wanted.append(t)
    by_id = {spec["ship_id"]: spec for spec in V7_FLEET_SPECS}
    selected: list[dict[str, str]] = []
    unknown: list[str] = []
    for tok in wanted:
        key = tok if tok.endswith("_v7") else f"{tok}_v7"
        if key in by_id:
            if by_id[key] not in selected:
                selected.append(by_id[key])
        else:
            unknown.append(tok)
    if unknown:
        raise ValueError(f"Unknown V7 ship id(s): {unknown}. Valid: {list(by_id.keys())}")
    return selected


def build_fleet_summary_entry(
    ship_id: str,
    report: dict[str, Any],
    out_dir: Path,
    *,
    elapsed_s: float = 0.0,
    rendered_studio: bool = False,
    copied_to_content: bool = False,
) -> dict[str, Any]:
    """Extracts a uniform sightline, interior density & artifact summary row from any V7 report."""
    sa = report.get("cockpit_sightline_audit") or report.get("sightline_audit") or {}
    raw_clear = sa.get("clear_pct", sa.get("unobstructed_pct", 0.0))
    clear_pct = round(float(raw_clear), 2) if raw_clear is not None else 0.0
    center_clear = bool(sa.get("center_cone_clear", sa.get("pass_100pct_clear", clear_pct >= 99.9)))

    rooms = report.get("rooms") or []
    lights = report.get("lights") or []
    elevators = report.get("elevators") or []
    stairs = report.get("stairs") or []
    components = report.get("components") or report.get("systems") or []
    stations = report.get("stations") or []
    kit_parts = report.get("kit_parts_used") or []
    bespoke_instances = int(report.get("bespoke_ext_instances") or 0)

    cc = report.get("clearcoat_audit") or {}
    zero_clearcoat = bool(cc.get("zero_clearcoat_pass", False))
    col_info = report.get("collision_glb") or {}
    valid_col = bool(col_info.get("valid_collision_mesh", False))

    glb_path = out_dir / f"{ship_id}.glb"
    col_path = out_dir / f"{ship_id}_c.glb"
    glb_bytes = glb_path.stat().st_size if glb_path.is_file() else 0
    col_bytes = col_path.stat().st_size if col_path.is_file() else 0

    triangles = int(
        report.get("triangles")
        or report.get("total_triangles")
        or (report.get("mesh_stats") or {}).get("triangles")
        or 0
    )

    ok = (
        clear_pct >= 95.0
        and center_clear
        and zero_clearcoat
        and valid_col
        and glb_bytes > 100_000
        and col_bytes > 5_000
    )

    return {
        "ship_id": ship_id,
        "ok": ok,
        "elapsed_s": round(elapsed_s, 2),
        "rendered_studio": rendered_studio,
        "sightline_clear_pct": clear_pct,
        "sightline_center_clear": center_clear,
        "rooms_count": len(rooms),
        "lights_count": len(lights),
        "elevators_count": len(elevators),
        "stairs_count": len(stairs),
        "components_count": len(components),
        "stations_count": len(stations),
        "kit_parts_count": len(kit_parts),
        "bespoke_ext_instances": bespoke_instances,
        "prop_and_assembly_total": bespoke_instances + len(kit_parts) + len(components) + len(stations),
        "triangles": triangles,
        "glb_bytes": glb_bytes,
        "collision_glb_bytes": col_bytes,
        "zero_clearcoat_pass": zero_clearcoat,
        "valid_collision_mesh": valid_col,
        "report_copied_to_content": copied_to_content,
    }


def _reset_blender_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try:
        bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    except Exception:
        pass
    gc.collect()


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    if argv is None:
        raw = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    else:
        raw = list(argv)
    ap = argparse.ArgumentParser(
        description="Single-shot AWS Blender 5.2 OptiX batch builder for all 8 V7 hero ships."
    )
    ap.add_argument(
        "--ships",
        nargs="+",
        default=None,
        help="Optional comma/space-separated subset of V7 ships (default: all 8).",
    )
    ap.add_argument(
        "--no-render",
        action="store_true",
        help="Skip 6-angle Blender Cycles studio renders for fastest GLB + collision + report export.",
    )
    ap.add_argument(
        "--samples",
        type=int,
        default=64,
        help="Cycles sample count when studio renders are enabled (default: 64).",
    )
    ap.add_argument(
        "--export-kit",
        action="store_true",
        help="Also re-export each ship's bespoke V7 exterior kit GLBs (default: False).",
    )
    ap.add_argument(
        "--split-parts",
        action="store_true",
        default=False,
        help="Opt-in Phase A Track A1 split export: emit moving articulated sub-part GLBs under parts/ (default: False monolithic).",
    )
    ap.add_argument(
        "--no-copy-content",
        action="store_true",
        help="Do not copy updated *_report.json files into Content/Ships/V7/.",
    )
    ap.add_argument(
        "--out-summary",
        default=str(DEFAULT_SUMMARY_PATH),
        help="Output path for consolidated v7_fleet_rebuild_summary.json.",
    )
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="Verify all 8 builder modules, entrypoints & existing report schema offline (no Blender needed).",
    )
    return ap.parse_args(raw)


def _run_dry_run(specs: list[dict[str, str]]) -> int:
    print(f"[rebuild_all_v7_batch] DRY-RUN verifying {len(specs)} V7 ship builders offline...", flush=True)
    for spec in specs:
        mod = importlib.import_module(spec["module"])
        out_dir = Path(getattr(mod, spec["out_dir_attr"]))
        # Verify the build & render symbols exist in source (inside `if _HAS_BLENDER:` when offline)
        mod_src = Path(mod.__file__ or "").read_text(encoding="utf-8")
        for fn_key in ("build_fn", "render_fn"):
            fn_name = spec[fn_key]
            if f"def {fn_name}(" not in mod_src:
                raise RuntimeError(f"{spec['module']} missing `def {fn_name}(`!")
        if "split_parts: bool = False" not in mod_src:
            raise RuntimeError(f"{spec['module']} missing opt-in `split_parts: bool = False`!")
        rep_path = out_dir / f"{spec['ship_id']}_report.json"
        if rep_path.is_file():
            rep = json.loads(rep_path.read_text(encoding="utf-8"))
            row = build_fleet_summary_entry(spec["ship_id"], rep, out_dir)
            print(
                f"  [dry-run] {row['ship_id']:13s} | existing_sightline={row['sightline_clear_pct']:5.1f}% | "
                f"rooms={row['rooms_count']} lights={row['lights_count']} bespoke={row['bespoke_ext_instances']} "
                f"props={row['prop_and_assembly_total']}",
                flush=True,
            )
        else:
            print(f"  [dry-run] {spec['ship_id']:13s} | module verified (no existing report yet)", flush=True)
    print(f"[rebuild_all_v7_batch] DRY-RUN OK ({len(specs)}/{len(specs)} builders ready).", flush=True)
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    specs = _parse_ship_filter(args.ships)

    if args.dry_run:
        return _run_dry_run(specs)

    if not _HAS_BLENDER:
        print(
            "Run rebuild_all_v7_batch.py inside AWS Blender 5.2 via Tools/cloud_gpu.py "
            "(or pass --dry-run offline)!",
            file=sys.stderr,
        )
        return 2

    t_batch0 = time.time()
    CONTENT_SHIPS_V7_DIR.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []
    failures: list[str] = []

    print(
        f"[rebuild_all_v7_batch] Starting single-session Blender 5.2 rebuild for {len(specs)} V7 ship(s) "
        f"(render_studio={not args.no_render}, samples={args.samples}, export_kit={args.export_kit}, "
        f"split_parts={args.split_parts})",
        flush=True,
    )

    for idx, spec in enumerate(specs, start=1):
        ship_id = spec["ship_id"]
        t0 = time.time()
        print(f"\n[rebuild_all_v7_batch] === [{idx}/{len(specs)}] Building {ship_id} ===", flush=True)
        try:
            _reset_blender_scene()
            mod = importlib.import_module(spec["module"])
            out_dir = Path(getattr(mod, spec["out_dir_attr"]))
            out_dir.mkdir(parents=True, exist_ok=True)
            build_fn = getattr(mod, spec["build_fn"])
            render_fn = getattr(mod, spec["render_fn"])

            stale_ue5 = out_dir / f"{ship_id}_ue5.glb"
            if stale_ue5.exists():
                print(
                    f"[rebuild_all_v7_batch] WARNING: stale {stale_ue5.name} present in {out_dir}; "
                    f"import_modular_kits.py prefers *_ue5.glb over *.glb!",
                    flush=True,
                )

            scene = bpy.context.scene
            _objs, report = build_fn(
                scene,
                export_glb=True,
                export_kit=args.export_kit,
                out_dir=str(out_dir),
                split_parts=args.split_parts,
            )
            if not args.no_render:
                render_fn(scene, report, out_dir=str(out_dir), samples=args.samples)

            copied = False
            rep_src = out_dir / f"{ship_id}_report.json"
            if not args.no_copy_content and rep_src.is_file():
                shutil.copy2(rep_src, CONTENT_SHIPS_V7_DIR / f"{ship_id}_report.json")
                copied = True

            elapsed = time.time() - t0
            row = build_fleet_summary_entry(
                ship_id,
                report,
                out_dir,
                elapsed_s=elapsed,
                rendered_studio=not args.no_render,
                copied_to_content=copied,
            )
            results.append(row)
            status = "PASS" if row["ok"] else "WARN"
            if not row["ok"]:
                failures.append(f"{ship_id}: gate failed (clear={row['sightline_clear_pct']}%, cc={row['zero_clearcoat_pass']}, col={row['valid_collision_mesh']})")
            print(
                f"[rebuild_all_v7_batch] [{status}] {ship_id:13s} in {elapsed:5.1f}s | "
                f"sightline={row['sightline_clear_pct']:5.1f}% (center={row['sightline_center_clear']}) | "
                f"rooms={row['rooms_count']} lights={row['lights_count']} elev={row['elevators_count']} "
                f"stairs={row['stairs_count']} props={row['prop_and_assembly_total']} | "
                f"glb={row['glb_bytes'] / (1024 * 1024):.1f}MB col={row['collision_glb_bytes'] / 1024:.1f}KB",
                flush=True,
            )
        except Exception as exc:
            elapsed = time.time() - t0
            err_msg = f"{ship_id}: EXCEPTION after {elapsed:.1f}s: {exc}"
            failures.append(err_msg)
            results.append({"ship_id": ship_id, "ok": False, "elapsed_s": round(elapsed, 2), "error": str(exc)})
            print(f"[rebuild_all_v7_batch] [FAIL] {err_msg}", file=sys.stderr, flush=True)

    total_elapsed = round(time.time() - t_batch0, 2)
    summary = {
        "schema_version": "1.0.0",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "all_passed": len(failures) == 0 and len(results) == len(specs),
        "ships_requested": len(specs),
        "ships_passed": sum(1 for r in results if r.get("ok")),
        "total_elapsed_s": total_elapsed,
        "rendered_studio": not args.no_render,
        "samples": args.samples if not args.no_render else 0,
        "ships": results,
        "failures": failures,
    }

    summary_path = Path(args.out_summary)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    print(
        f"\n[rebuild_all_v7_batch] DONE in {total_elapsed:.1f}s | "
        f"passed={summary['ships_passed']}/{summary['ships_requested']} | "
        f"summary={summary_path}",
        flush=True,
    )
    return 0 if summary["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

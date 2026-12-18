#!/usr/bin/env python3
"""Exports ALL 38 Wave 6A Tier-3 upgraded Kharis / Mos Eisley Frontier Shanty, Desert Medina Wall &
Walkable Outpost Interior GLBs on AWS GPU Blender 5.2.1 and validates every exported GLB through
`tier3_qa_gate.py` + strict `<= 3.0%` footprint drift & `z_min` parity checks.

`Tools/blender/export_wave6a_kharis_shanty_frontier.py`

Exports into a temporary staging folder and copies ONLY the upgraded visual `.glb` files into their
canonical `SourceAssets/generated/loc_kit/<kit>/` directories so existing `*_manifest.json` files
and any `_c.glb` walkable collision meshes are never clobbered:
  - `shanty_v3`                     (12/12 parts -> 100% Tier-3)
  - `kharis_wall_gate_kit`          (14/14 parts -> 100% Tier-3)
  - `outpost_interior_frontier_kit` (12/12 parts -> 100% Tier-3)

Usage (offline dry-run without Blender):
  python3 Tools/blender/export_wave6a_kharis_shanty_frontier.py --dry-run

Usage (live AWS GPU Blender 5.2.1):
  python3 Tools/cloud_gpu.py blender Tools/blender/export_wave6a_kharis_shanty_frontier.py \\
    --sync-in SourceAssets/pbr_library/ui_decals \\
    --sync-out SourceAssets/generated/loc_kit/shanty_v3 \\
    --sync-out SourceAssets/generated/loc_kit/kharis_wall_gate_kit \\
    --sync-out SourceAssets/generated/loc_kit/outpost_interior_frontier_kit

Optional flags (pass after `--` under Blender, or directly under python3 `--dry-run`):
  --dry-run                              Offline manifest/contract check without bpy
  --group all|shanty_v3|kharis_wall_gate_kit|outpost_interior_frontier_kit
  --parts <part_id> ...                  Export a specific subset of Wave 6A part IDs
  --qa-json /path/to/wave6a_qa.json      Write full tier3_qa_gate + footprint drift JSON report
  --contact-sheet /path/to/wave6a.jpg    Render 4-view Cycles OptiX QA sheet (<450 KB)
  --max-drift-pct 3.0                    Maximum allowed X/Y/Z footprint drift % (default: 3.0)
  --no-strict-glass                      Disable strict raw *_glass rejection (default: strict)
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

# Canonical Wave 6A Manifest: (kit_dir, part_id, mount_mode, tier_band)
WAVE6A_MANIFEST: tuple[tuple[str, str, str, str], ...] = (
    # shanty_v3 (12/12 parts)
    ("shanty_v3", "sh3_hull_rib_arch_24m", "floating", "hero"),
    ("shanty_v3", "sh3_cantilever_salvage_pad_24m", "floating", "hero"),
    ("shanty_v3", "sh3_windcatcher_adobe_tower_16m", "floating", "hero"),
    ("shanty_v3", "sh3_salvage_derrick_crane_38m", "floating", "hero"),
    ("shanty_v3", "sh3_cliff_terrace_bazaar_16m", "floating", "hero"),
    ("shanty_v3", "sh3_canyon_suspension_bridge_24m", "floating", "hero"),
    ("shanty_v3", "sh3_crashed_nacelle_hab_16m", "floating", "hero"),
    ("shanty_v3", "sh3_cantina_vault_shell_16m", "floating", "hero"),
    ("shanty_v3", "sh3_gantry_repair_arch_16m", "ground", "hero"),
    ("shanty_v3", "sh3_water_cistern_silo_14m", "floating", "hero"),
    ("shanty_v3", "sh3_bazaar_canopy_vault_12m", "floating", "hero"),
    ("shanty_v3", "sh3_cliff_retaining_bastion_16m", "floating", "hero"),
    # kharis_wall_gate_kit (14/14 parts)
    ("kharis_wall_gate_kit", "kwg_curtain_wall_straight_24m", "floating", "hero"),
    ("kharis_wall_gate_kit", "kwg_curtain_wall_damaged_patch_24m", "floating", "hero"),
    ("kharis_wall_gate_kit", "kwg_wall_corner_bastion_16m", "floating", "hero"),
    ("kharis_wall_gate_kit", "kwg_wall_attached_dome_house_16m", "floating", "hero"),
    ("kharis_wall_gate_kit", "kwg_wall_attached_bazaar_stalls_18m", "floating", "hero"),
    ("kharis_wall_gate_kit", "kwg_wall_attached_slum_shanties_16m", "floating", "hero"),
    ("kharis_wall_gate_kit", "kwg_wall_exterior_outbuilding_14m", "floating", "hero"),
    ("kharis_wall_gate_kit", "kwg_gate_grand_caravan_28m", "floating", "hero"),
    ("kharis_wall_gate_kit", "kwg_gate_freight_convoy_26m", "floating", "hero"),
    ("kharis_wall_gate_kit", "kwg_gate_smuggler_postern_14m", "floating", "hero"),
    ("kharis_wall_gate_kit", "kwg_gate_north_ridge_watchgate_20m", "floating", "hero"),
    ("kharis_wall_gate_kit", "kwg_gate_bazaar_arch_22m", "floating", "hero"),
    ("kharis_wall_gate_kit", "kwg_wall_interior_stair_ramp_12m", "floating", "hero"),
    ("kharis_wall_gate_kit", "kwg_outer_dune_glacis_berm_24m", "floating", "hero"),
    # outpost_interior_frontier_kit (12/12 parts)
    ("outpost_interior_frontier_kit", "oif_domed_homestead_living_8m", "floating", "hero"),
    ("outpost_interior_frontier_kit", "oif_domed_sleeping_alcove_6m", "floating", "hero"),
    ("outpost_interior_frontier_kit", "oif_courtyard_arch_passage_6m", "floating", "hero"),
    ("outpost_interior_frontier_kit", "oif_cistern_pump_vault_8m", "floating", "hero"),
    ("outpost_interior_frontier_kit", "oif_cantina_bar_main_12m", "floating", "hero"),
    ("outpost_interior_frontier_kit", "oif_smuggler_vault_room_10m", "floating", "hero"),
    ("outpost_interior_frontier_kit", "oif_salvage_mechanic_bay_12m", "floating", "hero"),
    ("outpost_interior_frontier_kit", "oif_frontier_clinic_bay_8m", "floating", "hero"),
    ("outpost_interior_frontier_kit", "oif_trader_storage_cellar_8m", "floating", "hero"),
    ("outpost_interior_frontier_kit", "oif_interior_adobe_stairs_6m", "floating", "hero"),
    ("outpost_interior_frontier_kit", "oif_waystation_lobby_10m", "floating", "hero"),
    ("outpost_interior_frontier_kit", "oif_frontier_doorway_connector_4m", "floating", "medium"),
)

WAVE6A_PART_IDS: tuple[str, ...] = tuple(row[1] for row in WAVE6A_MANIFEST)

WAVE6A_KIT_DIRS: tuple[str, ...] = (
    "shanty_v3",
    "kharis_wall_gate_kit",
    "outpost_interior_frontier_kit",
)


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    args_src = sys.argv if argv is None else argv
    if "--" in args_src:
        raw = args_src[args_src.index("--") + 1 :]
    elif bpy is not None:
        raw = []
    else:
        raw = args_src[1:]

    parser = argparse.ArgumentParser(
        description="Export & QA-validate Wave 6A Tier-3 Kharis Shanty, Medina Wall & Frontier Outpost Kits."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Offline dry-run: verify manifests, target selection & baseline footprints without Blender.",
    )
    parser.add_argument(
        "--group",
        choices=("all", *WAVE6A_KIT_DIRS),
        default="all",
        help="Kit group to export (default: all).",
    )
    parser.add_argument("--parts", nargs="*", default=None, help="Optional subset of Wave 6A part IDs.")
    parser.add_argument("--qa-json", default=None, help="Optional output path for tier3_qa_gate JSON report.")
    parser.add_argument(
        "--contact-sheet",
        default=None,
        help="Optional output JPEG path for 4-view Cycles OptiX studio contact sheet (<450 KB).",
    )
    parser.add_argument(
        "--max-drift-pct",
        type=float,
        default=3.0,
        help="Max allowed X/Y/Z outer footprint drift %% vs canonical baseline manifest (default: 3.0).",
    )
    parser.add_argument(
        "--no-strict-glass",
        action="store_true",
        help="Disable strict raw *_glass slot rejection (default: strict).",
    )
    return parser.parse_args(raw)


def load_baseline_footprints(project_root: Path = PROJECT) -> dict[str, dict[str, Any]]:
    """Loads baseline size_m, bounds_min, bounds_max & tris from canonical kit manifests."""
    baselines: dict[str, dict[str, Any]] = {}
    for kit_dir in WAVE6A_KIT_DIRS:
        mpath = project_root / "SourceAssets" / "generated" / "loc_kit" / kit_dir / f"{kit_dir}_manifest.json"
        if not mpath.exists():
            continue
        data = json.loads(mpath.read_text(encoding="utf-8"))
        entries = data.get("modules", data.get("parts", []))
        for mod in entries:
            mid = mod.get("id")
            if mid and "size_m" in mod:
                bmin = [float(v) for v in mod.get("bounds_min", [0.0, 0.0, 0.0])]
                bmax = [float(v) for v in mod.get("bounds_max", [0.0, 0.0, 0.0])]
                baselines[mid] = {
                    "kit": kit_dir,
                    "size_m": [float(v) for v in mod["size_m"]],
                    "bounds_min": bmin,
                    "bounds_max": bmax,
                    "baseline_z_min": bmin[2],
                    "baseline_tris": int(mod.get("tris", mod.get("triangles", 0))),
                    "portals": mod.get("portals", []),
                    "internal_walks": mod.get("internal_walks", []),
                }
    return baselines


def check_footprint_drift(
    part_id: str,
    actual_size: list[float] | tuple[float, float, float],
    baselines: dict[str, dict[str, Any]],
    *,
    actual_z_min: float | None = None,
    max_drift_pct: float = 3.0,
    z_min_tol: float = 0.12,
) -> dict[str, Any]:
    """Checks X/Y/Z AABB footprint preservation (<= max_drift_pct) and z_min parity."""
    base = baselines.get(part_id)
    if base is None:
        return {
            "checked": False,
            "passed": True,
            "max_drift_pct": 0.0,
            "axis_drift_pct": {},
            "z_min_ok": True,
        }
    axis_drift: dict[str, float] = {}
    for idx, axis in enumerate(("x", "y", "z")):
        exp = max(1e-4, float(base["size_m"][idx]))
        act = float(actual_size[idx])
        axis_drift[axis] = round(abs(act - exp) / exp * 100.0, 3)
    worst = max(axis_drift.values())

    z_min_ok = True
    z_min_delta = 0.0
    if actual_z_min is not None:
        z_min_delta = round(abs(float(actual_z_min) - float(base["baseline_z_min"])), 4)
        z_min_ok = z_min_delta <= z_min_tol

    return {
        "checked": True,
        "passed": (worst <= max_drift_pct) and z_min_ok,
        "max_drift_pct": worst,
        "axis_drift_pct": axis_drift,
        "baseline_size_m": base["size_m"],
        "actual_size_m": [round(float(v), 4) for v in actual_size],
        "baseline_z_min": base["baseline_z_min"],
        "actual_z_min": actual_z_min,
        "z_min_delta": z_min_delta,
        "z_min_ok": z_min_ok,
    }


def _select_targets(args: argparse.Namespace) -> list[tuple[str, str, str, str]]:
    wanted = set(args.parts) if args.parts else None
    targets = [
        row
        for row in WAVE6A_MANIFEST
        if (args.group == "all" or row[0] == args.group)
        and (wanted is None or row[1] in wanted)
    ]
    if not targets:
        raise ValueError(f"No matching Wave 6A parts for --group={args.group} --parts={args.parts}")
    return targets


def _export_kit_group(kit_dir: str, part_ids: list[str], stage_dir: str) -> dict[str, Any]:
    """Builds and exports `part_ids` for one Wave 6A kit inside Blender into `stage_dir`."""
    if kit_dir == "shanty_v3":
        from loc_kit import shanty_v3_kit as sh3

        mats = sh3.build_sh3_materials("frontier_arid", twilight=False)
        cache, _ = sh3.build_shanty_v3_cache(mats, part_ids=part_ids, export_dir=stage_dir, verbose=True)
        return cache
    if kit_dir == "kharis_wall_gate_kit":
        from loc_kit import kharis_wall_gate_kit as kwg

        mats = kwg.build_kwg_materials(twilight=False)
        cache, _ = kwg.build_kharis_wall_gate_cache(mats, part_ids=part_ids, export_dir=stage_dir, verbose=True)
        return cache
    if kit_dir == "outpost_interior_frontier_kit":
        from loc_kit import outpost_interior_frontier_kit as oif

        mats = oif.build_oif_materials(theme="kharis_adobe")
        cache, _ = oif.build_oif_kit_cache(
            mats, part_ids=part_ids, cutaway_roof=False, theme="kharis_adobe", export_dir=stage_dir, verbose=True
        )
        return cache
    raise ValueError(f"Unknown Wave 6A kit_dir: {kit_dir}")


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    targets = _select_targets(args)
    baselines = load_baseline_footprints(PROJECT)

    if args.dry_run:
        plan_rows: list[dict[str, Any]] = []
        missing_baselines: list[str] = []
        for kit_dir, pid, mount_mode, tier_band in targets:
            dst_glb = PROJECT / "SourceAssets" / "generated" / "loc_kit" / kit_dir / f"{pid}.glb"
            col_glb = PROJECT / "SourceAssets" / "generated" / "loc_kit" / kit_dir / f"{pid}_c.glb"
            base = baselines.get(pid)
            if base is None:
                missing_baselines.append(pid)
            plan_rows.append(
                {
                    "kit": kit_dir,
                    "part_id": pid,
                    "mount_mode": mount_mode,
                    "tier_band": tier_band,
                    "glb": str(dst_glb.relative_to(PROJECT)),
                    "glb_exists": dst_glb.exists(),
                    "collision_glb_preserved": col_glb.exists(),
                    "baseline_size_m": base["size_m"] if base else None,
                    "baseline_z_min": base["baseline_z_min"] if base else None,
                    "baseline_tris": base["baseline_tris"] if base else None,
                }
            )
        payload = {
            "mode": "dry_run",
            "ok": len(missing_baselines) == 0 and len(plan_rows) > 0,
            "total_targets": len(plan_rows),
            "by_kit": {
                k: sum(1 for r in plan_rows if r["kit"] == k)
                for k in WAVE6A_KIT_DIRS
                if any(r["kit"] == k for r in plan_rows)
            },
            "missing_baselines": missing_baselines,
            "targets": plan_rows,
        }
        if args.qa_json:
            qa_path = Path(args.qa_json)
            qa_path.parent.mkdir(parents=True, exist_ok=True)
            qa_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(json.dumps(payload, indent=2), flush=True)
        return 0 if payload["ok"] else 1

    if bpy is None:
        raise RuntimeError(
            "Live export requires Blender 5.2.1 (`bpy`). Use `--dry-run` for offline pure-Python verification."
        )

    from loc_kit import micro_kit as mk

    by_kit: dict[str, list[tuple[str, str, str]]] = {}
    for kit_dir, pid, mount_mode, tier_band in targets:
        by_kit.setdefault(kit_dir, []).append((pid, mount_mode, tier_band))

    exported_records: list[dict[str, Any]] = []
    exported_items: list[tuple[Path, str, str, str]] = []  # (glb_path, kit_dir, mount_mode, tier_band)
    drift_failures: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="wave6a_tier3_kharis_") as tmp_root:
        for kit_dir, kit_rows in by_kit.items():
            bpy.ops.wm.read_factory_settings(use_empty=True)
            part_ids = [r[0] for r in kit_rows]
            meta_lookup = {r[0]: (r[1], r[2]) for r in kit_rows}
            stage_dir = os.path.join(tmp_root, kit_dir)
            cache = _export_kit_group(kit_dir, part_ids, stage_dir)

            dst_dir = PROJECT / "SourceAssets" / "generated" / "loc_kit" / kit_dir
            dst_dir.mkdir(parents=True, exist_ok=True)
            for pid in part_ids:
                src_glb = Path(stage_dir) / f"{pid}.glb"
                dst_glb = dst_dir / f"{pid}.glb"
                shutil.copy2(src_glb, dst_glb)
                mount_mode, tier_band = meta_lookup[pid]
                exported_items.append((dst_glb, kit_dir, mount_mode, tier_band))

                mesh = cache[pid]
                tris = mk._mesh_tri_count(mesh)
                bmin, bmax = mk._mesh_bounds(mesh)
                size_m = [round(bmax[i] - bmin[i], 4) for i in range(3)]
                z_min_v = round(bmin[2], 4)
                drift = check_footprint_drift(
                    pid,
                    size_m,
                    baselines,
                    actual_z_min=z_min_v,
                    max_drift_pct=args.max_drift_pct,
                )
                if not drift["passed"]:
                    drift_failures.append({"part_id": pid, **drift})
                rec = {
                    "kit": kit_dir,
                    "part_id": pid,
                    "glb": str(dst_glb.relative_to(PROJECT)),
                    "bytes": dst_glb.stat().st_size,
                    "tris": tris,
                    "size_m": size_m,
                    "z_min": z_min_v,
                    "footprint_drift": drift,
                }
                exported_records.append(rec)
                print(
                    f"[Wave6AExport] {pid:38s} | {tris:7,d} tris | "
                    f"size={size_m} | z_min={z_min_v:+.3f} | drift={drift['max_drift_pct']:.2f}% | "
                    f"{rec['bytes']:,d} bytes",
                    flush=True,
                )

    # Validate every exported GLB through tier3_qa_gate.py
    qa_results: list[dict[str, Any]] = []
    all_qa_ok = True
    for glb_path, _kit_dir, mount_mode, tier_band in exported_items:
        res = qa.validate_glb(
            glb_path,
            tier=tier_band,
            mount_mode=mount_mode,
            z_tol=0.008,
            bbox_tol=0.03,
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
    overall_ok = bool(qa_summary["ok"]) and len(drift_failures) == 0

    if args.qa_json:
        qa_path = Path(args.qa_json)
        qa_path.parent.mkdir(parents=True, exist_ok=True)
        qa_path.write_text(
            json.dumps(
                {
                    "ok": overall_ok,
                    "exported": exported_records,
                    "qa": qa_summary,
                    "drift_failures": drift_failures,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

    if args.contact_sheet:
        # Select representative hero assets spanning all exported kits (up to 4 for 4x4 <450 KB QA sheet)
        picked: list[Path] = []
        seen_kits: set[str] = set()
        for glb_p, k_dir, _mm, _tb in exported_items:
            if k_dir not in seen_kits:
                picked.append(glb_p)
                seen_kits.add(k_dir)
        for glb_p, _k_dir, _mm, _tb in exported_items:
            if len(picked) >= 4:
                break
            if glb_p not in picked:
                picked.append(glb_p)
        qa.render_contact_sheet(
            picked[:4],
            args.contact_sheet,
            samples=32,
            max_bytes=440_000,
            qa_kwargs={"mount_mode": "floating", "strict_glass": not args.no_strict_glass},
        )

    payload = {
        "mode": "export",
        "ok": overall_ok,
        "total_exported": len(exported_records),
        "qa_passed": qa_summary["passed"],
        "qa_failed": qa_summary["failed"],
        "drift_failures": drift_failures,
        "exported": exported_records,
        "qa_results": qa_summary["results"],
    }
    print(json.dumps(payload, indent=2), flush=True)
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

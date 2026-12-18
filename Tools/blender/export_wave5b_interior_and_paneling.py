#!/usr/bin/env python3
"""Exports the Wave 5B Tier-3 upgraded City Interior Shell Diversity Kits (W1-W3, 12 hero walkable
interiors) and Ship Exterior Paneling Kit (all 24 flush-snap hull tiles) on AWS GPU Blender 5.2.1
and validates every exported GLB with `tier3_qa_gate.py`.

`Tools/blender/export_wave5b_interior_and_paneling.py`

Exports into a temporary staging folder and copies ONLY the upgraded `.glb` files into their exact
canonical `SourceAssets/generated/...` paths so existing full-kit `*_manifest.json` files are never
clobbered:
  - `SourceAssets/generated/loc_kit/city_diversity_interiors_kit/`     (4 W1 walkable interiors)
  - `SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w2/`  (4 W2 walkable interiors)
  - `SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w3/`  (4 W3 walkable interiors)
  - `SourceAssets/generated/ship_kits/exterior_paneling_kit/`          (24 sc_ext_* paneling tiles)

Usage (ALWAYS on AWS GPU Blender 5.2.1):
  python3 Tools/cloud_gpu.py blender Tools/blender/export_wave5b_interior_and_paneling.py \\
    --sync-in SourceAssets/pbr_library/ui_decals \\
    --sync-in SourceAssets/generated/ship_textures \\
    --sync-out SourceAssets/generated/loc_kit/city_diversity_interiors_kit \\
    --sync-out SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w2 \\
    --sync-out SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w3 \\
    --sync-out SourceAssets/generated/ship_kits/exterior_paneling_kit

Optional Blender script flags (passed after `--`):
  --group all|interiors|paneling          Export interiors, paneling, or both (default: all)
  --parts <part_id> ...                   Export a specific subset of Wave 5B part IDs
  --qa-json /path/to/wave5b_qa.json       Write full tier3_qa_gate + footprint drift JSON report
  --contact-sheet /path/to/wave5b.jpg     Render 4-view studio contact sheet (<450 KB)
  --no-strict-glass                       Disable strict raw *_glass rejection (default: strict)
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

HERE = Path(__file__).resolve().parent
LOC_KIT = HERE / "loc_kit"
SHIP_KITS = HERE / "ship_kits"
PROJECT = HERE.parents[1]
for _p in (str(HERE), str(LOC_KIT), str(SHIP_KITS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import tier3_qa_gate as qa  # noqa: E402


# ---------------------------------------------------------------------------
# Wave 5B Canonical Target Manifests (with baseline outer dimensions for <=3% drift check)
# ---------------------------------------------------------------------------
# (kit_key, rel_out_dir, part_id, baseline_size_xyz, world_instances)
WAVE5B_INTERIOR_MANIFEST: tuple[tuple[str, str, str, tuple[float, float, float], int], ...] = (
    # Wave 1 — City Diversity Interiors Kit (4 highest-impact walkable interiors)
    (
        "cdi_w1",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit",
        "cdi_interior_city_cantina_bar_16m",
        (17.22, 18.46, 13.10),
        45,
    ),
    (
        "cdi_w1",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit",
        "cdi_interior_apartment_lobby_stairs_16m",
        (16.87, 16.36, 16.40),
        489,
    ),
    (
        "cdi_w1",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit",
        "cdi_interior_industrial_dive_diner_16m",
        (17.16, 17.66, 9.59),
        240,
    ),
    (
        "cdi_w1",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit",
        "cdi_interior_tech_market_shop_16m",
        (16.87, 16.36, 9.20),
        135,
    ),
    # Wave 2 — City Diversity Interiors Kit W2 (4 highest-impact walkable interiors)
    (
        "cdi_w2",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w2",
        "cdi2_interior_luxury_hotel_lobby_20m",
        (20.87, 21.89, 14.00),
        351,
    ),
    (
        "cdi_w2",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w2",
        "cdi2_interior_ship_parts_garage_20m",
        (20.87, 17.19, 12.59),
        72,
    ),
    (
        "cdi_w2",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w2",
        "cdi2_interior_bounty_armory_guild_16m",
        (16.87, 17.85, 12.00),
        6,
    ),
    (
        "cdi_w2",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w2",
        "cdi2_interior_starport_customs_lounge_24m",
        (24.87, 21.27, 13.38),
        6,
    ),
    # Wave 3 — City Diversity Interiors Kit W3 (4 highest-impact walkable interiors)
    (
        "cdi_w3",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w3",
        "cdi3_interior_walkin_apartment_block_18m",
        (18.81, 18.48, 14.75),
        1164,
    ),
    (
        "cdi_w3",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w3",
        "cdi3_interior_starport_observation_lounge_24m",
        (24.87, 22.21, 16.06),
        972,
    ),
    (
        "cdi_w3",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w3",
        "cdi3_interior_blackmarket_smuggler_den_18m",
        (18.78, 17.43, 15.18),
        471,
    ),
    (
        "cdi_w3",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w3",
        "cdi3_interior_corner_cafe_bakery_16m",
        (16.79, 16.96, 13.79),
        252,
    ),
)

# (kit_key, rel_out_dir, part_id, baseline_size_xyz, group_tag)
WAVE5B_PANELING_MANIFEST: tuple[tuple[str, str, str, tuple[float, float, float], str], ...] = (
    # Group 1: Recessed Mechanical Cutouts & Truss Bays (6)
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_truss_cutout_bay_4m", (4.00, 1.36, 0.33), "1_cutouts"),
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_dorsal_pipe_trench_4m", (4.00, 1.16, 0.29), "1_cutouts"),
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_cooling_slit_trench_4m", (4.00, 0.92, 0.29), "1_cutouts"),
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_armor_notch_rib_3m", (3.00, 1.10, 0.25), "1_cutouts"),
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_service_bay_hatch_2m", (2.00, 1.40, 0.14), "1_cutouts"),
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_ventral_manifold_bay_3m", (3.00, 1.24, 0.26), "1_cutouts"),
    # Group 2: Layered Stepped Armor & Spine Overlays (6)
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_stepped_glacis_plate_4m", (3.99, 2.09, 0.23), "2_armor"),
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_chine_edge_rib_4m", (4.00, 0.83, 0.30), "2_armor"),
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_spine_fairing_ridge_4m", (4.00, 1.19, 0.44), "2_armor"),
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_intake_louver_cheek_3m", (3.00, 1.10, 0.34), "2_armor"),
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_wing_flap_actuator_2m", (2.00, 0.68, 0.33), "2_armor"),
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_hull_bumper_strake_3m", (3.00, 0.62, 0.26), "2_armor"),
    # Group 3: Tactical Micro-Thrusters, Sensors, Aerials & Jewel Slit Lights (12)
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_rcs_quad_cluster_1m", (1.04, 1.04, 0.22), "3_tactical"),
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_rcs_linear_bank_2m", (2.00, 0.64, 0.18), "3_tactical"),
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_comms_needle_array_3m", (3.01, 0.66, 0.52), "3_tactical"),
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_phased_radar_plate_2m", (1.99, 1.29, 0.24), "3_tactical"),
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_optical_sensor_blister_1m", (1.03, 0.87, 0.35), "3_tactical"),
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_slit_nav_light_amber_1m", (1.15, 0.39, 0.15), "3_tactical"),
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_slit_nav_light_red_green_1m", (1.04, 0.49, 0.19), "3_tactical"),
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_dorsal_floodlight_pod_1m", (1.04, 0.72, 0.25), "3_tactical"),
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_chaff_flare_dispenser_1m", (1.04, 0.90, 0.19), "3_tactical"),
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_hardpoint_recess_collar_2m", (2.00, 2.00, 0.29), "3_tactical"),
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_cargo_tie_hoist_lug_1m", (1.00, 0.80, 0.20), "3_tactical"),
    ("ext_panel", "SourceAssets/generated/ship_kits/exterior_paneling_kit", "sc_ext_vent_exhaust_grille_2m", (2.00, 1.16, 0.24), "3_tactical"),
)

WAVE5B_INTERIOR_PART_IDS: tuple[str, ...] = tuple(r[2] for r in WAVE5B_INTERIOR_MANIFEST)
WAVE5B_PANELING_PART_IDS: tuple[str, ...] = tuple(r[2] for r in WAVE5B_PANELING_MANIFEST)
WAVE5B_ALL_PART_IDS: tuple[str, ...] = WAVE5B_INTERIOR_PART_IDS + WAVE5B_PANELING_PART_IDS


def _parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser(
        description="Export & QA-validate Wave 5B Tier-3 City Interior Shells & Ship Exterior Paneling."
    )
    parser.add_argument(
        "--group",
        choices=("all", "interiors", "paneling"),
        default="all",
        help="Export interiors, ship exterior paneling, or both (default: all).",
    )
    parser.add_argument("--parts", nargs="*", default=None, help="Optional subset of Wave 5B part IDs to export.")
    parser.add_argument("--qa-json", default=None, help="Optional output path for tier3_qa_gate JSON report.")
    parser.add_argument("--contact-sheet", default=None, help="Optional output JPEG path for 4-view studio contact sheet.")
    parser.add_argument("--no-strict-glass", action="store_true", help="Disable strict raw *_glass rejection.")
    return parser.parse_args(argv)


def _check_footprint_drift(
    actual_size: tuple[float, float, float],
    baseline_size: tuple[float, float, float],
    max_xy_drift_pct: float = 3.0,
    max_z_drift_pct: float = 6.0,
) -> tuple[bool, dict[str, float]]:
    """Verifies X/Y outer footprint drift <= 3% (and Z <= 6% for low-profile paneling detail)."""
    deltas: dict[str, float] = {}
    ok = True
    for i, ax in enumerate(("x", "y", "z")):
        base_v = max(1e-4, float(baseline_size[i]))
        pct = abs(float(actual_size[i]) - base_v) / base_v * 100.0
        deltas[ax] = round(pct, 2)
        lim = max_xy_drift_pct if ax in ("x", "y") else max_z_drift_pct
        if pct > lim:
            ok = False
    return ok, deltas


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(sys.argv if argv is None else argv)

    import bpy
    from loc_kit import city_diversity_interiors_kit as cdi1
    from loc_kit import city_diversity_interiors_kit_w2 as cdi2
    from loc_kit import city_diversity_interiors_kit_w3 as cdi3
    from loc_kit import micro_kit as mk
    from ship_kits import exterior_paneling_kit as epk
    from ship_kits.ship_geom import export_ship_glb

    wanted = set(args.parts) if args.parts else None
    interior_targets = [
        r for r in WAVE5B_INTERIOR_MANIFEST
        if args.group in ("all", "interiors") and (wanted is None or r[2] in wanted)
    ]
    paneling_targets = [
        r for r in WAVE5B_PANELING_MANIFEST
        if args.group in ("all", "paneling") and (wanted is None or r[2] in wanted)
    ]
    if not interior_targets and not paneling_targets:
        raise ValueError(f"No matching Wave 5B parts for --group={args.group} --parts={args.parts}")

    exported_records: list[dict[str, Any]] = []
    interior_glbs: list[Path] = []
    paneling_glbs: list[Path] = []
    baseline_lookup: dict[str, tuple[float, float, float]] = {
        r[2]: r[3] for r in (*WAVE5B_INTERIOR_MANIFEST, *WAVE5B_PANELING_MANIFEST)
    }

    with tempfile.TemporaryDirectory(prefix="wave5b_tier3_") as tmp_root:
        # 1. Export upgraded City Interior Shells grouped by kit (W1, W2, W3)
        cdi_dispatch = {
            "cdi_w1": (cdi1.build_cdi_materials, cdi1.build_cdi_kit_cache),
            "cdi_w2": (cdi2.build_cdi2_materials, cdi2.build_cdi2_kit_cache),
            "cdi_w3": (cdi3.build_cdi3_materials, cdi3.build_cdi3_kit_cache),
        }
        by_cdi_kit: dict[str, list[tuple[str, str, str, tuple[float, float, float], int]]] = {}
        for row in interior_targets:
            by_cdi_kit.setdefault(row[0], []).append(row)

        for kit_key, rows in by_cdi_kit.items():
            bpy.ops.wm.read_factory_settings(use_empty=True)
            mat_fn, cache_fn = cdi_dispatch[kit_key]
            part_ids = [r[2] for r in rows]
            stage_dir = os.path.join(tmp_root, kit_key)
            mats = mat_fn(twilight=False)
            cache, _man = cache_fn(mats=mats, part_ids=part_ids, export_dir=stage_dir, verbose=True)

            for _kk, rel_out, pid, _base_sz, inst_cnt in rows:
                src_glb = Path(stage_dir) / f"{pid}.glb"
                dst_dir = PROJECT / rel_out
                dst_dir.mkdir(parents=True, exist_ok=True)
                dst_glb = dst_dir / f"{pid}.glb"
                shutil.copy2(src_glb, dst_glb)
                interior_glbs.append(dst_glb)

                mesh = cache[pid]
                tris = mk._mesh_tri_count(mesh)
                bmin, bmax = mk._mesh_bounds(mesh)
                sz = (round(bmax[0] - bmin[0], 4), round(bmax[1] - bmin[1], 4), round(bmax[2] - bmin[2], 4))
                rec = {
                    "category": "city_interior",
                    "kit": kit_key,
                    "part_id": pid,
                    "world_instances": inst_cnt,
                    "glb": str(dst_glb.relative_to(PROJECT)),
                    "bytes": dst_glb.stat().st_size,
                    "tris": tris,
                    "size_m": list(sz),
                    "z_min": round(bmin[2], 4),
                }
                exported_records.append(rec)
                print(
                    f"[Wave5BExport] {pid:48s} | {tris:7,d} tris | size={list(sz)} | z_min={rec['z_min']:+.4f}",
                    flush=True,
                )

        # 2. Export upgraded Ship Exterior Paneling Kit (flush Z_min == 0.000 m, Coat Weight == 0.0)
        if paneling_targets:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            sc_mats = epk.build_sc_exterior_materials()
            cc_audit = epk.audit_materials_zero_clearcoat(sc_mats)
            if not cc_audit["zero_clearcoat_pass"]:
                raise RuntimeError(f"Ship paneling clearcoat audit FAILED: {cc_audit['clearcoat_violations']}")

            stage_dir = Path(tmp_root) / "exterior_paneling_kit"
            stage_dir.mkdir(parents=True, exist_ok=True)

            for _kk, rel_out, pid, _base_sz, grp_tag in paneling_targets:
                obj, _sockets = epk.build_part(pid, mats=sc_mats)
                stats = epk._mesh_stats(obj)
                src_glb = stage_dir / f"{pid}.glb"
                export_ship_glb(obj, str(src_glb))

                dst_dir = PROJECT / rel_out
                dst_dir.mkdir(parents=True, exist_ok=True)
                dst_glb = dst_dir / f"{pid}.glb"
                shutil.copy2(src_glb, dst_glb)
                paneling_glbs.append(dst_glb)

                rec = {
                    "category": "ship_exterior_paneling",
                    "kit": "exterior_paneling_kit",
                    "group": grp_tag,
                    "part_id": pid,
                    "glb": str(dst_glb.relative_to(PROJECT)),
                    "bytes": dst_glb.stat().st_size,
                    "tris": stats["tris"],
                    "size_m": stats["bbox_size"],
                    "z_min": stats["bbox_min"][2],
                }
                exported_records.append(rec)
                print(
                    f"[Wave5BExport] {pid:48s} | {stats['tris']:7,d} tris | size={stats['bbox_size']} | z_min={rec['z_min']:+.4f}",
                    flush=True,
                )
                mesh_ref = obj.data
                bpy.data.objects.remove(obj, do_unlink=True)
                bpy.data.meshes.remove(mesh_ref)

    # 3. Validate every exported GLB through tier3_qa_gate.py + Wave 5B footprint & skirt checks
    qa_results: list[dict[str, Any]] = []
    all_ok = True

    if interior_glbs:
        int_qa = qa.validate_glbs(
            interior_glbs,
            tier="hero",
            min_tris=35_000,
            mount_mode="floating",  # Walkable floor at Z=0, foundation skirt at Z=-4.0 m checked explicitly below
            min_materials=3,
            strict_glass=not args.no_strict_glass,
        )
        for r in int_qa["results"]:
            pid = r["part_id"]
            # Verify -4.0 m terrain-embedding foundation skirt + <= 3% outer X/Y/Z footprint drift
            skirt_ok = abs(float(r["z_min"]) - (-4.0)) <= 0.15
            fp_ok, fp_deltas = _check_footprint_drift(tuple(r["size_zup"]), baseline_lookup[pid], 3.0, 3.0)
            r["checks"]["foundation_skirt_z_minus_4m"] = skirt_ok
            r["checks"]["footprint_drift_le_3pct"] = fp_ok
            r["footprint_delta_pct"] = fp_deltas
            if not skirt_ok:
                r["errors"].append(f"foundation_skirt: z_min={r['z_min']:+.4f} m expected -4.000 ±0.15 m")
            if not fp_ok:
                r["errors"].append(f"footprint_drift: deltas={fp_deltas}% exceed 3.0% limit")
            r["passed"] = bool(r["passed"]) and skirt_ok and fp_ok
            if not r["passed"]:
                all_ok = False
            qa_results.append(r)

    if paneling_glbs:
        pan_qa = qa.validate_glbs(
            paneling_glbs,
            tier="small",
            min_tris=15_000,
            mount_mode="ground",
            z_tol=0.008,
            min_materials=3,
            strict_glass=not args.no_strict_glass,
        )
        for r in pan_qa["results"]:
            pid = r["part_id"]
            fp_ok, fp_deltas = _check_footprint_drift(tuple(r["size_zup"]), baseline_lookup[pid], 3.0, 12.0)
            r["checks"]["footprint_drift_xy_le_3pct"] = fp_ok
            r["footprint_delta_pct"] = fp_deltas
            if not fp_ok:
                r["errors"].append(f"footprint_drift: deltas={fp_deltas}% exceed X/Y 3.0% limit")
            r["passed"] = bool(r["passed"]) and fp_ok
            if not r["passed"]:
                all_ok = False
            qa_results.append(r)

    passed_n = sum(1 for r in qa_results if r["passed"])
    qa_summary = {
        "ok": all_ok and len(qa_results) > 0,
        "total": len(qa_results),
        "passed": passed_n,
        "failed": len(qa_results) - passed_n,
        "results": qa_results,
    }

    if args.qa_json:
        qa_path = Path(args.qa_json)
        qa_path.parent.mkdir(parents=True, exist_ok=True)
        qa_path.write_text(json.dumps({"exported": exported_records, "qa": qa_summary}, indent=2), encoding="utf-8")

    if args.contact_sheet:
        sheet_glbs = (paneling_glbs[:2] + interior_glbs[:2])[:4] or (interior_glbs + paneling_glbs)[:4]
        qa.render_contact_sheet(
            sheet_glbs,
            args.contact_sheet,
            samples=32,
            qa_kwargs={"strict_glass": not args.no_strict_glass, "mount_mode": "floating"},
        )

    payload = {
        "ok": bool(qa_summary["ok"]),
        "total_exported": len(exported_records),
        "interiors_exported": len(interior_glbs),
        "paneling_exported": len(paneling_glbs),
        "qa_passed": qa_summary["passed"],
        "qa_failed": qa_summary["failed"],
        "exported": exported_records,
        "qa_results": qa_summary["results"],
    }
    print(json.dumps(payload, indent=2), flush=True)
    return 0 if qa_summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Exports the Wave 6C Tier-3 upgraded Remaining 24 Walkable City Interior Shell Buildings
(`city_diversity_interiors_kit`, `_w2`, `_w3` — 8 per kit), completing 36/36 (100% Tier-3!) across
all City Diversity & Walkable Interior Kits on AWS GPU Blender 5.2.1.

`Tools/blender/export_wave6c_all_city_interiors.py`

Exports into a temporary staging folder and copies ONLY the 24 upgraded visual `.glb` files plus
their 24 paired walkable `_c.glb` collision meshes into their exact canonical
`SourceAssets/generated/loc_kit/...` directories so existing full-kit `*_manifest.json` files are
never clobbered:
  - `SourceAssets/generated/loc_kit/city_diversity_interiors_kit/`     (8 W1 buildings -> 12/12 Tier-3)
  - `SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w2/`  (8 W2 buildings -> 12/12 Tier-3)
  - `SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w3/`  (8 W3 buildings -> 12/12 Tier-3)

Usage (ALWAYS on AWS GPU Blender 5.2.1):
  python3 Tools/cloud_gpu.py blender Tools/blender/export_wave6c_all_city_interiors.py \\
    --sync-in SourceAssets/pbr_library/ui_decals \\
    --sync-out SourceAssets/generated/loc_kit/city_diversity_interiors_kit \\
    --sync-out SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w2 \\
    --sync-out SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w3

Optional Blender script flags (passed after `--`):
  --kit all|cdi_w1|cdi_w2|cdi_w3                   Filter by kit (default: all)
  --tier all|working_class|mid_tier|upscale        Filter by socioeconomic wealth tier (default: all)
  --parts <part_id> ...                            Export a specific subset of Wave 6C part IDs
  --qa-json /path/to/wave6c_qa.json                Write full tier3_qa_gate + footprint drift JSON report
  --contact-sheet /path/to/wave6c.jpg              Render 4-view studio contact sheet (<450 KB)
  --max-drift-pct 3.0                              Max allowed X/Y/Z outer footprint drift % (default: 3.0)
  --no-colliders                                   Skip generating paired walkable `_c.glb` collision meshes
  --no-strict-glass                                Disable strict raw *_glass rejection (default: strict)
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

HERE = Path(__file__).resolve().parent
LOC_KIT = HERE / "loc_kit"
PROJECT = HERE.parents[1]
for _p in (str(HERE), str(LOC_KIT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import tier3_qa_gate as qa  # noqa: E402


# ---------------------------------------------------------------------------
# Wave 6C Canonical Target Manifest (Exact Remaining 24/36 Walkable City Buildings)
# ---------------------------------------------------------------------------
# (kit_key, rel_out_dir, part_id, wealth_tier, baseline_size_xyz, expected_z_min)
WAVE6C_CITY_INTERIORS_MANIFEST: tuple[
    tuple[str, str, str, str, tuple[float, float, float], float], ...
] = (
    # --- Wave 1: city_diversity_interiors_kit (8 remaining -> 12/12 Tier-3) ---
    (
        "cdi_w1",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit",
        "cdi_stepped_terrace_apartments_32m",
        "upscale",
        (32.886, 28.156, 48.450),
        -4.00,
    ),
    (
        "cdi_w1",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit",
        "cdi_cylindrical_atrium_tower_32m",
        "upscale",
        (31.558, 32.919, 60.080),
        -4.00,
    ),
    (
        "cdi_w1",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit",
        "cdi_brutalist_concrete_tenement_32m",
        "working_class",
        (34.118, 24.670, 39.693),
        -4.00,
    ),
    (
        "cdi_w1",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit",
        "cdi_diagrid_corporate_midrise_32m",
        "mid_tier",
        (32.873, 28.873, 54.096),
        -4.00,
    ),
    (
        "cdi_w1",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit",
        "cdi_sawtooth_workshop_lofts_32m",
        "working_class",
        (32.928, 27.307, 23.920),
        -4.00,
    ),
    (
        "cdi_w1",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit",
        "cdi_civic_library_pavilion_32m",
        "mid_tier",
        (33.080, 28.873, 26.050),
        -4.00,
    ),
    (
        "cdi_w1",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit",
        "cdi_interior_medbay_clinic_16m",
        "mid_tier",
        (16.873, 18.416, 9.200),
        -4.00,
    ),
    (
        "cdi_w1",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit",
        "cdi_interior_transit_skybridge_hall_24m",
        "mid_tier",
        (24.873, 17.116, 14.560),
        -4.00,
    ),
    # --- Wave 2: city_diversity_interiors_kit_w2 (8 remaining -> 12/12 Tier-3) ---
    (
        "cdi_w2",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w2",
        "cdi2_civic_courthouse_hall_36m",
        "upscale",
        (38.466, 31.439, 40.694),
        -4.00,
    ),
    (
        "cdi_w2",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w2",
        "cdi2_botanical_greenhouse_tower_32m",
        "upscale",
        (32.873, 28.873, 56.182),
        -4.00,
    ),
    (
        "cdi_w2",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w2",
        "cdi2_modular_container_flats_32m",
        "working_class",
        (34.460, 23.417, 35.492),
        -4.00,
    ),
    (
        "cdi_w2",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w2",
        "cdi2_cantilever_research_lab_32m",
        "mid_tier",
        (33.461, 28.873, 54.560),
        -4.00,
    ),
    (
        "cdi_w2",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w2",
        "cdi2_artdeco_residential_crescent_32m",
        "upscale",
        (32.873, 25.736, 45.010),
        -4.00,
    ),
    (
        "cdi_w2",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w2",
        "cdi2_weathered_foundry_brewery_32m",
        "working_class",
        (34.040, 28.741, 32.657),
        -4.00,
    ),
    (
        "cdi_w2",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w2",
        "cdi2_interior_covered_market_bazaar_24m",
        "working_class",
        (24.873, 20.981, 14.860),
        -4.00,
    ),
    (
        "cdi_w2",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w2",
        "cdi2_interior_underground_tram_station_24m",
        "mid_tier",
        (24.720, 21.495, 13.362),
        -7.36,
    ),
    # --- Wave 3: city_diversity_interiors_kit_w3 (8 remaining -> 12/12 Tier-3) ---
    (
        "cdi_w3",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w3",
        "cdi3_hillside_terrace_townhomes_24m",
        "mid_tier",
        (24.969, 19.285, 22.352),
        -4.00,
    ),
    (
        "cdi_w3",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w3",
        "cdi3_underworld_noodle_alley_block_24m",
        "working_class",
        (24.873, 20.873, 30.944),
        -4.00,
    ),
    (
        "cdi_w3",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w3",
        "cdi3_skybridge_arcade_galleria_28m",
        "mid_tier",
        (28.969, 20.969, 23.970),
        -4.00,
    ),
    (
        "cdi_w3",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w3",
        "cdi3_high_society_embassy_pavilion_32m",
        "upscale",
        (33.066, 27.066, 29.440),
        -4.00,
    ),
    (
        "cdi_w3",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w3",
        "cdi3_elevated_tram_maglev_transfer_hub_32m",
        "mid_tier",
        (32.969, 20.969, 20.118),
        -4.00,
    ),
    (
        "cdi_w3",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w3",
        "cdi3_harbor_maritime_guildhouse_28m",
        "working_class",
        (29.066, 22.933, 26.346),
        -4.00,
    ),
    (
        "cdi_w3",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w3",
        "cdi3_interior_concord_security_precinct_20m",
        "mid_tier",
        (20.815, 20.487, 17.966),
        -4.00,
    ),
    (
        "cdi_w3",
        "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w3",
        "cdi3_interior_civic_data_archive_library_22m",
        "upscale",
        (22.873, 20.696, 17.222),
        -4.00,
    ),
)

WAVE6C_PART_IDS: tuple[str, ...] = tuple(r[2] for r in WAVE6C_CITY_INTERIORS_MANIFEST)

WAVE6C_WEALTH_TIERS: dict[str, str] = {r[2]: r[3] for r in WAVE6C_CITY_INTERIORS_MANIFEST}


def _parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser(
        description="Export & QA-validate Wave 6C Tier-3 Remaining 24 Walkable City Interior Buildings (+ _c.glb)."
    )
    parser.add_argument(
        "--kit",
        choices=("all", "cdi_w1", "cdi_w2", "cdi_w3"),
        default="all",
        help="Filter buildings by CDI kit wave (default: all).",
    )
    parser.add_argument(
        "--tier",
        choices=("all", "working_class", "mid_tier", "upscale"),
        default="all",
        help="Filter buildings by socioeconomic wealth tier (default: all).",
    )
    parser.add_argument("--parts", nargs="*", default=None, help="Optional subset of Wave 6C part IDs to export.")
    parser.add_argument("--qa-json", default=None, help="Optional output path for tier3_qa_gate + drift JSON report.")
    parser.add_argument("--contact-sheet", default=None, help="Optional output JPEG path for 4-view studio contact sheet (<450 KB).")
    parser.add_argument("--max-drift-pct", type=float, default=3.0, help="Max allowed X/Y/Z outer footprint drift %% (default: 3.0).")
    parser.add_argument("--no-colliders", action="store_true", help="Skip generating paired walkable `_c.glb` collision meshes.")
    parser.add_argument("--no-strict-glass", action="store_true", help="Disable strict raw *_glass rejection.")
    return parser.parse_args(argv)


def _check_footprint_drift(
    actual_size: tuple[float, float, float],
    baseline_size: tuple[float, float, float],
    max_drift_pct: float = 3.0,
) -> tuple[bool, dict[str, float]]:
    """Verifies X/Y/Z outer bounding-box footprint parity <= max_drift_pct (default 3.0%)."""
    deltas: dict[str, float] = {}
    ok = True
    for i, ax in enumerate(("x", "y", "z")):
        base_v = max(1e-4, float(baseline_size[i]))
        pct = abs(float(actual_size[i]) - base_v) / base_v * 100.0
        deltas[ax] = round(pct, 3)
        if pct > max_drift_pct:
            ok = False
    return ok, deltas


def _export_walkable_collider_glb(src_mesh: Any, out_glb_path: str, *, weld_dist: float = 0.015) -> int:
    """Builds and exports a lightweight, 100% open-doorway walkable `_c.glb` collision mesh.

    NEVER uses convex hulls (which would seal open doorways, alleys, lobbies, and stairwells).
    Instead copies exact structural triangles, welds micro-bevel vertices, applies gentle 5-deg
    planar decimation, and exports with a single clean collision material at scale=(1,1,1).
    """
    import bmesh
    import bpy
    from loc_kit.geom import export_glb

    col_mesh = src_mesh.copy()
    col_mesh.name = f"{src_mesh.name}_c"
    col_mesh.materials.clear()

    bm = bmesh.new()
    bm.from_mesh(col_mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld_dist)
    bmesh.ops.dissolve_limit(
        bm,
        angle_limit=math.radians(5.0),
        use_dissolve_boundaries=False,
        verts=bm.verts,
        edges=bm.edges,
    )
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(col_mesh)
    bm.free()

    col_obj = bpy.data.objects.new(col_mesh.name, col_mesh)
    col_obj.scale = (1.0, 1.0, 1.0)
    bpy.context.scene.collection.objects.link(col_obj)
    export_glb(col_obj, out_glb_path)
    col_mesh.calc_loop_triangles()
    tri_count = len(col_mesh.loop_triangles)
    bpy.data.objects.remove(col_obj, do_unlink=True)
    bpy.data.meshes.remove(col_mesh)
    return tri_count


def _select_contact_sheet_samples(exported_glbs: list[Path]) -> list[Path]:
    """Picks up to 4 representative GLBs spanning working_class, mid_tier, and upscale wealth tiers."""
    by_tier: dict[str, list[Path]] = {"working_class": [], "mid_tier": [], "upscale": []}
    for p in exported_glbs:
        tier = WAVE6C_WEALTH_TIERS.get(p.stem, "mid_tier")
        by_tier.setdefault(tier, []).append(p)
    picked: list[Path] = []
    for t in ("working_class", "mid_tier", "upscale", "working_class"):
        pool = by_tier.get(t, [])
        for cand in pool:
            if cand not in picked:
                picked.append(cand)
                break
        if len(picked) >= 4:
            break
    for p in exported_glbs:
        if len(picked) >= 4:
            break
        if p not in picked:
            picked.append(p)
    return picked[:4]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(sys.argv if argv is None else argv)

    import bpy
    from loc_kit import city_diversity_interiors_kit as cdi1
    from loc_kit import city_diversity_interiors_kit_w2 as cdi2
    from loc_kit import city_diversity_interiors_kit_w3 as cdi3
    from loc_kit import micro_kit as mk

    wanted = set(args.parts) if args.parts else None
    targets = [
        r for r in WAVE6C_CITY_INTERIORS_MANIFEST
        if (args.kit == "all" or r[0] == args.kit)
        and (args.tier == "all" or r[3] == args.tier)
        and (wanted is None or r[2] in wanted)
    ]
    if not targets:
        raise ValueError(f"No matching Wave 6C parts for --kit={args.kit} --tier={args.tier} --parts={args.parts}")

    exported_records: list[dict[str, Any]] = []
    visual_glbs: list[Path] = []
    collider_glbs: list[Path] = []
    baseline_lookup: dict[str, tuple[tuple[float, float, float], float, str]] = {
        r[2]: (r[4], r[5], r[3]) for r in WAVE6C_CITY_INTERIORS_MANIFEST
    }

    with tempfile.TemporaryDirectory(prefix="wave6c_tier3_city_interiors_") as tmp_root:
        cdi_dispatch = {
            "cdi_w1": (cdi1.build_cdi_materials, cdi1.build_cdi_kit_cache),
            "cdi_w2": (cdi2.build_cdi2_materials, cdi2.build_cdi2_kit_cache),
            "cdi_w3": (cdi3.build_cdi3_materials, cdi3.build_cdi3_kit_cache),
        }
        by_kit: dict[str, list[tuple[str, str, str, str, tuple[float, float, float], float]]] = {}
        for row in targets:
            by_kit.setdefault(row[0], []).append(row)

        for kit_key, rows in by_kit.items():
            bpy.ops.wm.read_factory_settings(use_empty=True)
            mat_fn, cache_fn = cdi_dispatch[kit_key]
            part_ids = [r[2] for r in rows]
            stage_dir = os.path.join(tmp_root, kit_key)
            mats = mat_fn(twilight=False)
            cache, _man = cache_fn(mats=mats, part_ids=part_ids, export_dir=stage_dir, verbose=True)

            for _kk, rel_out, pid, wealth_tier, _base_sz, _exp_zmin in rows:
                src_glb = Path(stage_dir) / f"{pid}.glb"
                dst_dir = PROJECT / rel_out
                dst_dir.mkdir(parents=True, exist_ok=True)
                dst_glb = dst_dir / f"{pid}.glb"
                shutil.copy2(src_glb, dst_glb)
                visual_glbs.append(dst_glb)

                mesh = cache[pid]
                tris = mk._mesh_tri_count(mesh)
                bmin, bmax = mk._mesh_bounds(mesh)
                sz = (round(bmax[0] - bmin[0], 4), round(bmax[1] - bmin[1], 4), round(bmax[2] - bmin[2], 4))

                col_rel = None
                col_tris = 0
                if not args.no_colliders:
                    src_col = Path(stage_dir) / f"{pid}_c.glb"
                    col_tris = _export_walkable_collider_glb(mesh, str(src_col))
                    dst_col = dst_dir / f"{pid}_c.glb"
                    shutil.copy2(src_col, dst_col)
                    collider_glbs.append(dst_col)
                    col_rel = str(dst_col.relative_to(PROJECT))

                rec = {
                    "kit": kit_key,
                    "part_id": pid,
                    "wealth_tier": wealth_tier,
                    "glb": str(dst_glb.relative_to(PROJECT)),
                    "collider_glb": col_rel,
                    "bytes": dst_glb.stat().st_size,
                    "tris": tris,
                    "collider_tris": col_tris,
                    "size_m": list(sz),
                    "z_min": round(bmin[2], 4),
                    "scale": [1.0, 1.0, 1.0],
                }
                exported_records.append(rec)
                print(
                    f"[Wave6CExport] {pid:46s} | {wealth_tier:13s} | {tris:7,d} tris | "
                    f"col={col_tris:6,d} | size={list(sz)} | z_min={rec['z_min']:+.3f}",
                    flush=True,
                )

    # Validate every exported visual GLB through tier3_qa_gate + <=3% footprint drift + foundation skirt checks
    qa_summary = qa.validate_glbs(
        visual_glbs,
        tier="hero",
        min_tris=35_000,
        mount_mode="floating",  # Walkable ground floor at Z=0.0, terrain foundation skirt checked explicitly below
        min_materials=3,
        strict_glass=not args.no_strict_glass,
    )

    all_ok = True
    for r in qa_summary["results"]:
        pid = r["part_id"]
        base_sz, exp_zmin, wealth_tier = baseline_lookup[pid]
        skirt_ok = abs(float(r["z_min"]) - exp_zmin) <= 0.20
        fp_ok, fp_deltas = _check_footprint_drift(tuple(r["size_zup"]), base_sz, max_drift_pct=args.max_drift_pct)
        r["wealth_tier"] = wealth_tier
        r["checks"]["foundation_skirt_parity"] = skirt_ok
        r["checks"]["footprint_drift_le_3pct"] = fp_ok
        r["footprint_delta_pct"] = fp_deltas
        if not skirt_ok:
            r["errors"].append(f"foundation_skirt: z_min={r['z_min']:+.4f} m expected {exp_zmin:+.2f} ±0.20 m")
        if not fp_ok:
            r["errors"].append(f"footprint_drift: deltas={fp_deltas}% exceed {args.max_drift_pct}% limit")
        r["passed"] = bool(r["passed"]) and skirt_ok and fp_ok
        if not r["passed"]:
            all_ok = False

    passed_n = sum(1 for r in qa_summary["results"] if r["passed"])
    qa_summary["ok"] = all_ok and len(qa_summary["results"]) > 0
    qa_summary["passed"] = passed_n
    qa_summary["failed"] = len(qa_summary["results"]) - passed_n

    if args.qa_json:
        qa_path = Path(args.qa_json)
        qa_path.parent.mkdir(parents=True, exist_ok=True)
        qa_path.write_text(json.dumps({"exported": exported_records, "qa": qa_summary}, indent=2), encoding="utf-8")

    if args.contact_sheet:
        sheet_glbs = _select_contact_sheet_samples(visual_glbs)
        qa.render_contact_sheet(
            sheet_glbs,
            args.contact_sheet,
            samples=32,
            qa_kwargs={"strict_glass": not args.no_strict_glass, "mount_mode": "floating"},
        )

    payload = {
        "ok": bool(qa_summary["ok"]),
        "total_exported": len(exported_records),
        "colliders_exported": len(collider_glbs),
        "qa_passed": qa_summary["passed"],
        "qa_failed": qa_summary["failed"],
        "exported": exported_records,
        "qa_results": qa_summary["results"],
    }
    print(json.dumps(payload, indent=2), flush=True)
    return 0 if qa_summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

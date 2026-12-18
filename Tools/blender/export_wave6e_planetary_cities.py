#!/usr/bin/env python3
"""Exports ALL 55 Wave 6E Tier-3 upgraded Planetary Capital City Skyline & Street-Level Kit GLBs
on AWS GPU Blender 5.2.1 and validates every exported GLB through `tier3_qa_gate.py` + strict
`<= 3.0%` outer footprint drift & `z_min` parity checks.

`Tools/blender/export_wave6e_planetary_cities.py`

Exports into a temporary staging folder and copies ONLY the upgraded visual `.glb` files into their
canonical `SourceAssets/generated/loc_kit/<kit>/` directories so existing `*_manifest.json` files
and any existing `_c.glb` walkable collision meshes are never clobbered:
  - `megacity_v6`              (13/13 parts -> 100% Tier-3)
  - `megacity_industrial_v1`   (10/10 parts -> 100% Tier-3)
  - `vesper_glacier_city_kit`  (16/16 parts -> 100% Tier-3)
  - `cinder_foundry_city_kit`  (16/16 parts -> 100% Tier-3)

For walkable navigable interiors (`indc_brutalist_transit_hall_interior_44m`), also preserves/generates
a triangle-preserving non-convex `_c.glb` walkable collision mesh (NEVER convex hulls!).

Usage (offline dry-run without Blender):
  python3 Tools/blender/export_wave6e_planetary_cities.py --dry-run

Usage (live AWS GPU Blender 5.2.1):
  python3 Tools/cloud_gpu.py blender Tools/blender/export_wave6e_planetary_cities.py \\
    --sync-in SourceAssets/pbr_library \\
    --sync-out SourceAssets/generated/loc_kit/megacity_v6 \\
    --sync-out SourceAssets/generated/loc_kit/megacity_industrial_v1 \\
    --sync-out SourceAssets/generated/loc_kit/vesper_glacier_city_kit \\
    --sync-out SourceAssets/generated/loc_kit/cinder_foundry_city_kit

Optional flags (pass after `--` under Blender, or directly under python3 `--dry-run`):
  --dry-run                              Offline manifest/contract check without bpy
  --kit all|megacity_v6|megacity_industrial_v1|vesper_glacier_city_kit|cinder_foundry_city_kit
  --parts <part_id> ...                  Export a specific subset of Wave 6E part IDs
  --qa-json /path/to/wave6e_qa.json      Write full tier3_qa_gate + footprint drift JSON report
  --contact-sheet /path/to/wave6e.jpg    Render 4-view Cycles OptiX QA sheet (<450 KB)
  --max-drift-pct 3.0                    Maximum allowed X/Y/Z footprint drift % (default: 3.0)
  --no-colliders                         Skip generating `_c.glb` walkable collision meshes
  --no-strict-glass                      Disable strict raw *_glass rejection (default: strict)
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

# Canonical Wave 6E Manifest: (kit_dir, part_id, mount_mode, tier_band)
WAVE6E_MANIFEST: tuple[tuple[str, str, str, str], ...] = (
    # megacity_v6 (13/13 parts — Port Meridian Stratified City Skyline & Street Fabric)
    ("megacity_v6", "mc6_aspire_loop_arch_420m", "floating", "hero"),
    ("megacity_v6", "mc6_airfoil_blade_310m", "floating", "hero"),
    ("megacity_v6", "mc6_corporate_ziggurat_440m", "floating", "hero"),
    ("megacity_v6", "mc6_bevel_hood_monolith_130m", "floating", "hero"),
    ("megacity_v6", "mc6_cornice_pilaster_tower_175m", "floating", "hero"),
    ("megacity_v6", "mc6_cornice_pilaster_slim_145m", "floating", "hero"),
    ("megacity_v6", "mc6_hooded_slate_slab_155m", "floating", "hero"),
    ("megacity_v6", "mc6_double_wide_civic_plaza_hall_72m", "floating", "hero"),
    ("megacity_v6", "mc6_curved_louver_wing_92m", "floating", "hero"),
    ("megacity_v6", "mc6_arcology_biodome_96m", "floating", "hero"),
    ("megacity_v6", "mc6_unified_skyport_apron_180m", "floating", "hero"),
    ("megacity_v6", "mc6_elevated_maglev_viaduct_64m", "floating", "hero"),
    ("megacity_v6", "mc6_harbor_seawall_quay_64m", "floating", "hero"),
    # megacity_industrial_v1 (10/10 parts — Corporate Foundry Heavy Industrial Metropolis)
    ("megacity_industrial_v1", "indc_cbd_megapyramid_460m", "floating", "hero"),
    ("megacity_industrial_v1", "indc_split_foundry_tower_310m", "floating", "hero"),
    ("megacity_industrial_v1", "indc_exhaust_spire_tower_240m", "floating", "hero"),
    ("megacity_industrial_v1", "indc_battered_wing_monolith_150m", "floating", "hero"),
    ("megacity_industrial_v1", "indc_double_wide_customs_hall_80m", "floating", "hero"),
    ("megacity_industrial_v1", "indc_stepped_workers_block_96m", "floating", "hero"),
    ("megacity_industrial_v1", "indc_heavy_transit_viaduct_64m", "floating", "hero"),
    ("megacity_industrial_v1", "indc_unified_spaceport_trench_180m", "floating", "hero"),
    ("megacity_industrial_v1", "indc_perimeter_blast_seawall_64m", "floating", "hero"),
    ("megacity_industrial_v1", "indc_brutalist_transit_hall_interior_44m", "floating", "hero"),
    # vesper_glacier_city_kit (16/16 parts — Vesper Frostveil Arctic Ice-World Capital)
    ("vesper_glacier_city_kit", "vf_aurora_observatory_spire", "floating", "hero"),
    ("vesper_glacier_city_kit", "vf_heated_geodesic_dome", "floating", "hero"),
    ("vesper_glacier_city_kit", "vf_citadel_council_hall", "floating", "hero"),
    ("vesper_glacier_city_kit", "vf_thermal_core_tower", "floating", "hero"),
    ("vesper_glacier_city_kit", "vf_alpine_terrace_hab", "floating", "hero"),
    ("vesper_glacier_city_kit", "vf_arcade_market_hall", "floating", "hero"),
    ("vesper_glacier_city_kit", "vf_cryo_research_lab", "floating", "hero"),
    ("vesper_glacier_city_kit", "vf_starport_control_tower", "floating", "hero"),
    ("vesper_glacier_city_kit", "vf_geothermal_turbine_hall", "floating", "hero"),
    ("vesper_glacier_city_kit", "vf_frost_shanty_crag_hab", "floating", "hero"),
    ("vesper_glacier_city_kit", "vf_icebreaker_prow_wall", "floating", "hero"),
    ("vesper_glacier_city_kit", "vf_thermal_canopy_arch", "floating", "hero"),
    ("vesper_glacier_city_kit", "vf_geothermal_conduit", "floating", "medium"),
    ("vesper_glacier_city_kit", "vf_geothermal_vent_stack", "floating", "hero"),
    ("vesper_glacier_city_kit", "vf_funicular_lift_tower", "floating", "hero"),
    ("vesper_glacier_city_kit", "vf_icebreaker_dock_quay", "floating", "hero"),
    # cinder_foundry_city_kit (16/16 parts — Cinder Obsidian Forge Volcanic Industrial Capital)
    ("cinder_foundry_city_kit", "cf_obsidian_command_spire", "floating", "hero"),
    ("cinder_foundry_city_kit", "cf_slag_crucible_bastion", "floating", "hero"),
    ("cinder_foundry_city_kit", "cf_command_council_citadel", "floating", "hero"),
    ("cinder_foundry_city_kit", "cf_geothermal_core_tower", "floating", "hero"),
    ("cinder_foundry_city_kit", "cf_foundry_bazaar_hall", "floating", "hero"),
    ("cinder_foundry_city_kit", "cf_basalt_terrace_hab", "floating", "hero"),
    ("cinder_foundry_city_kit", "cf_metallurgy_assay_lab", "floating", "hero"),
    ("cinder_foundry_city_kit", "cf_ore_launch_atc_tower", "floating", "hero"),
    ("cinder_foundry_city_kit", "cf_smelter_foundry_hall", "floating", "hero"),
    ("cinder_foundry_city_kit", "cf_soot_warren_shanty", "floating", "hero"),
    ("cinder_foundry_city_kit", "cf_lava_baffle_bridge", "floating", "hero"),
    ("cinder_foundry_city_kit", "cf_heat_radiator_fin_tower", "floating", "hero"),
    ("cinder_foundry_city_kit", "cf_ash_shield_gallery", "floating", "hero"),
    ("cinder_foundry_city_kit", "cf_heavy_foundry_hoist_tower", "floating", "hero"),
    ("cinder_foundry_city_kit", "cf_basalt_heat_wall", "floating", "hero"),
    ("cinder_foundry_city_kit", "cf_ore_pipeline_conduit", "floating", "medium"),
)

WAVE6E_PART_IDS: tuple[str, ...] = tuple(row[1] for row in WAVE6E_MANIFEST)

WAVE6E_KIT_DIRS: tuple[str, ...] = (
    "megacity_v6",
    "megacity_industrial_v1",
    "vesper_glacier_city_kit",
    "cinder_foundry_city_kit",
)

# Navigable interiors that require a triangle-preserving non-convex `_c.glb` walkable collider
WALKABLE_INTERIOR_IDS: frozenset[str] = frozenset({
    "indc_brutalist_transit_hall_interior_44m",
})


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    args_src = sys.argv if argv is None else argv
    if "--" in args_src:
        raw = args_src[args_src.index("--") + 1 :]
    elif bpy is not None:
        raw = []
    else:
        raw = args_src[1:]

    parser = argparse.ArgumentParser(
        description="Export & QA-validate Wave 6E Tier-3 Planetary Capital City Kits (55 parts)."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Offline dry-run: verify manifests, target selection & baseline footprints without Blender.",
    )
    parser.add_argument(
        "--kit",
        choices=("all", *WAVE6E_KIT_DIRS),
        default="all",
        help="City kit to export (default: all).",
    )
    parser.add_argument("--parts", nargs="*", default=None, help="Optional subset of Wave 6E part IDs.")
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
        "--no-colliders",
        action="store_true",
        help="Skip generating `_c.glb` walkable collision meshes for navigable interiors.",
    )
    parser.add_argument(
        "--no-strict-glass",
        action="store_true",
        help="Disable strict raw *_glass slot rejection (default: strict).",
    )
    return parser.parse_args(raw)


def load_baseline_footprints(project_root: Path = PROJECT) -> dict[str, dict[str, Any]]:
    """Loads baseline size_m, bounds_min, bounds_max & tris from canonical manifests,
    falling back to declared `VF_PART_SPECS` / `CF_PART_SPECS` when a kit manifest is not yet on disk."""
    baselines: dict[str, dict[str, Any]] = {}
    for kit_dir in WAVE6E_KIT_DIRS:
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
                    "source": "manifest",
                    "size_m": [float(v) for v in mod["size_m"]],
                    "bounds_min": bmin,
                    "bounds_max": bmax,
                    "baseline_z_min": bmin[2],
                    "baseline_tris": int(mod.get("tris", mod.get("triangles", 0))),
                    "is_building": bool(mod.get("is_building", False)),
                }

    # Pure-Python spec fallback for kits whose manifest hasn't been exported to disk yet (e.g. cinder_foundry_city_kit)
    for kit_dir, mod_name, attr_name in (
        ("vesper_glacier_city_kit", "vesper_glacier_city_kit", "VF_PART_SPECS"),
        ("cinder_foundry_city_kit", "cinder_foundry_city_kit", "CF_PART_SPECS"),
    ):
        try:
            kit_mod = __import__(mod_name)
            specs = getattr(kit_mod, attr_name, [])
        except Exception:
            specs = []
        for spec in specs:
            pid = spec.get("id")
            if not pid or pid in baselines:
                continue
            bmin = [float(v) for v in spec.get("bounds_min", [0.0, 0.0, 0.0])]
            bmax = [float(v) for v in spec.get("bounds_max", [0.0, 0.0, 0.0])]
            baselines[pid] = {
                "kit": kit_dir,
                "source": "declared_spec",
                "size_m": [round(bmax[i] - bmin[i], 3) for i in range(3)],
                "bounds_min": bmin,
                "bounds_max": bmax,
                "baseline_z_min": bmin[2],
                "baseline_tris": 0,
                "is_building": bool(spec.get("is_building", False)),
            }

    return baselines


def check_footprint_drift(
    part_id: str,
    actual_size: list[float] | tuple[float, float, float],
    baselines: dict[str, dict[str, Any]],
    *,
    actual_z_min: float | None = None,
    max_drift_pct: float = 3.0,
    z_min_tol: float = 0.25,
) -> dict[str, Any]:
    """Checks X/Y/Z AABB footprint preservation (<= max_drift_pct) and foundation z_min parity."""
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
        for row in WAVE6E_MANIFEST
        if (args.kit == "all" or row[0] == args.kit)
        and (wanted is None or row[1] in wanted)
    ]
    if not targets:
        raise ValueError(f"No matching Wave 6E parts for --kit={args.kit} --parts={args.parts}")
    return targets


def _export_walkable_collider_glb(src_mesh: Any, out_glb_path: str, *, weld_dist: float = 0.015) -> int:
    """Exports a lightweight, 100% open-doorway walkable `_c.glb` collision mesh.

    NEVER uses convex hulls (which would seal open blast portals, stairs, mezzanines & halls).
    Copies structural triangles, welds micro-bevel vertices, applies gentle 5-deg planar
    decimation, and exports with a single clean collision material at scale=(1,1,1).
    """
    import bmesh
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

    col_mat = bpy.data.materials.get("Wave6E_Collider")
    if col_mat is None:
        col_mat = bpy.data.materials.new(name="Wave6E_Collider")
        col_mat.use_nodes = True
    col_mesh.materials.append(col_mat)
    col_mesh.calc_loop_triangles()
    tri_count = len(col_mesh.loop_triangles)

    obj = bpy.data.objects.new(col_mesh.name, col_mesh)
    bpy.context.scene.collection.objects.link(obj)
    export_glb(obj, out_glb_path)
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(col_mesh)
    return tri_count


def _export_kit_group(kit_dir: str, part_ids: list[str], stage_dir: str) -> dict[str, Any]:
    """Builds and exports `part_ids` for one Wave 6E city kit inside Blender into `stage_dir`."""
    if kit_dir == "megacity_v6":
        from loc_kit import megacity_v6_kit as mc6

        cache, _mats, _manifest = mc6.build_mc6_kit_cache(
            theme="alpine_day", export_dir=stage_dir, module_ids=part_ids, verbose=True
        )
        return cache
    if kit_dir == "megacity_industrial_v1":
        from loc_kit import megacity_industrial_v1_kit as indc

        cache, _mats, _manifest = indc.build_indc_kit_cache(
            theme="smog_dusk", export_dir=stage_dir, module_ids=part_ids, verbose=True
        )
        return cache
    if kit_dir == "vesper_glacier_city_kit":
        from loc_kit import vesper_glacier_city_kit as vf

        mats = vf.build_vf_materials(dusk=False)
        cache, _manifest = vf.build_vesper_glacier_cache(
            mats, export_dir=stage_dir, part_ids=part_ids, dusk=False, verbose=True
        )
        return cache
    if kit_dir == "cinder_foundry_city_kit":
        from loc_kit import cinder_foundry_city_kit as cf

        mats = cf.build_cf_materials(twilight=False)
        cache, _manifest = cf.build_cinder_foundry_cache(
            mats, export_dir=stage_dir, part_ids=part_ids, twilight=False, verbose=True
        )
        return cache
    raise ValueError(f"Unknown Wave 6E kit_dir: {kit_dir}")


def _mesh_tri_count(mesh: Any) -> int:
    mesh.calc_loop_triangles()
    return len(mesh.loop_triangles)


def _mesh_bounds(mesh: Any) -> tuple[list[float], list[float]]:
    if not mesh.vertices:
        return [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    return [min(xs), min(ys), min(zs)], [max(xs), max(ys), max(zs)]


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
                    "walkable_collider_target": pid in WALKABLE_INTERIOR_IDS,
                    "collision_glb_preserved": col_glb.exists(),
                    "baseline_source": base["source"] if base else None,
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
                for k in WAVE6E_KIT_DIRS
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

    by_kit: dict[str, list[tuple[str, str, str]]] = {}
    for kit_dir, pid, mount_mode, tier_band in targets:
        by_kit.setdefault(kit_dir, []).append((pid, mount_mode, tier_band))

    exported_records: list[dict[str, Any]] = []
    exported_items: list[tuple[Path, str, str, str]] = []
    drift_failures: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="wave6e_tier3_cities_") as tmp_root:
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
                col_tris = None
                if (not args.no_colliders) and (pid in WALKABLE_INTERIOR_IDS):
                    col_dst = dst_dir / f"{pid}_c.glb"
                    col_tris = _export_walkable_collider_glb(mesh, str(col_dst))

                tris = _mesh_tri_count(mesh)
                bmin, bmax = _mesh_bounds(mesh)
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
                    "collider_tris": col_tris,
                    "size_m": size_m,
                    "z_min": z_min_v,
                    "footprint_drift": drift,
                }
                exported_records.append(rec)
                print(
                    f"[Wave6EExport] {pid:42s} | {tris:7,d} tris | "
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
        # Select 1 representative hero asset from each of the 4 Wave 6E city kits (<450 KB 4-view sheet)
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

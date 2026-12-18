#!/usr/bin/env python3
"""Single-Pass AWS Blender 5.2 GPU Articulation & Shared Doors Batch Runner + Verifier.

`Tools/blender/ships_v7/build_v7_articulation_batch.py`

Runs shared Nanite bulkhead door generation (`build_v7_shared_doors.py`) AND any subset
(or all 8) of the V7 hero ship builders with `split_parts=True` inside ONE single headless
Blender 5.2 GPU startup — eliminating up to 8x Blender cold-start & shader-compile overhead
while cleanly resetting the scene (`read_factory_settings(use_empty=True)` + orphan purge +
`gc.collect()`) between every asset.

After every ship build (and offline via `--verify-reports`), this driver enforces:
  1. **Strict Zero-Triangle-Loss Conservation**:
       `static_hull_triangles + articulated_parts_triangles == combined_triangles`
       `sum(part_triangles.values()) == articulated_parts_triangles`
       `triangle_conservation_pass == True` and every expected part bucket > 0 tris.
  2. **Strict `100.0%` Cockpit Sightline Invariant** (`clear_pct >= 100.0` & `center_cone_clear == True`).
  3. **Zero-Clearcoat & Stripped Collision Integrity** (`zero_clearcoat_pass == True`,
     `valid_collision_mesh == True`, Schema v2 `articulation_schema_version == 2`, plus
     on-disk verification of `{ship}.glb`, `{ship}_c.glb`, `parts/*.glb`, and `parts/*_c.glb`).
  4. **Shared Doors Budget Verification**: all 6 manufacturer bulkhead door leaves `< 4,000`
     tris, zero clearcoat, 100% MI-mapped.
  5. Writes consolidated summary JSON to
     `SourceAssets/generated/ships_v7/v7_articulation_batch_report.json` and prints the exact
     ready-to-run `Tools/cloud_ue.py script Tools/unreal/import_v7_articulated_ships.py` command.

Usage (offline CPU dry-run — ZERO Blender / AWS needed):
    python3 Tools/blender/ships_v7/build_v7_articulation_batch.py --dry-run --shared-doors --ships wyvern_v7,halcyon_v7
    python3 Tools/blender/ships_v7/build_v7_articulation_batch.py --dry-run --all-ships
    python3 Tools/blender/ships_v7/build_v7_articulation_batch.py --verify-reports --shared-doors --ships wyvern_v7,halcyon_v7

Usage (AWS NVIDIA L4 GPU via `Tools/cloud_gpu.py` — NEVER local Mac Blender):
    python3 Tools/cloud_gpu.py blender Tools/blender/ships_v7/build_v7_articulation_batch.py \\
      --sync-in SourceAssets/generated/ship_textures \\
      --sync-out SourceAssets/generated/ships_v7 \\
      --sync-out Content/Ships/V7 -- --shared-doors --ships wyvern_v7,halcyon_v7

    python3 Tools/cloud_gpu.py blender Tools/blender/ships_v7/build_v7_articulation_batch.py \\
      --sync-in SourceAssets/generated/ship_textures \\
      --sync-out SourceAssets/generated/ships_v7 \\
      --sync-out Content/Ships/V7 -- --shared-doors --all-ships
"""

from __future__ import annotations

import argparse
import gc
import importlib
import json
import os
import re
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_THIS_DIR = Path(__file__).resolve().parent
_BLENDER_DIR = _THIS_DIR.parent
_TOOLS_DIR = _BLENDER_DIR.parent
_PROJECT_ROOT = _TOOLS_DIR.parent
if str(_BLENDER_DIR) not in sys.path:
    sys.path.insert(0, str(_BLENDER_DIR))

try:
    import bpy  # type: ignore[import-not-found]

    _HAS_BLENDER = True
except ImportError:
    bpy = None  # type: ignore[assignment]
    _HAS_BLENDER = False

from ships_v7 import build_v7_shared_doors as shared_doors_mod  # noqa: E402
from ships_v7 import rebuild_all_v7_batch as fleet_batch_mod  # noqa: E402
from ships_v7 import v7_articulation as v7_art  # noqa: E402
from ships_v7 import v7_turret_splitter as turrets_mod  # noqa: E402


SHIPS_V7_ROOT = _PROJECT_ROOT / "SourceAssets" / "generated" / "ships_v7"
SHARED_DOORS_DIR = SHIPS_V7_ROOT / "shared_doors"
TURRETS_DIR = SHIPS_V7_ROOT / "turrets"
CONTENT_SHIPS_V7_DIR = _PROJECT_ROOT / "Content" / "Ships" / "V7"
DEFAULT_BATCH_REPORT_PATH = SHIPS_V7_ROOT / "v7_articulation_batch_report.json"

V7_FLEET_SPECS: tuple[dict[str, str], ...] = fleet_batch_mod.V7_FLEET_SPECS
V7_SPECS_BY_ID: dict[str, dict[str, str]] = {s["ship_id"]: s for s in V7_FLEET_SPECS}
CANONICAL_SHIP_IDS: tuple[str, ...] = tuple(s["ship_id"] for s in V7_FLEET_SPECS)

MIN_STATIC_HULL_GLB_BYTES = 50_000
MIN_COLLISION_GLB_BYTES = 2_000
MIN_PART_GLB_BYTES = 512
MIN_PART_COLLIDER_GLB_BYTES = 256


# ---------------------------------------------------------------------------
# Ship Selection & Follow-Up Command Helpers
# ---------------------------------------------------------------------------

def resolve_ship_selection(
    *,
    ships_arg: list[str] | None,
    all_ships: bool,
    shared_doors: bool,
) -> tuple[bool, list[dict[str, str]]]:
    """Resolves `(run_shared_doors, selected_ship_specs)` from CLI flags cleanly.

    Rules:
      - If neither `--shared-doors`, `--ships`, nor `--all-ships` is passed, defaults to
        running BOTH `--shared-doors` AND `--all-ships`.
      - If `--all-ships` is set, selects all 8 V7 hero ships (and runs shared doors iff `--shared-doors`).
      - If `--ships ...` is set, selects those exact V7 ships (and runs shared doors iff `--shared-doors`).
      - If ONLY `--shared-doors` is set, selects 0 ships and runs shared doors only.
    """
    if not shared_doors and not all_ships and not ships_arg:
        return True, list(V7_FLEET_SPECS)

    if all_ships:
        return bool(shared_doors), list(V7_FLEET_SPECS)

    if ships_arg:
        return bool(shared_doors), fleet_batch_mod._parse_ship_filter(ships_arg)

    return True, []


def build_cloud_ue_followup_command(
    *,
    include_shared_doors: bool,
    ship_ids: list[str],
    include_turrets: bool | None = None,
) -> str:
    """Builds the exact ready-to-run `Tools/cloud_ue.py script` UE 5.8 import command."""
    sync_ins: list[str] = []
    pull_contents: list[str] = []
    env_prefix_parts: list[str] = []

    do_turrets = (
        any(len(turrets_mod.get_turret_specs_for_ship(sid)) > 0 for sid in ship_ids)
        if include_turrets is None
        else bool(include_turrets)
    )

    if include_shared_doors:
        sync_ins.append("SourceAssets/generated/ships_v7/shared_doors")
        pull_contents.append("Content/Art/Ships/V7/SharedDoors")

    all_8 = set(ship_ids) == set(CANONICAL_SHIP_IDS) and len(ship_ids) == len(CANONICAL_SHIP_IDS)
    if all_8:
        sync_ins = ["SourceAssets/generated/ships_v7"]
        pull_contents = ["Content/Art/Ships/V7"]
        if not include_shared_doors:
            env_prefix_parts.append(f"SPACEGAME_V7_SHIPS={','.join(ship_ids)}")
        if not do_turrets:
            env_prefix_parts.append("SPACEGAME_SKIP_TURRETS=1")
    elif ship_ids:
        for sid in ship_ids:
            # Sync the full per-ship folder (`<ship>_hull_static.glb`, `<ship>_glass.glb`, `_c.glb`, `parts/`)
            sync_ins.append(f"SourceAssets/generated/ships_v7/{sid}")
            plan = v7_art.get_v7_articulation_plan(sid)
            ship_ue_rel = v7_art.ship_root_ue_dir(sid, plan["ue_dir"]).replace("/Game/", "Content/", 1)
            pull_contents.append(ship_ue_rel)
        if do_turrets:
            sync_ins.append("SourceAssets/generated/ships_v7/turrets")
        else:
            env_prefix_parts.append("SPACEGAME_SKIP_TURRETS=1")
        env_prefix_parts.append(f"SPACEGAME_V7_SHIPS={','.join(ship_ids)}")
    elif do_turrets and not include_shared_doors:
        sync_ins.append("SourceAssets/generated/ships_v7/turrets")
        pull_contents.append("Content/Art/Ships/V7")
        env_prefix_parts.append("SPACEGAME_TURRETS_ONLY=1")
    elif include_shared_doors:
        if do_turrets:
            sync_ins.append("SourceAssets/generated/ships_v7/turrets")
            pull_contents.append("Content/Art/Ships/V7")
        else:
            env_prefix_parts.append("SPACEGAME_SHARED_DOORS_ONLY=1")

    sync_flags = " ".join(f"--sync-in {p}" for p in dict.fromkeys(sync_ins))
    pull_flags = " ".join(f"--pull-content {p}" for p in dict.fromkeys(pull_contents))

    if all_8 and include_shared_doors and do_turrets:
        script_hint = "--all"
    elif do_turrets and not ship_ids and not include_shared_doors:
        script_hint = "--turrets-only"
    elif include_shared_doors and not ship_ids and not do_turrets:
        script_hint = "--shared-doors-only"
    elif include_shared_doors and ship_ids:
        script_hint = f"--ships {','.join(ship_ids)} --include-shared-doors"
        if not do_turrets:
            script_hint += " --skip-turrets"
    else:
        script_hint = f"--ships {','.join(ship_ids)}"
        if not do_turrets:
            script_hint += " --skip-turrets"

    cmd_core = (
        f"python3 Tools/cloud_ue.py script Tools/unreal/import_v7_articulated_ships.py "
        f"{sync_flags} {pull_flags}"
    ).strip()
    if env_prefix_parts:
        cmd_core = f"{' '.join(env_prefix_parts)} {cmd_core}"

    return f"{cmd_core}  # UE importer flags equivalent: {script_hint}"


# ---------------------------------------------------------------------------
# Strict Zero-Triangle-Loss, 100.0% Sightline & Schema v2 Verification Guards
# ---------------------------------------------------------------------------

def verify_zero_triangle_loss(
    ship_id: str,
    report: dict[str, Any],
    *,
    expected_part_names: set[str] | None = None,
) -> dict[str, Any]:
    """Strict pure-Python verifier for Zero-Triangle-Loss Conservation on a split V7 report."""
    errors: list[str] = []
    ae = report.get("articulation_export")
    if not isinstance(ae, dict):
        return {
            "ok": False,
            "ship_id": ship_id,
            "static_hull_triangles": 0,
            "articulated_parts_triangles": 0,
            "combined_triangles": 0,
            "part_count": 0,
            "errors": [f"{ship_id}: missing articulation_export block (was split_parts=True enabled?)"],
        }

    flag = bool(ae.get("triangle_conservation_pass", False))
    static_tris = int(ae.get("static_hull_triangles", 0) or 0)
    glass_tris = int(ae.get("hull_glass_triangles", 0) or 0)
    parts_tris = int(ae.get("articulated_parts_triangles", 0) or 0)
    combined_tris = int(ae.get("combined_triangles", 0) or 0)
    part_tris_map = ae.get("part_triangles")
    if not isinstance(part_tris_map, dict):
        part_tris_map = {}
        errors.append(f"{ship_id}: articulation_export.part_triangles missing or not a dict")

    if not flag:
        errors.append(f"{ship_id}: triangle_conservation_pass is False")
    if static_tris <= 0:
        errors.append(f"{ship_id}: static_hull_triangles must be > 0, got {static_tris}")
    if glass_tris < 0:
        errors.append(f"{ship_id}: hull_glass_triangles must be >= 0, got {glass_tris}")
    if parts_tris <= 0:
        errors.append(f"{ship_id}: articulated_parts_triangles must be > 0, got {parts_tris}")
    if combined_tris <= 0:
        errors.append(f"{ship_id}: combined_triangles must be > 0, got {combined_tris}")

    if static_tris + glass_tris + parts_tris != combined_tris:
        errors.append(
            f"{ship_id}: triangle loss detected: static({static_tris}) + glass({glass_tris}) + parts({parts_tris}) "
            f"= {static_tris + glass_tris + parts_tris} != combined({combined_tris})"
        )

    sum_part_buckets = 0
    zero_parts: list[str] = []
    for pname, pval in part_tris_map.items():
        pt = int(pval or 0)
        if pt <= 0:
            zero_parts.append(pname)
        sum_part_buckets += pt
    if zero_parts:
        errors.append(f"{ship_id}: part bucket(s) with <= 0 triangles: {sorted(zero_parts)}")
    if sum_part_buckets != parts_tris:
        errors.append(
            f"{ship_id}: sum(part_triangles)={sum_part_buckets} != articulated_parts_triangles={parts_tris}"
        )

    if expected_part_names is not None:
        actual_names = set(part_tris_map.keys())
        missing_parts = sorted(expected_part_names - actual_names)
        extra_parts = sorted(actual_names - expected_part_names)
        if missing_parts:
            errors.append(f"{ship_id}: missing articulated part buckets: {missing_parts}")
        if extra_parts:
            errors.append(f"{ship_id}: unexpected extra part buckets: {extra_parts}")

    # Cross-check against top-level report triangles when present
    top_tris = int(
        report.get("triangles")
        or report.get("total_triangles")
        or (report.get("mesh_stats") or {}).get("triangles")
        or 0
    )
    if top_tris > 0 and top_tris != combined_tris:
        errors.append(
            f"{ship_id}: report top-level triangles ({top_tris}) != combined_triangles ({combined_tris})"
        )

    return {
        "ok": len(errors) == 0,
        "ship_id": ship_id,
        "static_hull_triangles": static_tris,
        "hull_glass_triangles": glass_tris,
        "articulated_parts_triangles": parts_tris,
        "combined_triangles": combined_tris,
        "part_count": len(part_tris_map),
        "errors": errors,
    }


def verify_cockpit_sightline_100pct(ship_id: str, report: dict[str, Any]) -> dict[str, Any]:
    """Enforces the strict 100.0% cockpit sightline & center-cone clarity invariant."""
    sa = report.get("cockpit_sightline_audit") or report.get("sightline_audit") or {}
    raw_clear = sa.get("clear_pct", sa.get("unobstructed_pct", 0.0))
    clear_pct = round(float(raw_clear), 2) if raw_clear is not None else 0.0
    center_clear = bool(sa.get("center_cone_clear", sa.get("pass_100pct_clear", False)))

    errors: list[str] = []
    if clear_pct < 100.0:
        errors.append(f"{ship_id}: cockpit sightline regressed to {clear_pct:.2f}% (strict 100.0% required)")
    if not center_clear:
        errors.append(f"{ship_id}: cockpit center_cone_clear is False")
    return {
        "ok": len(errors) == 0,
        "clear_pct": clear_pct,
        "center_cone_clear": center_clear,
        "errors": errors,
    }


def verify_ship_articulation_report(
    ship_id: str,
    report: dict[str, Any],
    out_dir: Path,
    *,
    check_files_on_disk: bool = True,
) -> dict[str, Any]:
    """Full post-build / `--verify-reports` invariant audit for a single split V7 ship."""
    plan = v7_art.get_v7_articulation_plan(ship_id)
    expected_part_names = {p.name for p in plan["parts"]}

    errors: list[str] = []
    tri_audit = verify_zero_triangle_loss(ship_id, report, expected_part_names=expected_part_names)
    errors.extend(tri_audit["errors"])

    sight_audit = verify_cockpit_sightline_100pct(ship_id, report)
    errors.extend(sight_audit["errors"])

    schema_ver = int(report.get("articulation_schema_version", 0) or 0)
    if schema_ver != v7_art.ARTICULATION_SCHEMA_VERSION:
        errors.append(
            f"{ship_id}: articulation_schema_version={schema_ver}, expected {v7_art.ARTICULATION_SCHEMA_VERSION}"
        )

    cc = report.get("clearcoat_audit") or {}
    zero_cc = bool(cc.get("zero_clearcoat_pass", False))
    if not zero_cc:
        errors.append(f"{ship_id}: clearcoat_audit.zero_clearcoat_pass is False")

    col_info = report.get("collision_glb") or {}
    valid_col = bool(col_info.get("valid_collision_mesh", False))
    if not valid_col:
        errors.append(f"{ship_id}: collision_glb.valid_collision_mesh is False")

    art_parts = report.get("articulated_parts") or []
    report_parts = report.get("parts") or []
    dup_glass_in_parts = [
        p for p in report_parts
        if isinstance(p, dict)
        and (
            p.get("name") == v7_art.STATIC_GLASS_PART_NAME
            or (
                str(p.get("drive", "")) == "static"
                and "/Parts/SM_" in str(p.get("ue_static_mesh", ""))
                and str(p.get("ue_static_mesh", "")).endswith("_glass")
            )
        )
    ]
    if dup_glass_in_parts:
        errors.append(
            f"{ship_id}: static hull glass must NOT be duplicated inside report['parts'] "
            f"(use top-level <ship>_glass.glb -> SM_<ship>_glass)"
        )
    if len(art_parts) != len(plan["parts"]):
        errors.append(
            f"{ship_id}: articulated_parts count={len(art_parts)}, expected {len(plan['parts'])}"
        )

    # Verify every split turret carries non-empty canonical UE paths when turrets exist on this ship
    rep_turrets = report.get("turrets") or []
    if plan["turrets"] and rep_turrets:
        for rt in rep_turrets:
            if not isinstance(rt, dict):
                continue
            bm = str(rt.get("base_mesh", "") or "")
            gm = str(rt.get("guns_mesh", "") or "")
            if not bm.startswith("/Game/Art/Ships/V7/") or not gm.startswith("/Game/Art/Ships/V7/"):
                errors.append(
                    f"{ship_id}: turret {rt.get('name')!r} missing canonical base_mesh/guns_mesh "
                    f"(got base_mesh={bm!r}, guns_mesh={gm!r})"
                )

    parts_present = 0
    colliders_present = 0
    expected_colliders = sum(1 for p in plan["parts"] if p.collider_glb)
    glb_bytes = 0
    col_bytes = 0
    glass_glb_bytes = 0
    ae_block = report.get("articulation_export") or {}
    static_hull_glb_name = str(ae_block.get("static_hull_glb") or f"{ship_id}{v7_art.STATIC_HULL_GLB_SUFFIX}")
    hull_glass_glb_name = ae_block.get("hull_glass_glb")

    if check_files_on_disk:
        split_hull_glb = out_dir / static_hull_glb_name
        mono_hull_glb = out_dir / f"{ship_id}.glb"
        hull_glb = split_hull_glb if (split_hull_glb.is_file() or "static_hull_glb" in ae_block) else mono_hull_glb
        col_glb = out_dir / f"{ship_id}_c.glb"
        glb_bytes = hull_glb.stat().st_size if hull_glb.is_file() else 0
        col_bytes = col_glb.stat().st_size if col_glb.is_file() else 0
        if glb_bytes < MIN_STATIC_HULL_GLB_BYTES:
            errors.append(f"{ship_id}: static hull GLB ({hull_glb.name}) missing or too small ({glb_bytes} bytes)")
        if col_bytes < MIN_COLLISION_GLB_BYTES:
            errors.append(f"{ship_id}: stripped collision _c.glb missing or too small ({col_bytes} bytes)")

        if hull_glass_glb_name:
            glass_glb = out_dir / str(hull_glass_glb_name)
            glass_glb_bytes = glass_glb.stat().st_size if glass_glb.is_file() else 0
            if glass_glb_bytes < MIN_PART_GLB_BYTES:
                errors.append(f"{ship_id}: static hull glass GLB ({hull_glass_glb_name}) missing or too small ({glass_glb_bytes} bytes)")

        for spec in plan["parts"]:
            p_glb = out_dir / spec.glb_relpath
            if p_glb.is_file() and p_glb.stat().st_size >= MIN_PART_GLB_BYTES:
                parts_present += 1
            else:
                errors.append(f"{ship_id}: missing/empty split part GLB {spec.glb_relpath}")
            if spec.collider_glb:
                pc_glb = out_dir / spec.collider_glb
                if pc_glb.is_file() and pc_glb.stat().st_size >= MIN_PART_COLLIDER_GLB_BYTES:
                    colliders_present += 1
                else:
                    errors.append(f"{ship_id}: missing/empty part collider GLB {spec.collider_glb}")

    return {
        "ship_id": ship_id,
        "ok": len(errors) == 0,
        "articulation_schema_version": schema_ver,
        "sightline_clear_pct": sight_audit["clear_pct"],
        "sightline_center_clear": sight_audit["center_cone_clear"],
        "zero_clearcoat_pass": zero_cc,
        "valid_collision_mesh": valid_col,
        "static_hull_glb": static_hull_glb_name,
        "hull_glass_glb": hull_glass_glb_name,
        "static_hull_triangles": tri_audit["static_hull_triangles"],
        "hull_glass_triangles": tri_audit["hull_glass_triangles"],
        "articulated_parts_triangles": tri_audit["articulated_parts_triangles"],
        "combined_triangles": tri_audit["combined_triangles"],
        "triangle_conservation_pass": tri_audit["ok"],
        "expected_parts": len(plan["parts"]),
        "exported_parts": len(art_parts),
        "expected_colliders": expected_colliders,
        "parts_glbs_verified": parts_present,
        "collider_glbs_verified": colliders_present,
        "glb_bytes": glb_bytes,
        "hull_glass_glb_bytes": glass_glb_bytes,
        "collision_glb_bytes": col_bytes,
        "errors": errors,
    }


def verify_shared_doors_export(
    manifest: dict[str, Any],
    out_dir: Path = SHARED_DOORS_DIR,
    *,
    check_files_on_disk: bool = True,
) -> dict[str, Any]:
    """Verifies the 6 generated shared manufacturer Nanite bulkhead door leaf GLBs."""
    errors: list[str] = []
    doors = manifest.get("doors") or []
    expected_ids = {s["door_id"] for s in shared_doors_mod.V7_SHARED_DOOR_SPECS}
    actual_ids = {d.get("door_id") for d in doors if isinstance(d, dict)}

    if len(doors) != 6 or actual_ids != expected_ids:
        errors.append(f"shared_doors: expected exact 6 leaves {sorted(expected_ids)}, got {sorted(actual_ids)}")
    if not manifest.get("all_under_budget", False):
        errors.append("shared_doors: manifest all_under_budget is False")

    glbs_verified = 0
    for d in doors:
        did = str(d.get("door_id", ""))
        tris = int(d.get("triangles", 0) or 0)
        max_tris = int(d.get("max_tris", shared_doors_mod.MAX_LEAF_TRIS))
        if tris <= 0 or tris >= max_tris:
            errors.append(f"shared_doors:{did}: triangles={tris} violates budget (1..{max_tris - 1})")
        if not d.get("zero_clearcoat_pass", False):
            errors.append(f"shared_doors:{did}: zero_clearcoat_pass is False")
        if check_files_on_disk:
            glb_name = str(d.get("glb") or f"v7_door_{did}.glb")
            glb_path = out_dir / glb_name
            if glb_path.is_file() and glb_path.stat().st_size >= MIN_PART_GLB_BYTES:
                glbs_verified += 1
            else:
                errors.append(f"shared_doors:{did}: missing/empty GLB {glb_path}")

    return {
        "ok": len(errors) == 0,
        "door_count": len(doors),
        "glbs_verified": glbs_verified,
        "all_under_budget": bool(manifest.get("all_under_budget", False)),
        "errors": errors,
    }


def verify_turrets_export(
    manifest: dict[str, Any],
    turrets_dir: Path = TURRETS_DIR,
    *,
    ship_ids: list[str] | None = None,
    check_files_on_disk: bool = True,
) -> dict[str, Any]:
    """Verifies split V7 turret assemblies exported by `v7_turret_splitter.py`."""
    errors: list[str] = []
    assemblies = manifest.get("assemblies") or []
    scope_set = set(ship_ids) if ship_ids else set(CANONICAL_SHIP_IDS)
    expected_asms = [
        a for a in turrets_mod.get_unique_turret_mesh_assemblies()
        if a["ship_id"] in scope_set
    ]
    expected_groups = {a["mesh_group"] for a in expected_asms}
    actual_by_group = {
        str(a.get("mesh_group", "")): a
        for a in assemblies
        if isinstance(a, dict) and a.get("mesh_group")
    }

    missing_groups = sorted(expected_groups - set(actual_by_group.keys()))
    if missing_groups:
        errors.append(f"turrets: missing unique turret mesh assemblies: {missing_groups}")

    glbs_verified = 0
    for exp in expected_asms:
        mg = exp["mesh_group"]
        row = actual_by_group.get(mg)
        if row is None:
            continue
        max_tris = turrets_mod.MAX_TURRET_TRIS_BY_CLASS.get(exp["caliber_class"], 24000)
        b_tris = int(row.get("base_tris", 0) or 0)
        g_tris = int(row.get("guns_tris", 0) or 0)
        if b_tris <= 0 or b_tris > max_tris:
            errors.append(f"turrets:{mg}: base_tris={b_tris} violates budget (1..{max_tris})")
        if g_tris <= 0 or g_tris > max_tris:
            errors.append(f"turrets:{mg}: guns_tris={g_tris} violates budget (1..{max_tris})")
        if not row.get("zero_clearcoat_pass", False):
            errors.append(f"turrets:{mg}: zero_clearcoat_pass is False")
        if check_files_on_disk:
            for rel_key, fallback_rel in (
                ("base_glb_rel", exp["base_glb_rel"]),
                ("guns_glb_rel", exp["guns_glb_rel"]),
            ):
                glb_path = turrets_dir / str(row.get(rel_key) or fallback_rel)
                if glb_path.is_file() and glb_path.stat().st_size >= MIN_PART_GLB_BYTES:
                    glbs_verified += 1
                else:
                    errors.append(f"turrets:{mg}: missing/empty GLB {glb_path}")

    return {
        "ok": len(errors) == 0,
        "expected_assemblies": len(expected_asms),
        "exported_assemblies": len([g for g in expected_groups if g in actual_by_group]),
        "expected_glbs": len(expected_asms) * 2,
        "glbs_verified": glbs_verified,
        "errors": errors,
    }


def _audit_builder_source_offline(spec: dict[str, str]) -> dict[str, Any]:
    """Inspects one V7 ship builder module & its articulation plan offline (no Blender)."""
    ship_id = spec["ship_id"]
    mod = importlib.import_module(spec["module"])
    out_dir = Path(getattr(mod, spec["out_dir_attr"]))
    mod_src = Path(mod.__file__ or "").read_text(encoding="utf-8")

    errors: list[str] = []
    warnings: list[str] = []

    build_fn = spec["build_fn"]
    if f"def {build_fn}(" not in mod_src:
        errors.append(f"{spec['module']} missing `def {build_fn}(`")
    if "split_parts: bool = False" not in mod_src:
        errors.append(f"{spec['module']} missing opt-in `split_parts: bool = False`")

    plan = v7_art.get_v7_articulation_plan(ship_id)
    plan_audit = v7_art.validate_articulation_plan(plan)
    if not plan_audit["valid"]:
        errors.extend(f"{ship_id} plan error: {e}" for e in plan_audit["errors"])

    # Live-verify V7PartPartitioner constructor compatibility for whichever call shape this builder uses
    uses_two_arg = bool(
        re.search(r"V7PartPartitioner\(\s*build_[a-z0-9_]+_articulation_plan\(\)\s*,\s*out_dir\s*\)", mod_src)
    )
    try:
        probe = (
            v7_art.V7PartPartitioner(plan, str(out_dir))
            if uses_two_arg
            else v7_art.V7PartPartitioner(ship_id, str(out_dir), plan)
        )
        if probe.ship_id != ship_id or len(probe.specs) != len(plan["parts"]):
            warnings.append(
                f"{spec['module']}: V7PartPartitioner probe mismatch "
                f"(ship_id={probe.ship_id!r}, specs={len(probe.specs)})"
            )
    except Exception as exc:
        warnings.append(f"{spec['module']}: V7PartPartitioner instantiation failed ({type(exc).__name__}: {exc})")

    return {
        "ship_id": ship_id,
        "module": spec["module"],
        "build_fn": build_fn,
        "out_dir": str(out_dir),
        "ue_dir": plan["ue_dir"],
        "ok": len(errors) == 0,
        "part_count": plan_audit["part_count"],
        "collider_count": plan_audit["collider_count"],
        "walkable_collider_count": plan_audit["walkable_collider_count"],
        "turret_count": plan_audit["turret_count"],
        "belly_m": plan_audit["belly_m"],
        "gear_m": plan_audit["gear_m"],
        "errors": errors,
        "warnings": warnings,
    }


# ---------------------------------------------------------------------------
# Batch Execution Modes: `--dry-run`, `--verify-reports`, and Live Blender 5.2
# ---------------------------------------------------------------------------

def run_dry_run(
    *,
    include_shared_doors: bool,
    specs: list[dict[str, str]],
    include_turrets: bool | None = None,
    out_report_path: Path | None = None,
) -> dict[str, Any]:
    """Offline dry-run validating shared doors, split turrets & selected V7 ship split builders & plans."""
    t0 = time.perf_counter()
    errors: list[str] = []
    warnings: list[str] = []

    shared_doors_audit: dict[str, Any] | None = None
    if include_shared_doors:
        shared_doors_audit = shared_doors_mod.validate_shared_door_specs()
        if not shared_doors_audit["valid"]:
            errors.extend(shared_doors_audit["errors"])

    ship_audits: list[dict[str, Any]] = []
    for spec in specs:
        sa = _audit_builder_source_offline(spec)
        ship_audits.append(sa)
        errors.extend(sa["errors"])
        warnings.extend(sa["warnings"])

    ship_ids = [s["ship_id"] for s in specs]
    do_turrets = (
        any(len(turrets_mod.get_turret_specs_for_ship(sid)) > 0 for sid in ship_ids)
        if include_turrets is None
        else bool(include_turrets)
    )
    turrets_audit: dict[str, Any] | None = None
    planned_turret_assemblies = 0
    planned_turret_glbs = 0
    if do_turrets:
        scope_ids = set(ship_ids) if ship_ids else set(CANONICAL_SHIP_IDS)
        single_filter = ship_ids[0] if len(ship_ids) == 1 else None
        tval = turrets_mod.validate_all_v7_turrets(ship_filter=single_filter)
        if not tval["valid"]:
            errors.extend(f"turret_splitter: {e}" for e in tval["errors"])
        scoped_asms = [
            a for a in turrets_mod.get_unique_turret_mesh_assemblies()
            if a["ship_id"] in scope_ids
        ]
        planned_turret_assemblies = len(scoped_asms)
        planned_turret_glbs = planned_turret_assemblies * 2
        turrets_audit = {
            "valid": bool(tval["valid"]),
            "unique_mesh_assemblies": planned_turret_assemblies,
            "total_glb_files": planned_turret_glbs,
            "mounts_covered": sum(len(a["mounted_turrets"]) for a in scoped_asms),
            "turrets_dir": str(TURRETS_DIR),
            "errors": list(tval["errors"]),
        }

    followup_cmd = build_cloud_ue_followup_command(
        include_shared_doors=include_shared_doors,
        ship_ids=ship_ids,
        include_turrets=do_turrets,
    )

    summary: dict[str, Any] = {
        "schema_version": 1,
        "mode": "dry_run",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ok": len(errors) == 0,
        "elapsed_s": round(time.perf_counter() - t0, 3),
        "include_shared_doors": include_shared_doors,
        "include_turrets": do_turrets,
        "ships_selected": len(ship_audits),
        "total_planned_parts": sum(int(s["part_count"]) for s in ship_audits),
        "total_planned_colliders": sum(int(s["collider_count"]) for s in ship_audits),
        "total_planned_turrets": sum(int(s["turret_count"]) for s in ship_audits),
        "total_planned_turret_assemblies": planned_turret_assemblies,
        "total_planned_turret_glbs": planned_turret_glbs,
        "total_planned_shared_doors": int(shared_doors_audit["door_count"]) if shared_doors_audit else 0,
        "shared_doors": shared_doors_audit,
        "turrets": turrets_audit,
        "ships": ship_audits,
        "followup_ue_import_command": followup_cmd,
        "warnings": warnings,
        "errors": errors,
    }
    if out_report_path is not None:
        out_report_path.parent.mkdir(parents=True, exist_ok=True)
        out_report_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        summary["report_written"] = str(out_report_path)
    return summary


def run_verify_reports(
    *,
    include_shared_doors: bool,
    specs: list[dict[str, str]],
    include_turrets: bool = False,
    shared_doors_dir: Path = SHARED_DOORS_DIR,
    turrets_dir: Path = TURRETS_DIR,
    ships_root: Path = SHIPS_V7_ROOT,
    check_files_on_disk: bool = True,
) -> dict[str, Any]:
    """Offline post-build verification of generated shared door manifest, split turrets & split ship reports."""
    t0 = time.perf_counter()
    errors: list[str] = []

    doors_res: dict[str, Any] | None = None
    if include_shared_doors:
        mf_path = shared_doors_dir / "shared_doors_manifest.json"
        if not mf_path.is_file():
            doors_res = {
                "ok": False,
                "door_count": 0,
                "glbs_verified": 0,
                "errors": [f"Missing shared doors manifest: {mf_path}"],
            }
        else:
            mf = json.loads(mf_path.read_text(encoding="utf-8"))
            doors_res = verify_shared_doors_export(mf, shared_doors_dir, check_files_on_disk=check_files_on_disk)
        errors.extend(doors_res["errors"])

    ship_ids = [s["ship_id"] for s in specs]
    turrets_res: dict[str, Any] | None = None
    if include_turrets:
        tmf_path = turrets_dir / "turrets_manifest.json"
        if not tmf_path.is_file():
            turrets_res = {
                "ok": False,
                "expected_assemblies": 0,
                "exported_assemblies": 0,
                "expected_glbs": 0,
                "glbs_verified": 0,
                "errors": [f"Missing turrets manifest: {tmf_path}"],
            }
        else:
            tmf = json.loads(tmf_path.read_text(encoding="utf-8"))
            turrets_res = verify_turrets_export(
                tmf,
                turrets_dir=turrets_dir,
                ship_ids=ship_ids or None,
                check_files_on_disk=check_files_on_disk,
            )
        errors.extend(turrets_res["errors"])

    ship_results: list[dict[str, Any]] = []
    for spec in specs:
        sid = spec["ship_id"]
        out_dir = ships_root / sid
        rep_path = out_dir / f"{sid}_report.json"
        if not rep_path.is_file():
            row = {
                "ship_id": sid,
                "ok": False,
                "errors": [f"{sid}: missing report JSON at {rep_path}"],
            }
        else:
            rep = json.loads(rep_path.read_text(encoding="utf-8"))
            row = verify_ship_articulation_report(sid, rep, out_dir, check_files_on_disk=check_files_on_disk)
        ship_results.append(row)
        errors.extend(row["errors"])

    return {
        "schema_version": 1,
        "mode": "verify_reports",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ok": len(errors) == 0,
        "elapsed_s": round(time.perf_counter() - t0, 3),
        "include_shared_doors": include_shared_doors,
        "include_turrets": include_turrets,
        "ships_verified": len(ship_results),
        "ships_passed": sum(1 for r in ship_results if r["ok"]),
        "shared_doors": doors_res,
        "turrets": turrets_res,
        "ships": ship_results,
        "followup_ue_import_command": build_cloud_ue_followup_command(
            include_shared_doors=include_shared_doors,
            ship_ids=ship_ids,
            include_turrets=include_turrets or None,
        ),
        "errors": errors,
    }


def _reset_blender_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try:
        bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    except Exception:
        pass
    gc.collect()


def run_blender_batch(
    *,
    include_shared_doors: bool,
    specs: list[dict[str, str]],
    include_turrets: bool | None = None,
    render_studio: bool = False,
    samples: int = 64,
    export_kit: bool = False,
    copy_to_content: bool = True,
    out_report_path: Path | None = DEFAULT_BATCH_REPORT_PATH,
) -> dict[str, Any]:
    """Executes single-pass Blender 5.2 GPU shared-doors + split turrets + split V7 ship builds."""
    if not _HAS_BLENDER:
        raise RuntimeError(
            "run_blender_batch() requires Blender 5.2 (`import bpy`). "
            "Run via Tools/cloud_gpu.py blender or pass --dry-run / --verify-reports offline."
        )

    t_batch0 = time.time()
    CONTENT_SHIPS_V7_DIR.mkdir(parents=True, exist_ok=True)
    errors: list[str] = []
    ship_ids = [s["ship_id"] for s in specs]
    do_turrets = (
        any(len(turrets_mod.get_turret_specs_for_ship(sid)) > 0 for sid in ship_ids)
        if include_turrets is None
        else bool(include_turrets)
    )

    # 1. Shared Manufacturer Nanite Bulkhead Door Leaves (6 GLBs)
    doors_summary: dict[str, Any] | None = None
    if include_shared_doors:
        t_d0 = time.time()
        print("\n[build_v7_articulation_batch] === [Doors] Building 6 shared Nanite bulkhead leaves ===", flush=True)
        _reset_blender_scene()
        doors_manifest = shared_doors_mod.build_and_export_v7_shared_doors(out_dir=str(SHARED_DOORS_DIR))
        doors_summary = verify_shared_doors_export(doors_manifest, SHARED_DOORS_DIR, check_files_on_disk=True)
        doors_summary["elapsed_s"] = round(time.time() - t_d0, 2)
        if not doors_summary["ok"]:
            errors.extend(doors_summary["errors"])

    # 2. Split Articulated V7 Turret Meshes (`v7_turret_splitter.py` -> `SourceAssets/generated/ships_v7/turrets`)
    turrets_summary: dict[str, Any] | None = None
    if do_turrets:
        t_t0 = time.time()
        armed_selected = [
            sid for sid in (ship_ids or list(turrets_mod.V7_ARMED_TURRET_SHIP_IDS))
            if len(turrets_mod.get_turret_specs_for_ship(sid)) > 0
        ]
        if armed_selected:
            print(
                f"\n[build_v7_articulation_batch] === [Turrets] Building split V7 turret GLBs for "
                f"{', '.join(armed_selected)} -> {TURRETS_DIR} ===",
                flush=True,
            )
            TURRETS_DIR.mkdir(parents=True, exist_ok=True)
            _reset_blender_scene()
            if set(armed_selected) == set(turrets_mod.V7_ARMED_TURRET_SHIP_IDS):
                turrets_manifest = turrets_mod.build_and_export_v7_turrets(
                    out_dir=str(TURRETS_DIR),
                    ship_filter=None,
                )
            else:
                merged_assemblies: list[dict[str, Any]] = []
                for armed_sid in armed_selected:
                    _reset_blender_scene()
                    sub_mf = turrets_mod.build_and_export_v7_turrets(
                        out_dir=str(TURRETS_DIR),
                        ship_filter=armed_sid,
                    )
                    merged_assemblies.extend(sub_mf.get("assemblies", []))
                turrets_manifest = {
                    "schema_version": 2,
                    "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "ship_filter": ",".join(armed_selected),
                    "unique_mesh_assemblies": len(merged_assemblies),
                    "total_glb_files": len(merged_assemblies) * 2,
                    "zero_clearcoat_enforced": True,
                    "assemblies": merged_assemblies,
                }
                (TURRETS_DIR / "turrets_manifest.json").write_text(
                    json.dumps(turrets_manifest, indent=2) + "\n", encoding="utf-8"
                )
            turrets_summary = verify_turrets_export(
                turrets_manifest,
                turrets_dir=TURRETS_DIR,
                ship_ids=armed_selected,
                check_files_on_disk=True,
            )
            turrets_summary["elapsed_s"] = round(time.time() - t_t0, 2)
            if not turrets_summary["ok"]:
                errors.extend(turrets_summary["errors"])

    # 3. Split-Parts V7 Hero Ship Builds (Single Blender Startup -> Zero Cold-Start Tax!)
    ship_results: list[dict[str, Any]] = []
    for idx, spec in enumerate(specs, start=1):
        ship_id = spec["ship_id"]
        t0 = time.time()
        print(
            f"\n[build_v7_articulation_batch] === [{idx}/{len(specs)}] Building {ship_id} (split_parts=True) ===",
            flush=True,
        )
        try:
            _reset_blender_scene()
            mod = importlib.import_module(spec["module"])
            out_dir = Path(getattr(mod, spec["out_dir_attr"]))
            out_dir.mkdir(parents=True, exist_ok=True)
            build_fn = getattr(mod, spec["build_fn"])
            render_fn = getattr(mod, spec["render_fn"])

            scene = bpy.context.scene
            _objs, report = build_fn(
                scene,
                export_glb=True,
                export_kit=export_kit,
                out_dir=str(out_dir),
                split_parts=True,
            )
            if render_studio:
                render_fn(scene, report, out_dir=str(out_dir), samples=samples)

            copied = False
            rep_src = out_dir / f"{ship_id}_report.json"
            if copy_to_content and rep_src.is_file():
                shutil.copy2(rep_src, CONTENT_SHIPS_V7_DIR / f"{ship_id}_report.json")
                copied = True

            audit = verify_ship_articulation_report(ship_id, report, out_dir, check_files_on_disk=True)
            audit["elapsed_s"] = round(time.time() - t0, 2)
            audit["rendered_studio"] = render_studio
            audit["report_copied_to_content"] = copied
            ship_results.append(audit)

            if not audit["ok"]:
                errors.extend(audit["errors"])
            status = "PASS" if audit["ok"] else "FAIL"
            print(
                f"[build_v7_articulation_batch] [{status}] {ship_id:13s} in {audit['elapsed_s']:5.1f}s | "
                f"tris={audit['static_hull_triangles']:,d}+{audit['hull_glass_triangles']:,d}"
                f"+{audit['articulated_parts_triangles']:,d}={audit['combined_triangles']:,d} "
                f"(zero_loss={audit['triangle_conservation_pass']}) | "
                f"sightline={audit['sightline_clear_pct']:.1f}% | "
                f"parts={audit['parts_glbs_verified']}/{audit['expected_parts']} "
                f"colliders={audit['collider_glbs_verified']}/{audit['expected_colliders']}",
                flush=True,
            )
        except Exception as exc:
            elapsed = round(time.time() - t0, 2)
            err = f"{ship_id}: EXCEPTION after {elapsed:.1f}s -> {type(exc).__name__}: {exc}"
            errors.append(err)
            ship_results.append({"ship_id": ship_id, "ok": False, "elapsed_s": elapsed, "errors": [err]})
            print(f"[build_v7_articulation_batch] [FAIL] {err}", file=sys.stderr, flush=True)

    followup_cmd = build_cloud_ue_followup_command(
        include_shared_doors=include_shared_doors,
        ship_ids=ship_ids,
        include_turrets=do_turrets,
    )
    summary: dict[str, Any] = {
        "schema_version": 1,
        "mode": "blender_gpu_batch",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ok": len(errors) == 0,
        "total_elapsed_s": round(time.time() - t_batch0, 2),
        "include_shared_doors": include_shared_doors,
        "include_turrets": do_turrets,
        "ships_requested": len(specs),
        "ships_passed": sum(1 for r in ship_results if r.get("ok")),
        "total_parts_exported": sum(int(r.get("parts_glbs_verified", 0)) for r in ship_results),
        "total_colliders_exported": sum(int(r.get("collider_glbs_verified", 0)) for r in ship_results),
        "total_shared_doors_exported": int(doors_summary.get("glbs_verified", 0)) if doors_summary else 0,
        "total_turret_glbs_exported": int(turrets_summary.get("glbs_verified", 0)) if turrets_summary else 0,
        "shared_doors": doors_summary,
        "turrets": turrets_summary,
        "ships": ship_results,
        "followup_ue_import_command": followup_cmd,
        "errors": errors,
    }
    if out_report_path is not None:
        out_report_path.parent.mkdir(parents=True, exist_ok=True)
        out_report_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        summary["report_written"] = str(out_report_path)

    return summary


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    if argv is None:
        raw = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    else:
        raw = list(argv)
    ap = argparse.ArgumentParser(
        description="Single-pass AWS Blender 5.2 GPU articulation & shared bulkhead doors batch runner."
    )
    ap.add_argument(
        "--shared-doors",
        action="store_true",
        help="Build/validate all 6 shared manufacturer Nanite bulkhead door leaf GLBs.",
    )
    ap.add_argument(
        "--turrets",
        action="store_true",
        help="Build/validate split V7 turret base/guns GLBs via v7_turret_splitter.py (enabled automatically when ships are selected unless --skip-turrets).",
    )
    ap.add_argument(
        "--skip-turrets",
        action="store_true",
        help="Skip building/validating split V7 turret GLBs.",
    )
    ap.add_argument(
        "--ships",
        nargs="+",
        default=None,
        help="Comma- or space-separated V7 ship IDs to build with split_parts=True (e.g. wyvern_v7,halcyon_v7).",
    )
    ap.add_argument(
        "--all-ships",
        action="store_true",
        help="Build/validate all 8 V7 hero ships with split_parts=True inside one Blender session.",
    )
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="Offline validation of builders, Schema v2 plans, shared doors & UE follow-up command (no Blender).",
    )
    ap.add_argument(
        "--verify-reports",
        action="store_true",
        help="Offline verification of exported reports & GLBs against zero-triangle-loss & 100.0% sightline invariants.",
    )
    ap.add_argument(
        "--render-studio",
        action="store_true",
        help="Also render 6-angle Blender Cycles studio JPEGs (default: False for fastest GPU split export).",
    )
    ap.add_argument("--samples", type=int, default=64, help="Cycles samples when --render-studio is enabled.")
    ap.add_argument("--export-kit", action="store_true", help="Also re-export bespoke V7 exterior kits.")
    ap.add_argument("--no-copy-content", action="store_true", help="Skip copying *_report.json to Content/Ships/V7/.")
    ap.add_argument(
        "--out-report",
        type=Path,
        default=DEFAULT_BATCH_REPORT_PATH,
        help=f"Path to write consolidated batch summary JSON (default: {DEFAULT_BATCH_REPORT_PATH}).",
    )
    ap.add_argument("--no-write-report", action="store_true", help="Do not write v7_articulation_batch_report.json.")
    return ap.parse_args(raw)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    if args.turrets and not args.shared_doors and not args.all_ships and not args.ships:
        include_doors = False
        specs = []
        include_turrets = not args.skip_turrets
    else:
        include_doors, specs = resolve_ship_selection(
            ships_arg=args.ships,
            all_ships=args.all_ships,
            shared_doors=args.shared_doors,
        )
        include_turrets = (not args.skip_turrets) and (bool(args.turrets) or bool(specs))
    out_report = None if args.no_write_report else args.out_report

    if args.verify_reports:
        res = run_verify_reports(
            include_shared_doors=include_doors,
            specs=specs,
            include_turrets=include_turrets,
        )
        print(json.dumps(res, indent=2), flush=True)
        print(f"\nNext step (UE 5.8 import):\n  {res['followup_ue_import_command']}", flush=True)
        return 0 if res["ok"] else 1

    if args.dry_run:
        res = run_dry_run(
            include_shared_doors=include_doors,
            specs=specs,
            include_turrets=include_turrets,
            out_report_path=out_report,
        )
        print(
            f"[build_v7_articulation_batch --dry-run] OK={res['ok']} | "
            f"SharedDoors={res['total_planned_shared_doors']} | "
            f"TurretGLBs={res['total_planned_turret_glbs']} ({res['total_planned_turret_assemblies']} pairs) | "
            f"Ships={res['ships_selected']} | PlannedParts={res['total_planned_parts']} | "
            f"PlannedColliders={res['total_planned_colliders']} | PlannedTurrets={res['total_planned_turrets']}",
            flush=True,
        )
        for s in res["ships"]:
            print(
                f"  - {s['ship_id']:13s} | parts={s['part_count']:2d} | colliders={s['collider_count']} "
                f"(walk={s['walkable_collider_count']}) | turrets={s['turret_count']} | ue={s['ue_dir']}",
                flush=True,
            )
        if res["warnings"]:
            print("  WARNINGS:", flush=True)
            for w in res["warnings"]:
                print(f"    ! {w}", flush=True)
        print(f"\nNext step (UE 5.8 import):\n  {res['followup_ue_import_command']}", flush=True)
        if res.get("report_written"):
            print(f"Report written: {res['report_written']}", flush=True)
        return 0 if res["ok"] else 1

    if not _HAS_BLENDER:
        print(
            "Run build_v7_articulation_batch.py inside AWS Blender 5.2 via Tools/cloud_gpu.py "
            "(or pass --dry-run / --verify-reports offline)!",
            file=sys.stderr,
        )
        return 2

    res = run_blender_batch(
        include_shared_doors=include_doors,
        specs=specs,
        include_turrets=include_turrets,
        render_studio=args.render_studio,
        samples=args.samples,
        export_kit=args.export_kit,
        copy_to_content=not args.no_copy_content,
        out_report_path=out_report,
    )
    print(
        f"\n[build_v7_articulation_batch] COMPLETE in {res['total_elapsed_s']:.1f}s | "
        f"OK={res['ok']} | Ships={res['ships_passed']}/{res['ships_requested']} | "
        f"Parts={res['total_parts_exported']} | Colliders={res['total_colliders_exported']} | "
        f"TurretGLBs={res['total_turret_glbs_exported']} | "
        f"SharedDoors={res['total_shared_doors_exported']}",
        flush=True,
    )
    print(f"Next step (UE 5.8 import):\n  {res['followup_ue_import_command']}", flush=True)
    if res.get("report_written"):
        print(f"Report written: {res['report_written']}", flush=True)
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

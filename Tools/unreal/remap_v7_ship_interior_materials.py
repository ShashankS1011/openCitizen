#!/usr/bin/env python3
"""Fast (< 20s) in-place UE 5.8 material slot remapper for calm Star-Citizen V7 ship interiors.

Workflow inside UE 5.8 Editor Python (`Tools/cloud_ue.py script`):
  1. Creates/updates ONLY the 5 calm `MI_PBR_SCInt_*` Material Instances under
     `/Game/Materials/PBR/Instances/` via `tiered_materials.build_sc_ship_interior_instances()`
     (reuses compiled `M_SpaceGame_TieredMaster` + existing `interior_plaster` / `painted_steel`
     textures — ZERO shader recompilation!).
  2. Iterates all 8 V7 hero ship StaticMeshes under `/Game/Art/Ships/V7/*/SM_*_v7` (plus
     optional split articulated sub-parts / SharedDoors unless `--main-hulls-only` is passed;
     strictly skips `*_glass`, `*_c`, and `*_col` assets).
  3. Remaps ONLY interior slots resolving to `MI_PBR_SCInt_*` in-place via
     `mesh.set_material(idx, mi)` — ZERO `StaticMesh::Build()`, ZERO Nanite rebuild!
  4. Saves each modified asset and emits `[script] done`.

Usage (offline dry-run verification against Content/Ships/V7/*_report.json):
  python3 Tools/unreal/remap_v7_ship_interior_materials.py --dry-run

Usage (live AWS UE 5.8 via cloud_ue.py):
  python3 Tools/cloud_ue.py script Tools/unreal/remap_v7_ship_interior_materials.py \
      --pull-content Content/Materials/PBR/Instances \
      --pull-content Content/Art/Ships/V7
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

try:
    import unreal
except ImportError:
    unreal = None

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
V7_REPORTS_DIR = PROJECT / "Content" / "Ships" / "V7"
V7_ASSET_ROOT = "/Game/Art/Ships/V7"

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import import_modular_kits as imk  # noqa: E402
import tiered_materials as tm  # noqa: E402

V7_FLEET_SHIPS: tuple[str, ...] = (
    "wyvern_v7",
    "shrike_v7",
    "halcyon_v7",
    "bastion_v7",
    "kestrel_v7",
    "sovereign_v7",
    "nightjar_v7",
    "foundry_v7",
)

SCINT_MI_PREFIX = f"{tm.MI_FOLDER}/MI_PBR_SCInt_"


def _infer_ship_culture(asset_path: str) -> str:
    """Infers canonical V7 ship culture (e.g. 'bastion_v7') from a UE asset path."""
    lower = asset_path.lower()
    for ship_id in V7_FLEET_SHIPS:
        base = ship_id.replace("_v7", "")
        if ship_id in lower or f"/{base}/" in lower or f"sm_{base}" in lower:
            return ship_id
    return "wyvern_v7"


def _matches_ship_filter(asset_path: str, ship_filter: set[str] | None) -> bool:
    if not ship_filter:
        return True
    lower = asset_path.lower()
    for ship_id in ship_filter:
        base = ship_id.replace("_v7", "")
        if ship_id in lower or f"/{base}/" in lower or f"sm_{base}" in lower:
            return True
    return False


def _is_main_v7_hull(short_name: str) -> bool:
    low = short_name.lower()
    return any(low == f"sm_{sid}" for sid in V7_FLEET_SHIPS)


def run_dry_run(ship_filter: set[str] | None = None) -> dict[str, Any]:
    """Offline dry-run against Content/Ships/V7/*_report.json reporting every calm SCInt slot remap."""
    ships_out: dict[str, list[dict[str, str]]] = {}
    total_slots = 0
    total_remapped = 0

    for ship_id in V7_FLEET_SHIPS:
        if ship_filter and ship_id not in ship_filter:
            continue
        report_path = V7_REPORTS_DIR / f"{ship_id}_report.json"
        if not report_path.is_file():
            continue
        data = json.loads(report_path.read_text(encoding="utf-8"))
        mats = data.get("materials")
        if isinstance(mats, dict):
            slot_names = list(mats.keys())
        elif isinstance(mats, list):
            slot_names = list(mats)
        else:
            slot_names = list(data.get("glb", {}).get("materials", []))

        remaps: list[dict[str, str]] = []
        for slot in slot_names:
            total_slots += 1
            mi_path = imk.resolve_material_instance_path(slot, culture=ship_id)
            if mi_path.startswith(SCINT_MI_PREFIX):
                remaps.append({"slot": slot, "target_mi": mi_path.rsplit("/", 1)[-1]})
                total_remapped += 1
        ships_out[ship_id] = remaps

    summary = {
        "mode": "dry_run",
        "scint_instances": [f"{tm.MI_FOLDER}/{rec['name']}" for rec in tm.SC_SHIP_INTERIOR_RECIPES],
        "ships_checked": len(ships_out),
        "total_slots_checked": total_slots,
        "interior_slots_mapped_to_scint": total_remapped,
        "ships": ships_out,
    }
    print(json.dumps(summary, indent=2))
    return summary


def remap_v7_ship_interiors(
    ship_filter: set[str] | None = None,
    main_hulls_only: bool = False,
) -> dict[str, Any]:
    """Creates/updates the 5 calm MI_PBR_SCInt_* assets and remaps V7 ship StaticMeshes in-place."""
    if unreal is None:
        raise RuntimeError("remap_v7_ship_interiors() must be executed inside Unreal Editor 5.8 Python.")

    assets = unreal.EditorAssetLibrary

    # 1. Create / update ONLY the 5 calm MI_PBR_SCInt_* Material Instances (< 2s, zero master recompile)
    created_mis = tm.build_sc_ship_interior_instances(tm.MI_FOLDER)
    mi_cache: dict[str, Any] = {}
    for mi_path in created_mis:
        mi_obj = assets.load_asset(mi_path)
        if mi_obj is None:
            raise RuntimeError(f"Failed loading newly built SCInt MaterialInstance: {mi_path}")
        mi_cache[mi_path] = mi_obj

    # 2. Discover V7 StaticMeshes under /Game/Art/Ships/V7
    candidate_paths: list[str] = []
    if assets.does_directory_exist(V7_ASSET_ROOT):
        for ap_full in sorted(assets.list_assets(V7_ASSET_ROOT, recursive=True, include_folder=False)):
            ap = ap_full.split(".")[0]
            short = ap.rsplit("/", 1)[-1]
            low = short.lower()
            if not low.startswith("sm_"):
                continue
            # Preserve collision meshes and non-Nanite translucent glass overlays untouched
            if low.endswith(("_c", "_col", "_glass")):
                continue
            if main_hulls_only and not _is_main_v7_hull(short):
                continue
            if not _matches_ship_filter(ap, ship_filter):
                continue
            candidate_paths.append(ap)

    # 3. Remap ONLY calm interior slots in-place via mesh.set_material(idx, mi) (ZERO StaticMesh::Build!)
    updated_meshes: list[dict[str, Any]] = []
    skipped_unchanged = 0
    total_slot_updates = 0

    for ap in candidate_paths:
        mesh = assets.load_asset(ap)
        if not isinstance(mesh, unreal.StaticMesh):
            continue
        short = ap.rsplit("/", 1)[-1]
        ship_culture = _infer_ship_culture(ap)
        static_mats = mesh.get_editor_property("static_materials") or []
        changes: list[str] = []

        for idx, sm in enumerate(static_mats):
            slot_name = str(sm.get_editor_property("material_slot_name"))
            target_mi_path = imk.resolve_material_instance_path(slot_name, culture=ship_culture)
            if not target_mi_path.startswith(SCINT_MI_PREFIX):
                continue

            cur_mat = sm.get_editor_property("material_interface")
            cur_name = cur_mat.get_name() if cur_mat else "None"
            target_name = target_mi_path.rsplit("/", 1)[-1]
            if cur_name == target_name:
                continue

            target_mi = mi_cache.get(target_mi_path) or assets.load_asset(target_mi_path)
            if target_mi is None:
                unreal.log_warning(f"[remap_v7_int] Missing target MI {target_mi_path} for {short}:{slot_name}")
                continue
            mi_cache[target_mi_path] = target_mi
            mesh.set_material(idx, target_mi)
            changes.append(f"{slot_name}:{cur_name}->{target_name}")
            total_slot_updates += 1

        if changes:
            assets.save_asset(ap, only_if_is_dirty=False)
            unreal.log(f"[remap_v7_int] {short} ({len(changes)} slots): {', '.join(changes)}")
            updated_meshes.append({"asset": ap, "mesh": short, "ship": ship_culture, "changes": changes})
        else:
            skipped_unchanged += 1

    summary = {
        "ok": True,
        "scint_instances": created_mis,
        "meshes_scanned": len(candidate_paths),
        "meshes_updated": len(updated_meshes),
        "meshes_unchanged": skipped_unchanged,
        "total_slot_updates": total_slot_updates,
        "updated": updated_meshes,
    }
    unreal.log(f"[remap_v7_int] summary: {json.dumps(summary)}")
    print(json.dumps(summary, indent=2))
    unreal.log("[script] done")
    return summary


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="In-place calm V7 ship interior material remapper.")
    parser.add_argument(
        "--ships",
        default="",
        help="Optional comma-separated V7 ship IDs (e.g. wyvern_v7,bastion_v7). Default: all 8 V7 ships.",
    )
    parser.add_argument(
        "--main-hulls-only",
        action="store_true",
        help="Remap only the 8 main SM_*_v7 hulls (skip split sub-parts & SharedDoors).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run offline slot-mapping audit against Content/Ships/V7/*_report.json.",
    )
    args, _ = parser.parse_known_args(argv)
    return args


def main(argv: list[str] | None = None) -> None:
    args = _parse_args(argv)
    ship_filter = (
        {s.strip().lower() for s in args.ships.split(",") if s.strip()}
        if args.ships
        else None
    )
    if args.dry_run or unreal is None:
        run_dry_run(ship_filter=ship_filter)
    else:
        remap_v7_ship_interiors(ship_filter=ship_filter, main_hulls_only=args.main_hulls_only)


if __name__ == "__main__":
    main()

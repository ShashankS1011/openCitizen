#!/usr/bin/env python3
"""Idempotent UE 5.8.4 Editor Python Schema Configurator & Database Index Verifier.

Configures all 4 canonical MetaHuman UPoseSearchSchemas (`PSS_SpaceMetaHuman_*`) with:
  - `metahuman_base_skel` (`DefaultRole`)
  - `SampleRate = 30`
  - `UPoseSearchFeatureChannel_Trajectory` (6 samples: -0.4, -0.2, 0.0, +0.2, +0.4, +0.6 s; Position | FacingDirection)
  - `UPoseSearchFeatureChannel_Pose` (8 MetaHuman bones: foot_l, foot_r, thigh_l, thigh_r, pelvis, spine_03, hand_l, hand_r; Position | Velocity)

Then binds & verifies all 11 canonical UPoseSearchDatabases (`PSD_*`) via
`unreal.SpaceAnimEditorTools.ensure_database_schema_and_index`, records asset counts and
indexed pose counts, saves dirty packages, writes `Saved/Reports/motion_matching_schema_report.json`,
and emits the canonical `[script] done` sentinel.

Usage:
  Offline validation / dry-run (macOS / CI, zero Unreal dependency):
    python3 Tools/unreal/configure_motion_matching_schemas.py --offline-validate
    python3 Tools/unreal/configure_motion_matching_schemas.py --dry-run

  Live UE 5.8.4 headless Editor Python (`Tools/cloud_ue.py script`):
    UnrealEditor-Cmd SpaceGame.uproject -run=pythonscript \
      -script=Tools/unreal/configure_motion_matching_schemas.py -NullRHI -Unattended
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

try:
    import unreal  # type: ignore[import-not-found]

    HAS_UNREAL = True
except ImportError:
    unreal = None  # type: ignore[assignment]
    HAS_UNREAL = False


REPO_ROOT = Path(__file__).resolve().parents[2]
CONTENT_DIR = REPO_ROOT / "Content"
MANIFEST_PATH = CONTENT_DIR / "Animation" / "SmartObjects" / "metahuman_anim_manifest.json"
DEFAULT_REPORT_PATH = REPO_ROOT / "Saved" / "Reports" / "motion_matching_schema_report.json"

SCHEMA_SAMPLE_RATE = 30
TRAJECTORY_SAMPLE_OFFSETS_SEC: tuple[float, ...] = (-0.4, -0.2, 0.0, 0.2, 0.4, 0.6)
METAHUMAN_POSE_SAMPLED_BONES: tuple[str, ...] = (
    "foot_l",
    "foot_r",
    "thigh_l",
    "thigh_r",
    "pelvis",
    "spine_03",
    "hand_l",
    "hand_r",
)

CANONICAL_SKELETON_CANDIDATES: tuple[str, ...] = (
    "/Game/MetaHumans/Common/Female/Medium/NormalWeight/Body/metahuman_base_skel",
    "/Game/MetaHumans/Common/Female/Tall/NormalWeight/Body/metahuman_base_skel",
    "/Game/MetaHumans/Common/Male/Medium/NormalWeight/Body/metahuman_base_skel",
    "/Game/MetaHumans/Common/Male/Tall/NormalWeight/Body/metahuman_base_skel",
)

CANONICAL_SCHEMAS: tuple[str, ...] = (
    "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Locomotion",
    "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Carry",
    "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Combat",
    "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Seated",
)

CANONICAL_DATABASE_TO_SCHEMA: dict[str, str] = {
    "PSD_Unarmed_WalkRelaxed": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Locomotion",
    "PSD_Unarmed_WalkBrisk": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Locomotion",
    "PSD_Unarmed_JogSprint": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Locomotion",
    "PSD_Carry_CargoCrate": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Carry",
    "PSD_Seated_CivilianSocial": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Seated",
    "PSD_Seated_ShipCrew": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Seated",
    "PSD_Armed_Rifle_LowReady": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Combat",
    "PSD_Armed_Rifle_ADS": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Combat",
    "PSD_Combat_CoverLow": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Combat",
    "PSD_Combat_CoverHigh": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Combat",
    "PSD_Combat_UnarmedCQC": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Combat",
}

POPULATED_RUNTIME_DATABASES: tuple[str, ...] = (
    "PSD_Unarmed_WalkRelaxed",
    "PSD_Unarmed_WalkBrisk",
    "PSD_Unarmed_JogSprint",
    "PSD_Seated_CivilianSocial",
    "PSD_Armed_Rifle_LowReady",
    "PSD_Armed_Rifle_ADS",
    "PSD_Combat_CoverLow",
    "PSD_Combat_UnarmedCQC",
)

POSE_SEARCH_DB_FOLDER = "/Game/Animation/GASP/Databases"


def _log(msg: str) -> None:
    if HAS_UNREAL:
        unreal.log(msg)
    else:
        print(msg)


def _warn(msg: str) -> None:
    if HAS_UNREAL:
        unreal.log_warning(msg)
    else:
        print(f"WARNING: {msg}")


def game_path_to_uasset(game_path: str, content_dir: Path = CONTENT_DIR) -> Path:
    """Converts '/Game/Foo/Bar' or '/Game/Foo/Bar.Bar' to '<Content>/Foo/Bar.uasset'."""
    rel = game_path.strip()
    if rel.startswith("/Game/"):
        rel = rel[len("/Game/") :]
    else:
        rel = rel.lstrip("/")
    if "." in rel.rsplit("/", 1)[-1]:
        rel = rel.rsplit(".", 1)[0]
    return content_dir / f"{rel}.uasset"


def validate_offline_contract(
    content_dir: Path = CONTENT_DIR,
    manifest_path: Path = MANIFEST_PATH,
) -> dict[str, Any]:
    """Pure-Python pre-flight validation of schema/database uasset paths & manifest parity."""
    errors: list[str] = []
    warnings: list[str] = []

    schema_status: dict[str, dict[str, Any]] = {}
    for schema_path in CANONICAL_SCHEMAS:
        uasset = game_path_to_uasset(schema_path, content_dir=content_dir)
        exists = uasset.is_file()
        schema_status[schema_path] = {
            "uasset_exists": exists,
            "uasset_path": str(uasset),
            "sample_rate": SCHEMA_SAMPLE_RATE,
            "trajectory_offsets_sec": list(TRAJECTORY_SAMPLE_OFFSETS_SEC),
            "sampled_bones": list(METAHUMAN_POSE_SAMPLED_BONES),
        }
        if not exists:
            errors.append(f"Missing schema uasset on disk: {schema_path} ({uasset})")

    db_status: dict[str, dict[str, Any]] = {}
    for db_name, schema_path in CANONICAL_DATABASE_TO_SCHEMA.items():
        db_path = f"{POSE_SEARCH_DB_FOLDER}/{db_name}"
        uasset = game_path_to_uasset(db_path, content_dir=content_dir)
        exists = uasset.is_file()
        db_status[db_name] = {
            "asset_path": db_path,
            "schema_path": schema_path,
            "uasset_exists": exists,
            "uasset_path": str(uasset),
            "expected_populated": db_name in POPULATED_RUNTIME_DATABASES,
        }
        if schema_path not in CANONICAL_SCHEMAS:
            errors.append(f"Database {db_name} references non-canonical schema {schema_path}")
        if not exists:
            errors.append(f"Missing database uasset on disk: {db_path} ({uasset})")

    # Cross-check against metahuman_anim_manifest.json when present
    manifest_checked = False
    if manifest_path.is_file():
        manifest_checked = True
        manifest_doc = json.loads(manifest_path.read_text(encoding="utf-8"))
        overlays = manifest_doc.get("locomotion_and_combat_overlays", [])
        manifest_schemas = {str(o.get("pose_search_schema", "")) for o in overlays if o.get("pose_search_schema")}
        manifest_dbs = {
            str(o.get("pose_search_database", "")).rsplit("/", 1)[-1]
            for o in overlays
            if o.get("pose_search_database")
        }
        missing_schemas = sorted(manifest_schemas - set(CANONICAL_SCHEMAS))
        missing_dbs = sorted(manifest_dbs - set(CANONICAL_DATABASE_TO_SCHEMA.keys()))
        if missing_schemas:
            errors.append(f"Manifest schemas missing from configurator: {missing_schemas}")
        if missing_dbs:
            errors.append(f"Manifest databases missing from configurator: {missing_dbs}")
    else:
        warnings.append(f"Manifest not found at {manifest_path}")

    return {
        "passed": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "manifest_checked": manifest_checked,
        "schema_count": len(CANONICAL_SCHEMAS),
        "database_count": len(CANONICAL_DATABASE_TO_SCHEMA),
        "schemas": schema_status,
        "databases": db_status,
    }


def _discover_metahuman_body_skeleton() -> tuple[Any, str]:
    """Finds the canonical metahuman_base_skel USkeleton inside UE 5.8 Editor."""
    if not HAS_UNREAL:
        return None, ""

    eal = unreal.EditorAssetLibrary
    for candidate in CANONICAL_SKELETON_CANDIDATES:
        try:
            if eal.does_asset_exist(candidate):
                obj = unreal.load_asset(candidate)
                if obj is not None:
                    return obj, candidate
        except Exception as exc:
            _warn(f"Skeleton probe skipped {candidate}: {exc}")

    # Fallback: AssetRegistry recursive search under /Game/MetaHumans for metahuman_base_skel
    try:
        registry = unreal.AssetRegistryHelpers.get_asset_registry()
        assets = registry.get_assets_by_path("/Game/MetaHumans", recursive=True) or []
        for asset_data in assets:
            cls_name = ""
            if hasattr(asset_data, "asset_class_path"):
                cls_name = str(asset_data.asset_class_path.asset_name)
            elif hasattr(asset_data, "asset_class"):
                cls_name = str(asset_data.asset_class)
            if cls_name != "Skeleton":
                continue
            asset_name = str(asset_data.asset_name).lower()
            pkg_name = str(asset_data.package_name)
            if "face" in asset_name:
                continue
            if "metahuman_base_skel" in asset_name:
                obj = unreal.load_asset(pkg_name)
                if obj is not None:
                    return obj, pkg_name
    except Exception as exc:
        _warn(f"AssetRegistry skeleton discovery error: {exc}")

    return None, ""


def configure_and_verify_in_ue(*, reset_channels: bool = True) -> dict[str, Any]:
    """Live UE 5.8.4 Editor Python execution: configures 4 schemas & verifies/indexes all 11 DBs."""
    if not HAS_UNREAL:
        raise RuntimeError("configure_and_verify_in_ue() requires running inside Unreal Engine Editor Python.")

    tools = getattr(unreal, "SpaceAnimEditorTools", None)
    if tools is None:
        raise RuntimeError(
            "unreal.SpaceAnimEditorTools is not exposed — rebuild SpaceGameEditor with updated SpaceAnimEditorTools!"
        )

    eal = unreal.EditorAssetLibrary
    skeleton_obj, skeleton_path = _discover_metahuman_body_skeleton()
    if skeleton_obj is None:
        raise RuntimeError(
            f"Could not find metahuman_base_skel under any candidate {CANONICAL_SKELETON_CANDIDATES} or /Game/MetaHumans!"
        )
    _log(f"[configure_motion_matching_schemas] Using MetaHuman skeleton: {skeleton_path}")

    # 1. Configure & save all 4 canonical UPoseSearchSchemas
    loaded_schemas: dict[str, Any] = {}
    schema_reports: dict[str, dict[str, Any]] = {}
    schemas_configured_count = 0

    for schema_path in CANONICAL_SCHEMAS:
        entry: dict[str, Any] = {
            "asset_path": schema_path,
            "exists": bool(eal.does_asset_exist(schema_path)),
            "channel_count": 0,
            "saved": False,
        }
        if not entry["exists"]:
            _warn(f"[configure_motion_matching_schemas] Schema missing: {schema_path}")
            schema_reports[schema_path] = entry
            continue

        schema_obj = unreal.load_asset(schema_path)
        if schema_obj is None:
            _warn(f"[configure_motion_matching_schemas] Failed to load schema: {schema_path}")
            schema_reports[schema_path] = entry
            continue

        channel_count = int(
            tools.configure_pose_search_schema_for_meta_human(schema_obj, skeleton_obj, bool(reset_channels))
        )
        saved = bool(eal.save_asset(schema_path, only_if_is_dirty=False))
        entry["channel_count"] = channel_count
        entry["sample_rate"] = SCHEMA_SAMPLE_RATE
        entry["skeleton_path"] = skeleton_path
        entry["saved"] = saved
        schema_reports[schema_path] = entry
        loaded_schemas[schema_path] = schema_obj
        if channel_count >= 2:
            schemas_configured_count += 1
        _log(
            f"[configure_motion_matching_schemas] Schema {schema_path}: "
            f"channels={channel_count} saved={saved}"
        )

    # 2. Verify schema binding, asset counts, and indexed pose counts across all 11 databases
    db_reports: dict[str, dict[str, Any]] = {}
    total_assets = 0
    total_indexed_poses = 0
    populated_dbs = 0
    indexed_dbs = 0

    for db_name, schema_path in CANONICAL_DATABASE_TO_SCHEMA.items():
        db_path = f"{POSE_SEARCH_DB_FOLDER}/{db_name}"
        entry = {
            "asset_path": db_path,
            "schema_path": schema_path,
            "exists": bool(eal.does_asset_exist(db_path)),
            "asset_count": 0,
            "indexed_poses": 0,
            "saved": False,
        }
        if not entry["exists"]:
            _warn(f"[configure_motion_matching_schemas] Database missing: {db_path}")
            db_reports[db_name] = entry
            continue

        db_obj = unreal.load_asset(db_path)
        schema_obj = loaded_schemas.get(schema_path)
        if db_obj is None:
            _warn(f"[configure_motion_matching_schemas] Failed to load database: {db_path}")
            db_reports[db_name] = entry
            continue

        indexed_poses = int(tools.ensure_database_schema_and_index(db_obj, schema_obj))
        asset_count = int(tools.get_pose_search_database_asset_count(db_obj))
        verified_poses = int(tools.get_pose_search_database_indexed_pose_count(db_obj))
        final_poses = max(indexed_poses, verified_poses)

        saved = bool(eal.save_asset(db_path, only_if_is_dirty=False))
        entry["asset_count"] = asset_count
        entry["indexed_poses"] = final_poses
        entry["saved"] = saved
        db_reports[db_name] = entry

        total_assets += asset_count
        total_indexed_poses += final_poses
        if asset_count > 0:
            populated_dbs += 1
        if final_poses > 0:
            indexed_dbs += 1

        _log(
            f"[configure_motion_matching_schemas] DB {db_name}: "
            f"assets={asset_count} indexed_poses={final_poses} schema={schema_path.rsplit('/', 1)[-1]} saved={saved}"
        )

    # 3. Flush any remaining dirty editor packages cleanly
    dirty_packages_saved = False
    try:
        if hasattr(unreal, "EditorLoadingAndSavingUtils"):
            dirty_packages_saved = bool(
                unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
            )
    except Exception as exc:
        _warn(f"[configure_motion_matching_schemas] save_dirty_packages warning: {exc}")

    return {
        "schema": "spacegame_motion_matching_schema_report_v1",
        "mode": "ue5_editor_python",
        "has_unreal": True,
        "skeleton_path": skeleton_path,
        "reset_channels": bool(reset_channels),
        "schemas_configured_count": schemas_configured_count,
        "schemas_total_count": len(CANONICAL_SCHEMAS),
        "databases_total_count": len(CANONICAL_DATABASE_TO_SCHEMA),
        "databases_populated_count": populated_dbs,
        "databases_indexed_count": indexed_dbs,
        "total_assets_in_databases": total_assets,
        "total_indexed_poses": total_indexed_poses,
        "dirty_packages_saved": dirty_packages_saved,
        "schemas": schema_reports,
        "databases": db_reports,
        "passed": schemas_configured_count == len(CANONICAL_SCHEMAS) and populated_dbs > 0,
    }


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Configure all 4 MetaHuman UPoseSearchSchemas and verify/index all 11 UPoseSearchDatabases."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run offline contract validation and emit report without mutating UE assets.",
    )
    parser.add_argument(
        "--offline-validate",
        action="store_true",
        help="Validate canonical schema/database uassets and manifest alignment offline (exit non-zero on failure).",
    )
    parser.add_argument(
        "--keep-existing-channels",
        action="store_true",
        help="Pass bResetChannels=False to ConfigurePoseSearchSchemaForMetaHuman (default resets to canonical channels).",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_REPORT_PATH,
        help=f"Output JSON report path (default: {DEFAULT_REPORT_PATH}).",
    )
    parser.add_argument(
        "--no-write-report",
        action="store_true",
        help="Skip writing JSON report to disk (useful for read-only CI tests).",
    )
    # Use parse_known_args so UnrealEditor-Cmd extra flags never cause argparse failures.
    args, _unknown = parser.parse_known_args(argv)
    return args


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)

    if args.offline_validate or args.dry_run or not HAS_UNREAL:
        validation = validate_offline_contract()
        report: dict[str, Any] = {
            "schema": "spacegame_motion_matching_schema_report_v1",
            "mode": "offline_validate" if args.offline_validate else "dry_run",
            "has_unreal": HAS_UNREAL,
            "sample_rate": SCHEMA_SAMPLE_RATE,
            "trajectory_offsets_sec": list(TRAJECTORY_SAMPLE_OFFSETS_SEC),
            "sampled_bones": list(METAHUMAN_POSE_SAMPLED_BONES),
            "validation": validation,
            "passed": bool(validation["passed"]),
        }
        if not args.no_write_report:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        _log(
            f"[configure_motion_matching_schemas] mode={report['mode']} passed={report['passed']} "
            f"schemas={validation['schema_count']} databases={validation['database_count']} "
            f"errors={len(validation['errors'])}"
        )
        for err in validation["errors"]:
            _warn(f"  ERROR: {err}")
        _log("[script] done")
        return 0 if report["passed"] else 1

    report = configure_and_verify_in_ue(reset_channels=not args.keep_existing_channels)
    if not args.no_write_report:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    _log(
        f"[configure_motion_matching_schemas] DONE: schemas={report['schemas_configured_count']}/{report['schemas_total_count']} "
        f"populated_dbs={report['databases_populated_count']}/{report['databases_total_count']} "
        f"indexed_dbs={report['databases_indexed_count']} total_assets={report['total_assets_in_databases']} "
        f"total_poses={report['total_indexed_poses']} passed={report['passed']}"
    )
    _log("[script] done")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

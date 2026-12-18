#!/usr/bin/env python3
"""Idempotent UE 5.8 Editor Python Audit & Scaffolder for the Phase B MetaHuman + GASP Animation Pipeline.

Usage inside UE 5.8 Editor (Linux/macOS/Win64):
    UnrealEditor-Cmd SpaceGame.uproject -run=pythonscript \
        -script=Tools/unreal/setup_metahuman_animation_pipeline.py

Usage offline (pure Python 3 pre-flight audit without Unreal Engine):
    python3 Tools/unreal/setup_metahuman_animation_pipeline.py --offline-audit

Behavior (100% idempotent, non-destructive):
  1. Audits SpaceGame.uproject enabled plugins against all 12 Phase B UE 5.8.4 Linux plugins
     defined in Content/Animation/SmartObjects/metahuman_anim_manifest.json.
  2. Scans /Game/Characters, /Game/MetaHumans, /Game/Animation/GASP, and all manifest target
     folders (via AssetRegistry inside UE Editor, or filesystem .uasset scan offline).
  3. Verifies IKRig, IKRetargeter, ControlRig, AnimBP, PoseSearchSchema, PoseSearchDatabase,
     ChooserTable, ContextualAnimSceneAsset, and AnimMontage readiness against the manifest
     and Content/Animation/SmartObjects/prop_interaction_registry.json.
  4. When running inside UE 5.8 Editor with --create-folders, idempotently creates any missing
     /Game/Animation/* directory scaffolds so Epic Fab GASP / MetaHuman imports drop directly
     into their canonical paths without manual folder setup.
  5. Emits a clear actionable readiness & coverage report (and optional JSON report).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

try:
    import unreal  # type: ignore[import-not-found]

    HAS_UNREAL = True
except ImportError:
    unreal = None
    HAS_UNREAL = False


REPO_ROOT = Path(__file__).resolve().parents[2]
UPROJECT_PATH = REPO_ROOT / "SpaceGame.uproject"
CONTENT_DIR = REPO_ROOT / "Content"
MANIFEST_PATH = CONTENT_DIR / "Animation" / "SmartObjects" / "metahuman_anim_manifest.json"
REGISTRY_PATH = CONTENT_DIR / "Animation" / "SmartObjects" / "prop_interaction_registry.json"
CAST_PATH = CONTENT_DIR / "MetaHumans" / "cast.json"

CORE_SCAN_ROOTS = (
    "/Game/Characters",
    "/Game/MetaHumans",
    "/Game/Animation/GASP",
    "/Game/Animation/MetaHuman",
    "/Game/Animation/Retargeting",
    "/Game/Animation/ControlRig",
    "/Game/Animation/Blueprints",
    "/Game/Animation/Contextual",
    "/Game/Animation/Montages/SmartObjects",
)

# Exact 14 canonical Phase B /Game/Animation/* staging directories.
CANONICAL_ANIMATION_FOLDERS: tuple[str, ...] = (
    "/Game/Animation/Blueprints",
    "/Game/Animation/Contextual",
    "/Game/Animation/ControlRig",
    "/Game/Animation/GASP",
    "/Game/Animation/GASP/Choosers",
    "/Game/Animation/GASP/Databases",
    "/Game/Animation/GASP/MotionMatching",
    "/Game/Animation/GASP/RawClips",
    "/Game/Animation/MetaHuman/Combat",
    "/Game/Animation/MetaHuman/FacialMoods",
    "/Game/Animation/MetaHuman/Locomotion",
    "/Game/Animation/MetaHuman/Retargeted",
    "/Game/Animation/Montages/SmartObjects",
    "/Game/Animation/Retargeting",
)

TRACKED_ASSET_CLASSES = (
    "IKRigDefinition",
    "IKRetargeter",
    "PoseSearchSchema",
    "PoseSearchDatabase",
    "ChooserTable",
    "ControlRigBlueprint",
    "ContextualAnimSceneAsset",
    "AnimBlueprint",
    "AnimMontage",
    "AnimSequence",
    "PoseAsset",
    "Skeleton",
    "SkeletalMesh",
)


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name, "").strip().lower()
    if not raw:
        return default
    return raw in ("1", "true", "yes", "on")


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


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def game_path_to_uasset(game_path: str, content_dir: Path = CONTENT_DIR) -> Path:
    """Converts '/Game/Foo/Bar.Bar' or '/Game/Foo/Bar' into '<Content>/Foo/Bar.uasset'."""
    rel = game_path.strip()
    if rel.startswith("/Game/"):
        rel = rel[len("/Game/"):]
    elif rel.startswith("/"):
        rel = rel.lstrip("/")
    if "." in rel.rsplit("/", 1)[-1]:
        rel = rel.rsplit(".", 1)[0]
    return content_dir / f"{rel}.uasset"


def asset_exists(game_path: str, content_dir: Path = CONTENT_DIR) -> bool:
    """Checks whether a /Game/... asset exists via UE EditorAssetLibrary or filesystem fallback."""
    if not game_path:
        return False
    pkg_path = game_path.split(".", 1)[0]
    if HAS_UNREAL:
        try:
            return bool(unreal.EditorAssetLibrary.does_asset_exist(pkg_path))
        except Exception:
            pass
    return game_path_to_uasset(pkg_path, content_dir=content_dir).is_file()


def audit_uproject_plugins(
    uproject_doc: dict[str, Any],
    manifest_doc: dict[str, Any],
) -> dict[str, Any]:
    """Audits enabled plugins in SpaceGame.uproject against Phase B manifest requirements."""
    uproject_enabled: dict[str, bool] = {}
    for entry in uproject_doc.get("Plugins", []):
        name = str(entry.get("Name", "")).strip()
        if name:
            uproject_enabled[name] = bool(entry.get("Enabled", False))

    required_specs = manifest_doc.get("uproject_plugins", {}).get("required_for_phase_b_linux_ue58", [])
    enabled_required: list[str] = []
    missing_required: list[dict[str, Any]] = []
    for spec in required_specs:
        pname = str(spec["name"])
        if uproject_enabled.get(pname, False):
            enabled_required.append(pname)
        else:
            missing_required.append(
                {
                    "name": pname,
                    "purpose": spec.get("purpose", ""),
                    "build_cs_module": spec.get("build_cs_module", ""),
                    "uproject_snippet": {
                        "Name": pname,
                        "Enabled": True,
                    },
                }
            )

    optional_crowd = manifest_doc.get("uproject_plugins", {}).get("optional_phase_b_crowd_plugins", [])
    crowd_status = {name: bool(uproject_enabled.get(name, False)) for name in optional_crowd}

    return {
        "uproject_enabled_total": sum(1 for v in uproject_enabled.values() if v),
        "uproject_enabled_names": sorted(k for k, v in uproject_enabled.items() if v),
        "phase_b_required_total": len(required_specs),
        "phase_b_required_enabled_count": len(enabled_required),
        "phase_b_required_enabled": enabled_required,
        "phase_b_required_missing_count": len(missing_required),
        "phase_b_required_missing": missing_required,
        "optional_crowd_plugins": crowd_status,
    }


def scan_game_content_roots(
    roots: tuple[str, ...] = CORE_SCAN_ROOTS,
    content_dir: Path = CONTENT_DIR,
) -> dict[str, Any]:
    """Scans canonical character/MetaHuman/GASP/animation folders using AssetRegistry or disk."""
    per_root_counts: dict[str, int] = {}
    class_counts: dict[str, int] = {cls: 0 for cls in TRACKED_ASSET_CLASSES}

    if HAS_UNREAL:
        try:
            registry = unreal.AssetRegistryHelpers.get_asset_registry()
        except Exception as exc:
            _warn(f"AssetRegistry unavailable ({exc}); falling back to offline filesystem scan.")
            registry = None
        if registry is not None:
            for root in roots:
                try:
                    assets = registry.get_assets_by_path(root, recursive=True) or []
                except Exception as exc:
                    _warn(f"AssetRegistry scan warning on {root}: {exc}")
                    assets = []
                per_root_counts[root] = len(assets)
                for asset_data in assets:
                    cls_name = ""
                    try:
                        if hasattr(asset_data, "asset_class_path"):
                            cls_name = str(asset_data.asset_class_path.asset_name)
                        elif hasattr(asset_data, "asset_class"):
                            cls_name = str(asset_data.asset_class)
                    except Exception:
                        cls_name = ""
                    if cls_name in class_counts:
                        class_counts[cls_name] += 1
        else:
            for root in roots:
                per_root_counts[root] = 0
    else:
        for root in roots:
            rel = root[len("/Game/"):] if root.startswith("/Game/") else root.lstrip("/")
            disk_dir = content_dir / rel
            if disk_dir.is_dir():
                uassets = list(disk_dir.rglob("*.uasset"))
                per_root_counts[root] = len(uassets)
                for ua in uassets:
                    stem = ua.stem
                    if stem.startswith(("IKR_", "IK_")):
                        class_counts["IKRigDefinition"] += 1
                    elif stem.startswith("RTG_"):
                        class_counts["IKRetargeter"] += 1
                    elif stem.startswith("PSS_"):
                        class_counts["PoseSearchSchema"] += 1
                    elif stem.startswith("PSD_"):
                        class_counts["PoseSearchDatabase"] += 1
                    elif stem.startswith("CHT_"):
                        class_counts["ChooserTable"] += 1
                    elif stem.startswith("CR_"):
                        class_counts["ControlRigBlueprint"] += 1
                    elif stem.startswith("CA_"):
                        class_counts["ContextualAnimSceneAsset"] += 1
                    elif stem.startswith("ABP_"):
                        class_counts["AnimBlueprint"] += 1
                    elif stem.startswith("PA_"):
                        class_counts["PoseAsset"] += 1
                    elif stem.startswith("AM_") or stem.endswith("_Montage"):
                        class_counts["AnimMontage"] += 1
                    elif stem.startswith(("MM_", "MF_", "A_", "MH_")):
                        class_counts["AnimSequence"] += 1
                    elif stem.startswith("SKM_"):
                        class_counts["SkeletalMesh"] += 1
                    elif stem.startswith("SK_") or "skel" in stem.lower():
                        class_counts["Skeleton"] += 1
            else:
                per_root_counts[root] = 0

    return {
        "scan_mode": "unreal_asset_registry" if HAS_UNREAL else "offline_filesystem",
        "per_root_asset_counts": per_root_counts,
        "tracked_class_counts": class_counts,
    }


def audit_manifest_readiness(
    manifest_doc: dict[str, Any],
    registry_doc: dict[str, Any],
    cast_doc: dict[str, Any] | None = None,
    content_dir: Path = CONTENT_DIR,
) -> dict[str, Any]:
    """Checks 1:1 coverage between prop_interaction_registry.json, cast.json, and manifest assets."""
    # 1. Verify every slot_kind in prop_interaction_registry.json has a recipe in the manifest.
    registry_slot_kinds: set[str] = set()
    for prop in registry_doc.get("props", []):
        for slot in prop.get("slots", []):
            sk = str(slot.get("slot_kind", "")).strip()
            if sk:
                registry_slot_kinds.add(sk)
    for tpl in registry_doc.get("ship_station_bindings", {}).get("slot_templates", {}).values():
        if isinstance(tpl, dict) and tpl.get("slot_kind"):
            registry_slot_kinds.add(str(tpl["slot_kind"]).strip())

    recipes = manifest_doc.get("slot_kind_recipes", {})
    missing_slot_kinds = sorted(k for k in registry_slot_kinds if k not in recipes)

    # 2. Check core skeleton / IKRig / IKRetargeter / ControlRig / AnimBP assets.
    pipe = manifest_doc.get("skeleton_and_retarget_pipeline", {})
    core_asset_keys = (
        "source_gasp_skeleton",
        "legacy_mannequin_skeleton",
        "target_metahuman_body_skeleton",
        "target_metahuman_face_skeleton",
        "ik_rig_source_gasp",
        "ik_rig_source_manny",
        "ik_rig_target_metahuman",
        "ik_retargeter_gasp_to_metahuman",
        "ik_retargeter_manny_to_metahuman",
        "control_rig_fbik",
        "body_anim_bp",
        "face_anim_bp",
    )
    core_assets_status: dict[str, dict[str, Any]] = {}
    for key in core_asset_keys:
        gpath = str(pipe.get(key, ""))
        core_assets_status[key] = {
            "path": gpath,
            "exists": asset_exists(gpath, content_dir=content_dir),
        }

    # 3. Check PoseSearchSchemas, PoseSearchDatabases, and ChooserTables referenced by the 16 overlays.
    overlays = manifest_doc.get("locomotion_and_combat_overlays", [])
    schemas = sorted({str(o.get("pose_search_schema", "")) for o in overlays if o.get("pose_search_schema")})
    databases = sorted({str(o.get("pose_search_database", "")) for o in overlays if o.get("pose_search_database")})
    choosers = sorted({str(o.get("chooser_table", "")) for o in overlays if o.get("chooser_table")})

    gasp_assets_status = {
        "pose_search_schemas": {p: asset_exists(p, content_dir=content_dir) for p in schemas},
        "pose_search_databases": {p: asset_exists(p, content_dir=content_dir) for p in databases},
        "chooser_tables": {p: asset_exists(p, content_dir=content_dir) for p in choosers},
    }

    # 4. Check ContextualAnimSceneAssets and SmartObject montages across all recipes.
    ca_paths: set[str] = set()
    montage_paths: set[str] = set()
    for recipe in recipes.values():
        for ca in recipe.get("contextual_anim_assets", []):
            ca_paths.add(str(ca))
        if recipe.get("entry_montage_asset"):
            montage_paths.add(str(recipe["entry_montage_asset"]))
        if recipe.get("exit_montage_asset"):
            montage_paths.add(str(recipe["exit_montage_asset"]))
        for lp in recipe.get("loop_pose_variants", []):
            montage_paths.add(str(lp))

    ca_present = sum(1 for p in ca_paths if asset_exists(p, content_dir=content_dir))
    montages_present = sum(1 for p in montage_paths if asset_exists(p, content_dir=content_dir))

    # 5. Check MetaHuman cast manifest (26 roles).
    cast_roles = cast_doc.get("roles", {}) if isinstance(cast_doc, dict) else {}
    built_roles_manifest = sum(1 for r in cast_roles.values() if isinstance(r, dict) and r.get("built"))
    built_roles_on_disk = sum(
        1
        for r in cast_roles.values()
        if isinstance(r, dict) and asset_exists(str(r.get("body", "")), content_dir=content_dir)
    )

    return {
        "registry_slot_kinds_total": len(registry_slot_kinds),
        "manifest_slot_kind_recipes_total": len(recipes),
        "missing_registry_slot_kinds": missing_slot_kinds,
        "overlays_total": len(overlays),
        "mood_presets_total": len(manifest_doc.get("conversation_mood_presets", {})),
        "core_assets": core_assets_status,
        "core_assets_present": sum(1 for v in core_assets_status.values() if v["exists"]),
        "core_assets_total": len(core_assets_status),
        "gasp_assets": gasp_assets_status,
        "pose_search_schemas_present": sum(1 for ok in gasp_assets_status["pose_search_schemas"].values() if ok),
        "pose_search_schemas_total": len(schemas),
        "pose_search_databases_present": sum(1 for ok in gasp_assets_status["pose_search_databases"].values() if ok),
        "pose_search_databases_total": len(databases),
        "chooser_tables_present": sum(1 for ok in gasp_assets_status["chooser_tables"].values() if ok),
        "chooser_tables_total": len(choosers),
        "contextual_anim_assets_present": ca_present,
        "contextual_anim_assets_total": len(ca_paths),
        "smart_object_montages_present": montages_present,
        "smart_object_montages_total": len(montage_paths),
        "metahuman_cast_roles_total": len(cast_roles),
        "metahuman_cast_built_in_manifest": built_roles_manifest,
        "metahuman_cast_bodies_present": built_roles_on_disk,
    }


def scaffold_ue_directories(manifest_doc: dict[str, Any]) -> dict[str, Any]:
    """Idempotently creates all 14 canonical /Game/Animation/* folders inside UE 5.8 Editor (no-op offline)."""
    created: list[str] = []
    already_existed: list[str] = []
    skipped_offline: list[str] = []
    failed: list[str] = []

    pipe = manifest_doc.get("skeleton_and_retarget_pipeline", {})
    fab_roots = pipe.get("epic_fab_import_roots", {})
    target_dirs = sorted(
        {
            *CANONICAL_ANIMATION_FOLDERS,
            *(str(v) for v in fab_roots.values() if isinstance(v, str) and v.startswith("/Game/")),
        }
    )

    if not HAS_UNREAL:
        skipped_offline.extend(target_dirs)
        return {
            "target_count": len(target_dirs),
            "target_dirs": target_dirs,
            "created": created,
            "already_existed": already_existed,
            "skipped_offline": skipped_offline,
            "failed": failed,
        }

    eal = getattr(unreal, "EditorAssetLibrary", None)
    if eal is None:
        _warn("unreal.EditorAssetLibrary unavailable; skipping folder scaffolding.")
        failed.extend(target_dirs)
        return {
            "target_count": len(target_dirs),
            "target_dirs": target_dirs,
            "created": created,
            "already_existed": already_existed,
            "skipped_offline": skipped_offline,
            "failed": failed,
        }

    for gdir in target_dirs:
        try:
            if hasattr(eal, "does_directory_exist") and eal.does_directory_exist(gdir):
                already_existed.append(gdir)
            elif hasattr(eal, "make_directory") and eal.make_directory(gdir):
                created.append(gdir)
            else:
                # Re-check in case make_directory returned False on an already-present disk directory.
                if hasattr(eal, "does_directory_exist") and eal.does_directory_exist(gdir):
                    already_existed.append(gdir)
                else:
                    failed.append(gdir)
        except Exception as exc:
            _warn(f"Directory scaffold warning for {gdir}: {exc}")
            failed.append(gdir)

    return {
        "target_count": len(target_dirs),
        "target_dirs": target_dirs,
        "created": created,
        "already_existed": already_existed,
        "skipped_offline": skipped_offline,
        "failed": failed,
    }


def run_pipeline_audit(
    *,
    uproject_path: Path = UPROJECT_PATH,
    manifest_path: Path = MANIFEST_PATH,
    registry_path: Path = REGISTRY_PATH,
    cast_path: Path = CAST_PATH,
    content_dir: Path = CONTENT_DIR,
    create_folders: bool = False,
) -> dict[str, Any]:
    """Runs the complete MetaHuman + GASP animation pipeline readiness audit."""
    uproject_doc = _load_json(uproject_path)
    manifest_doc = _load_json(manifest_path)
    registry_doc = _load_json(registry_path)
    cast_doc = _load_json(cast_path) if cast_path.is_file() else {}

    plugin_report = audit_uproject_plugins(uproject_doc, manifest_doc)
    scan_report = scan_game_content_roots(content_dir=content_dir)
    readiness_report = audit_manifest_readiness(
        manifest_doc,
        registry_doc,
        cast_doc=cast_doc,
        content_dir=content_dir,
    )
    scaffold_report = (
        scaffold_ue_directories(manifest_doc)
        if create_folders
        else {"created": [], "already_existed": [], "skipped_offline": []}
    )

    return {
        "schema": "spacegame_metahuman_anim_audit_report_v1",
        "engine_runtime": "ue5_editor_python" if HAS_UNREAL else "offline_python3",
        "manifest_version": manifest_doc.get("version", "unknown"),
        "plugins": plugin_report,
        "content_scan": scan_report,
        "readiness": readiness_report,
        "scaffolding": scaffold_report,
    }


def print_actionable_report(report: dict[str, Any]) -> None:
    """Prints a concise, operator-friendly Phase B MetaHuman + GASP readiness report."""
    plug = report["plugins"]
    scan = report["content_scan"]
    rdy = report["readiness"]
    scaf = report["scaffolding"]

    _log("=== SpaceGame Phase B MetaHuman + GASP Animation Pipeline Audit ===")
    _log(f"Mode: {report['engine_runtime']} | Manifest v{report['manifest_version']}")
    _log(
        f"[Plugins] SpaceGame.uproject enabled: {plug['uproject_enabled_total']} | "
        f"Phase B required enabled: {plug['phase_b_required_enabled_count']}/{plug['phase_b_required_total']}"
    )
    if plug["phase_b_required_missing"]:
        missing_names = [m["name"] for m in plug["phase_b_required_missing"]]
        _log(f"  -> Missing Phase B plugins to enable in SpaceGame.uproject: {', '.join(missing_names)}")

    _log(
        f"[Registry Parity] Slot kinds covered: "
        f"{rdy['registry_slot_kinds_total'] - len(rdy['missing_registry_slot_kinds'])}/"
        f"{rdy['registry_slot_kinds_total']} "
        f"(recipes={rdy['manifest_slot_kind_recipes_total']}, "
        f"overlays={rdy['overlays_total']}, moods={rdy['mood_presets_total']})"
    )
    if rdy["missing_registry_slot_kinds"]:
        _log(f"  -> MISSING slot_kinds: {', '.join(rdy['missing_registry_slot_kinds'])}")

    _log(
        f"[MetaHuman Cast] Roles in cast.json: {rdy['metahuman_cast_roles_total']} "
        f"(built_flag={rdy['metahuman_cast_built_in_manifest']}, bodies_present={rdy['metahuman_cast_bodies_present']})"
    )
    _log(
        f"[Rig / Retarget / ControlRig / AnimBP] Present: "
        f"{rdy['core_assets_present']}/{rdy['core_assets_total']}"
    )
    _log(
        f"[GASP Motion Matching] Schemas: {rdy['pose_search_schemas_present']}/{rdy['pose_search_schemas_total']} | "
        f"Databases: {rdy['pose_search_databases_present']}/{rdy['pose_search_databases_total']} | "
        f"Choosers: {rdy['chooser_tables_present']}/{rdy['chooser_tables_total']}"
    )
    _log(
        f"[Smart-Object Assets] ContextualAnims: "
        f"{rdy['contextual_anim_assets_present']}/{rdy['contextual_anim_assets_total']} | "
        f"Montages: {rdy['smart_object_montages_present']}/{rdy['smart_object_montages_total']}"
    )

    root_summary = ", ".join(f"{k}={v}" for k, v in scan["per_root_asset_counts"].items())
    _log(f"[Content Scan ({scan['scan_mode']})] {root_summary}")

    if scaf["created"]:
        _log(f"[Scaffold] Created {len(scaf['created'])} /Game/Animation directories: {', '.join(scaf['created'])}")
    elif scaf["already_existed"]:
        _log(f"[Scaffold] All {len(scaf['already_existed'])} /Game/Animation directories already exist (idempotent).")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Audit and scaffold the UE 5.8 Phase B MetaHuman + GASP animation pipeline."
    )
    parser.add_argument(
        "--offline-audit",
        action="store_true",
        help="Run read-only pre-flight audit without requiring Unreal Editor (env: SPACEGAME_OFFLINE_AUDIT=1).",
    )
    parser.add_argument(
        "--create-folders",
        action="store_true",
        help="When running inside UE 5.8 Editor, idempotently create all 14 canonical /Game/Animation/* folders (env: SPACEGAME_CREATE_FOLDERS=1).",
    )
    parser.add_argument(
        "--json-out",
        "--out",
        dest="json_out",
        type=Path,
        default=None,
        help="Optional path to write the structured JSON audit report (env: SPACEGAME_JSON_OUT).",
    )
    args, _unknown = parser.parse_known_args(argv)

    env_offline = _env_bool("SPACEGAME_OFFLINE_AUDIT", False)
    env_create = _env_bool("SPACEGAME_CREATE_FOLDERS", False)
    env_json_out = os.environ.get("SPACEGAME_JSON_OUT", "").strip()

    offline_audit = bool(args.offline_audit or env_offline)
    should_create = bool(args.create_folders or env_create or (HAS_UNREAL and not offline_audit))
    report = run_pipeline_audit(create_folders=should_create)
    print_actionable_report(report)

    out_path = args.json_out or (Path(env_json_out) if env_json_out else None)
    if out_path is None and HAS_UNREAL:
        out_path = REPO_ROOT / "Saved" / "Reports" / "metahuman_anim_pipeline_audit.json"
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        _log(f"[Report] Wrote JSON audit report to {out_path}")

    # Return non-zero only if manifest itself is missing required prop_interaction_registry slot kinds.
    if report["readiness"]["missing_registry_slot_kinds"]:
        return 1
    _log("[script] done")
    return 0


if __name__ == "__main__":
    _rc = main()
    if not HAS_UNREAL:
        sys.exit(_rc)

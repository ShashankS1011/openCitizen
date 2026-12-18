#!/usr/bin/env python3
"""Phase B One-Command UE 5.8.4 Plugin & GASP Asset Staging Preflight Tool.

`Tools/unreal/stage_phase_b_metahuman_plugins.py`

Deterministic, idempotent dry-run / apply tool for activating the 12 Phase B UE 5.8.4 Linux
MetaHuman + GASP animation plugins and runtime C++ modules defined in
`Content/Animation/SmartObjects/metahuman_anim_manifest.json`.

Usage:
    # Safe default: dry-run patch preview + Content staging audit (zero repo modifications!)
    python3 Tools/unreal/stage_phase_b_metahuman_plugins.py --dry-run

    # Verify which .uplugin files exist inside an Unreal Engine 5.8 installation (e.g. AWS):
    python3 Tools/unreal/stage_phase_b_metahuman_plugins.py --dry-run \
        --check-engine-plugins /mnt/ue58/home/ubuntu/UnrealEngine/Engine/Plugins

    # Apply deterministic idempotent patch to SpaceGame.uproject & SpaceGame.Build.cs:
    python3 Tools/unreal/stage_phase_b_metahuman_plugins.py --apply
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_UPROJECT = REPO_ROOT / "SpaceGame.uproject"
DEFAULT_BUILD_CS = REPO_ROOT / "Source" / "SpaceGame" / "SpaceGame.Build.cs"
DEFAULT_CONTENT_DIR = REPO_ROOT / "Content"
DEFAULT_MANIFEST = DEFAULT_CONTENT_DIR / "Animation" / "SmartObjects" / "metahuman_anim_manifest.json"
DEFAULT_REPORT = REPO_ROOT / "Saved" / "Reports" / "phase_b_plugin_preflight.json"

PHASE_B_BLOCK_MARKER = "// Phase B MetaHuman + GASP runtime animation modules"

EXTRA_RUNTIME_BUILD_MODULES: tuple[str, ...] = ("GameplayTags",)

CANONICAL_STAGING_DIRS: tuple[str, ...] = (
    "/Game/Animation/GASP",
    "/Game/Animation/GASP/RawClips",
    "/Game/Animation/GASP/MotionMatching",
    "/Game/Animation/GASP/Databases",
    "/Game/Animation/GASP/Choosers",
    "/Game/Animation/MetaHuman/Locomotion",
    "/Game/Animation/MetaHuman/Retargeted",
    "/Game/Animation/MetaHuman/Combat",
    "/Game/Animation/MetaHuman/FacialMoods",
    "/Game/Animation/Retargeting",
    "/Game/Animation/ControlRig",
    "/Game/Animation/Blueprints",
    "/Game/Animation/Contextual",
    "/Game/Animation/Montages/SmartObjects",
)


def load_phase_b_requirements(manifest_path: Path = DEFAULT_MANIFEST) -> tuple[list[dict[str, Any]], list[str]]:
    """Loads the 12 required UE 5.8.4 Linux plugins and their runtime Build.cs modules from manifest."""
    doc = json.loads(manifest_path.read_text(encoding="utf-8"))
    req_plugins = list(doc.get("uproject_plugins", {}).get("required_for_phase_b_linux_ue58", []))
    modules: list[str] = []
    seen: set[str] = set()
    for p in req_plugins:
        mod = str(p.get("build_cs_module", "")).strip()
        if mod and mod not in seen:
            modules.append(mod)
            seen.add(mod)
    for extra in EXTRA_RUNTIME_BUILD_MODULES:
        if extra not in seen:
            modules.append(extra)
            seen.add(extra)
    return req_plugins, modules


def compute_uproject_patch(
    uproject_path: Path,
    required_plugins: list[dict[str, Any]],
) -> dict[str, Any]:
    """Computes an exact, idempotent patch for SpaceGame.uproject without disturbing existing plugins."""
    original_text = uproject_path.read_text(encoding="utf-8")
    doc = json.loads(original_text)
    plugins = list(doc.get("Plugins", []))

    by_name: dict[str, dict[str, Any]] = {}
    for entry in plugins:
        name = str(entry.get("Name", "")).strip()
        if name:
            by_name[name] = entry

    already_enabled: list[str] = []
    to_enable_existing: list[str] = []
    to_add: list[str] = []

    for spec in required_plugins:
        pname = str(spec["name"])
        if pname in by_name:
            if bool(by_name[pname].get("Enabled", False)):
                already_enabled.append(pname)
            else:
                by_name[pname]["Enabled"] = True
                to_enable_existing.append(pname)
        else:
            new_entry = {"Name": pname, "Enabled": True}
            plugins.append(new_entry)
            by_name[pname] = new_entry
            to_add.append(pname)

    changed = bool(to_add or to_enable_existing)
    if not changed:
        patched_text = original_text
        diff_lines: list[str] = []
    else:
        doc["Plugins"] = plugins
        trailing_nl = "\n" if original_text.endswith("\n") else ""
        patched_text = json.dumps(doc, indent=2) + trailing_nl
        diff_lines = list(
            difflib.unified_diff(
                original_text.splitlines(keepends=True),
                patched_text.splitlines(keepends=True),
                fromfile=str(uproject_path.name),
                tofile=f"{uproject_path.name} (Phase B)",
            )
        )

    return {
        "path": str(uproject_path),
        "changed": changed,
        "required_count": len(required_plugins),
        "already_enabled": already_enabled,
        "to_enable_existing": to_enable_existing,
        "to_add": to_add,
        "patched_text": patched_text,
        "unified_diff": "".join(diff_lines),
    }


def _extract_runtime_build_modules(build_cs_text: str) -> set[str]:
    """Extracts quoted module names declared outside `if (Target.bBuildEditor)` blocks."""
    editor_idx = build_cs_text.find("Target.bBuildEditor")
    runtime_section = build_cs_text[:editor_idx] if editor_idx != -1 else build_cs_text
    return set(re.findall(r'"([A-Za-z0-9_]+)"', runtime_section))


def compute_build_cs_patch(
    build_cs_path: Path,
    required_modules: list[str],
) -> dict[str, Any]:
    """Computes an exact, idempotent patch adding missing Phase B runtime modules to SpaceGame.Build.cs."""
    original_text = build_cs_path.read_text(encoding="utf-8")
    existing_runtime = _extract_runtime_build_modules(original_text)

    already_present = [m for m in required_modules if m in existing_runtime]
    to_add = [m for m in required_modules if m not in existing_runtime]

    if not to_add:
        return {
            "path": str(build_cs_path),
            "changed": False,
            "required_count": len(required_modules),
            "already_present": already_present,
            "to_add": [],
            "patched_text": original_text,
            "unified_diff": "",
        }

    # Build a clean C# PrivateDependencyModuleNames block matching 4-space indentation.
    indent = "        "
    lines_block = [
        f"{indent}{PHASE_B_BLOCK_MARKER}",
        f"{indent}PrivateDependencyModuleNames.AddRange(new[]",
        f"{indent}{{",
    ]
    for idx, mod in enumerate(to_add):
        comma = "," if idx < len(to_add) - 1 else ""
        lines_block.append(f'{indent}    "{mod}"{comma}')
    lines_block.append(f"{indent}}});")
    insertion = "\n".join(lines_block) + "\n"

    # Insert deterministically right before `if (Target.bBuildEditor)` if present, else before closing method brace.
    editor_match = re.search(r"^[ \t]*if\s*\(\s*Target\.bBuildEditor\s*\)", original_text, flags=re.MULTILINE)
    if editor_match:
        pos = editor_match.start()
        patched_text = original_text[:pos] + insertion + original_text[pos:]
    else:
        # Fallback: insert after the last AddRange(...) statement.
        last_add = list(re.finditer(r"AddRange\([^;]*\);\s*\n?", original_text, flags=re.DOTALL))
        if last_add:
            pos = last_add[-1].end()
            prefix = original_text[:pos]
            if not prefix.endswith("\n"):
                prefix += "\n"
            patched_text = prefix + insertion + original_text[pos:]
        else:
            raise ValueError(f"Could not locate module AddRange or Target.bBuildEditor anchor in {build_cs_path}")

    diff_lines = list(
        difflib.unified_diff(
            original_text.splitlines(keepends=True),
            patched_text.splitlines(keepends=True),
            fromfile=str(build_cs_path.name),
            tofile=f"{build_cs_path.name} (Phase B)",
        )
    )
    return {
        "path": str(build_cs_path),
        "changed": True,
        "required_count": len(required_modules),
        "already_present": already_present,
        "to_add": to_add,
        "patched_text": patched_text,
        "unified_diff": "".join(diff_lines),
    }


def check_engine_plugins(
    ue_root_or_plugins: Path,
    required_plugins: list[dict[str, Any]],
) -> dict[str, Any]:
    """Scans an Unreal Engine installation or Engine/Plugins directory for each required `.uplugin`."""
    search_root = ue_root_or_plugins
    if (ue_root_or_plugins / "Engine" / "Plugins").is_dir():
        search_root = ue_root_or_plugins / "Engine" / "Plugins"

    if not search_root.is_dir():
        return {
            "checked": True,
            "search_root": str(search_root),
            "search_root_exists": False,
            "found_count": 0,
            "missing_count": len(required_plugins),
            "found_plugins": [],
            "missing_plugins": [str(p["name"]) for p in required_plugins],
            "details": {
                str(p["name"]): {"found": False, "uplugin_path": None, "status": "engine_root_not_found"}
                for p in required_plugins
            },
        }

    # Index all .uplugin files once (case-insensitive stem lookup).
    uplugin_index: dict[str, Path] = {}
    for up in search_root.rglob("*.uplugin"):
        uplugin_index[up.stem.lower()] = up

    found_plugins: list[str] = []
    missing_plugins: list[str] = []
    details: dict[str, dict[str, Any]] = {}
    for spec in required_plugins:
        pname = str(spec["name"])
        hit = uplugin_index.get(pname.lower())
        if hit is not None:
            found_plugins.append(pname)
            details[pname] = {
                "found": True,
                "uplugin_path": str(hit),
                "status": "built_in_engine",
            }
        else:
            missing_plugins.append(pname)
            details[pname] = {
                "found": False,
                "uplugin_path": None,
                "status": "missing_or_fab_install_required",
            }

    return {
        "checked": True,
        "search_root": str(search_root),
        "search_root_exists": True,
        "found_count": len(found_plugins),
        "missing_count": len(missing_plugins),
        "found_plugins": found_plugins,
        "missing_plugins": missing_plugins,
        "details": details,
    }


def audit_content_staging_layout(content_dir: Path = DEFAULT_CONTENT_DIR) -> dict[str, Any]:
    """Validates canonical GASP + MetaHuman Content staging directory structure on disk."""
    dirs_report: dict[str, dict[str, Any]] = {}
    existing_dirs = 0
    total_uassets = 0

    for gpath in CANONICAL_STAGING_DIRS:
        rel = gpath[len("/Game/"):] if gpath.startswith("/Game/") else gpath.lstrip("/")
        disk = content_dir / rel
        exists = disk.is_dir()
        uasset_cnt = sum(1 for _ in disk.rglob("*.uasset")) if exists else 0
        if exists:
            existing_dirs += 1
        total_uassets += uasset_cnt
        dirs_report[gpath] = {
            "disk_path": str(disk),
            "exists": exists,
            "uasset_count": uasset_cnt,
        }

    return {
        "content_dir": str(content_dir),
        "expected_dir_count": len(CANONICAL_STAGING_DIRS),
        "existing_dir_count": existing_dirs,
        "missing_dir_count": len(CANONICAL_STAGING_DIRS) - existing_dirs,
        "total_staged_uassets": total_uassets,
        "directories": dirs_report,
    }


def run_preflight(
    *,
    uproject_path: Path = DEFAULT_UPROJECT,
    build_cs_path: Path = DEFAULT_BUILD_CS,
    manifest_path: Path = DEFAULT_MANIFEST,
    content_dir: Path = DEFAULT_CONTENT_DIR,
    apply_changes: bool = False,
    engine_plugins_root: Path | None = None,
) -> dict[str, Any]:
    """Executes Phase B plugin & GASP staging preflight (or applies patches idempotently)."""
    required_plugins, required_modules = load_phase_b_requirements(manifest_path)

    uproj_patch = compute_uproject_patch(uproject_path, required_plugins)
    build_patch = compute_build_cs_patch(build_cs_path, required_modules)

    applied_files: list[str] = []
    if apply_changes:
        if uproj_patch["changed"]:
            uproject_path.write_text(uproj_patch["patched_text"], encoding="utf-8")
            applied_files.append(str(uproject_path))
        if build_patch["changed"]:
            build_cs_path.write_text(build_patch["patched_text"], encoding="utf-8")
            applied_files.append(str(build_cs_path))

    engine_check = (
        check_engine_plugins(engine_plugins_root, required_plugins)
        if engine_plugins_root is not None
        else {"checked": False}
    )
    staging = audit_content_staging_layout(content_dir=content_dir)

    # Strip full patched_text from report JSON (keep unified_diff concise & clean).
    uproj_summary = {k: v for k, v in uproj_patch.items() if k != "patched_text"}
    build_summary = {k: v for k, v in build_patch.items() if k != "patched_text"}

    return {
        "schema": "spacegame_phase_b_plugin_preflight_v1",
        "mode": "apply" if apply_changes else "dry_run",
        "applied_files": applied_files,
        "uproject_patch": uproj_summary,
        "build_cs_patch": build_summary,
        "engine_plugins_check": engine_check,
        "content_staging_layout": staging,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Phase B UE 5.8.4 MetaHuman + GASP plugin patcher & asset staging preflight."
    )
    mode_grp = parser.add_mutually_exclusive_group()
    mode_grp.add_argument(
        "--dry-run",
        action="store_true",
        help="Compute patch preview & preflight report without modifying repo files (default).",
    )
    mode_grp.add_argument(
        "--apply",
        action="store_true",
        help="Idempotently apply missing Phase B plugins/modules to SpaceGame.uproject & SpaceGame.Build.cs.",
    )
    parser.add_argument(
        "--check-engine-plugins",
        type=Path,
        default=None,
        help="Optional UE 5.8 root or Engine/Plugins directory to verify .uplugin availability on disk.",
    )
    parser.add_argument("--uproject", type=Path, default=DEFAULT_UPROJECT)
    parser.add_argument("--build-cs", type=Path, default=DEFAULT_BUILD_CS)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--content-dir", type=Path, default=DEFAULT_CONTENT_DIR)
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_REPORT,
        help="Output JSON preflight report path (default: Saved/Reports/phase_b_plugin_preflight.json).",
    )
    args = parser.parse_args(argv)

    apply_mode = bool(args.apply)
    report = run_preflight(
        uproject_path=args.uproject,
        build_cs_path=args.build_cs,
        manifest_path=args.manifest,
        content_dir=args.content_dir,
        apply_changes=apply_mode,
        engine_plugins_root=args.check_engine_plugins,
    )

    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    up = report["uproject_patch"]
    bc = report["build_cs_patch"]
    st = report["content_staging_layout"]
    ec = report["engine_plugins_check"]

    print("=== SpaceGame Phase B MetaHuman + GASP Plugin & Staging Preflight ===")
    print(f"  Mode          : {report['mode']}")
    print(
        f"  .uproject     : enabled={len(up['already_enabled'])}/{up['required_count']} | "
        f"to_add={len(up['to_add'])} | to_enable={len(up['to_enable_existing'])}"
    )
    print(
        f"  Build.cs      : present={len(bc['already_present'])}/{bc['required_count']} | "
        f"to_add={len(bc['to_add'])}"
    )
    if ec.get("checked"):
        print(
            f"  Engine .uplugin check ({ec['search_root']}): "
            f"found={ec['found_count']}/{up['required_count']} | missing={ec['missing_plugins']}"
        )
    print(
        f"  Content Stage : {st['existing_dir_count']}/{st['expected_dir_count']} canonical /Game/Animation/* dirs present "
        f"({st['total_staged_uassets']} .uassets)"
    )
    print(f"  Report        : {args.out}")

    # Return non-zero only if --check-engine-plugins was requested and required plugins were missing on disk.
    if ec.get("checked") and ec.get("missing_count", 0) > 0:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

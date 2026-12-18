#!/usr/bin/env python3
"""SpaceGame Build v0.1 — Linux Vulkan SM6 Standalone Packaging & Smoke-Test CLI.

Turnkey orchestrator for compiling, cooking, staging, packing, archiving, and
smoke-testing the standalone non-editor Linux Development build (`SpaceGame`)
on AWS Machine #1 (NVIDIA L4, Ubuntu 24.04, UE 5.8.4), ready for Sunshine /
Moonlight game streaming to Adam's Mac.

Reuses the same AWS EC2 state, SSH, and rsync conventions as `Tools/cloud_ue.py`
and `Tools/cloud_gpu.py`.

Examples:
    # 100% local validation (zero AWS / SSH calls):
    python3 Tools/build_v01_linux.py --check-only

    # Compile standalone non-editor SpaceGame Linux Development binary on AWS #1:
    python3 Tools/build_v01_linux.py --build-game

    # Cook, stage, pak, and archive Build v0.1 on AWS #1:
    python3 Tools/build_v01_linux.py --package

    # Headless offscreen 15s smoke-test of the archived binary with -NoNpcs:
    python3 Tools/build_v01_linux.py --smoke-test

    # Full turnkey pipeline in one invocation:
    python3 Tools/build_v01_linux.py --check-only --build-game --package --smoke-test
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "Tools"))

REMOTE_UE_ROOT = "/home/ubuntu/UnrealEngine"
REMOTE_BUILD_SH = f"{REMOTE_UE_ROOT}/Engine/Build/BatchFiles/Linux/Build.sh"
REMOTE_RUNUAT_SH = f"{REMOTE_UE_ROOT}/Engine/Build/BatchFiles/RunUAT.sh"
DEFAULT_ARCHIVE_DIR = "/mnt/ue58/Builds/SpaceGame_v0.1_Linux"

PACKAGING_SECTION = "/Script/UnrealEd.ProjectPackagingSettings"
GAME_MAPS_SECTION = "/Script/EngineSettings.GameMapsSettings"
RENDERER_SECTION = "/Script/Engine.RendererSettings"
LINUX_TARGET_SECTION = "/Script/LinuxTargetPlatform.LinuxTargetSettings"
SYSTEM_SETTINGS_SECTION = "SystemSettings"

# Fatal / regression patterns scanned in the packaged binary smoke-test log.
SMOKE_FATAL_PATTERNS: tuple[str, ...] = (
    "Fatal error",
    "Assertion failed",
    "SIGSEGV",
    "Segmentation fault",
    "Unhandled Exception",
    "Failed to compile Material",
    "missing usage flag",
)

SMOKE_MISSING_ASSET_PATTERNS: tuple[str, ...] = (
    "/Engine/BasicShapes/Cube",
    "Can't find file '/Game/",
    "Can't find file '/MetaHumanCrowdContent/",
    "Failed to find object 'StaticMesh /Game/",
    "Failed to find object 'SkeletalMesh /Game/",
    "Failed to find object 'Material",
    "[stamps] manifest not found",
    "[stamps] failed parsing manifest",
    "[biomes] failed parsing",
    "using built-in 15-biome defaults",
)

# Forbidden M1 Mac quality nerfs that must NEVER appear in LinuxEngine.ini or DefaultEngine.ini.
FORBIDDEN_M1_NERF_SETTINGS: dict[str, tuple[str, ...]] = {
    "r.Lumen.TraceMeshSDFs": ("0", "false"),
    "r.Nanite.ProjectEnabled": ("0", "false"),
    "r.Shadow.Virtual.Enable": ("0", "false"),
    "r.DynamicGlobalIlluminationMethod": ("0",),
    "r.ReflectionMethod": ("0",),
    "r.VolumetricFog": ("0", "false"),
}


@dataclass
class CheckReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    info: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


# ---------------------------------------------------------------------------
# UE5 INI & Source Static Analysis Helpers
# ---------------------------------------------------------------------------

def parse_ue_ini(path: Path) -> dict[str, list[tuple[str, str, str]]]:
    """Parses a UE5 .ini file preserving array prefixes (+, -, !, .) and order.

    Returns `{section_name: [(op, key, value), ...]}` where `op` is one of
    `""`, `"+"`, `"-"`, `"!"`, `"."`.
    """
    sections: dict[str, list[tuple[str, str, str]]] = {}
    current: str | None = None
    for lineno, raw_line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        line = raw_line.strip()
        if not line or line.startswith(";") or line.startswith("#"):
            continue
        if line.startswith("["):
            if not line.endswith("]"):
                raise ValueError(f"{path}:{lineno}: malformed INI section header: {line!r}")
            current = line[1:-1].strip()
            sections.setdefault(current, [])
            continue
        if current is None:
            raise ValueError(f"{path}:{lineno}: key/value outside any section: {line!r}")
        if "=" not in line:
            raise ValueError(f"{path}:{lineno}: missing '=' in INI line: {line!r}")
        lhs, rhs = line.split("=", 1)
        lhs = lhs.strip()
        rhs = rhs.strip()
        op = ""
        if lhs and lhs[0] in "+-!.":
            op = lhs[0]
            lhs = lhs[1:].strip()
        sections[current].append((op, lhs, rhs))
    return sections


def get_ini_scalar(sections: dict[str, list[tuple[str, str, str]]], section: str, key: str) -> str | None:
    """Returns the last scalar assignment for `key` in `section`, or None."""
    val: str | None = None
    for op, k, v in sections.get(section, []):
        if k == key and op in ("", "+"):
            val = v
    return val


def get_ini_struct_paths(
    sections: dict[str, list[tuple[str, str, str]]],
    section: str,
    key: str,
    field_name: str = "Path",
) -> list[str]:
    """Extracts `(FieldName="...")` values from UE5 INI array entries like `+DirectoriesToAlwaysCook=(Path="/Game/Art")`."""
    rx = re.compile(rf'\(\s*{re.escape(field_name)}\s*=\s*"([^"]*)"\s*\)')
    out: list[str] = []
    for op, k, v in sections.get(section, []):
        if k != key or op == "-":
            continue
        m = rx.match(v)
        if not m:
            raise ValueError(f"[{section}] {op}{k}={v!r} does not match ({field_name}=\"...\") syntax")
        out.append(m.group(1))
    return out


def resolve_ue_mount_to_disk(repo_root: Path, mount_path: str) -> Path | None:
    """Resolve a project, engine or plugin mount to its content directory."""
    norm = mount_path.strip().rstrip("/")
    if norm == "/Game":
        return repo_root / "Content"
    if norm.startswith("/Game/"):
        return repo_root / "Content" / norm[len("/Game/"):]
    if norm == "/Engine" or norm.startswith("/Engine/"):
        default_root = "/Users/Shared/Epic Games/UE_5.8" if sys.platform == "darwin" else REMOTE_UE_ROOT
        engine = Path(os.environ.get("UNREAL_ENGINE", default_root))
        return engine / "Engine" / "Content" / norm[len("/Engine/"):]
    if norm.startswith("/"):
        parts = [p for p in norm.split("/") if p]
        if parts:
            plugin_content = repo_root / "Plugins" / parts[0] / "Content"
            if len(parts) == 1:
                return plugin_content
            return plugin_content.joinpath(*parts[1:])
    return None


def extract_runtime_content_dir_subpaths(repo_root: Path) -> list[tuple[str, int, str]]:
    """Scans `Source/SpaceGame/` (excluding `Private/Tests/`) for `FPaths::ProjectContentDir()` reads.

    Returns `[(rel_source_path, lineno, first_subpath_token), ...]`.
    """
    src_root = repo_root / "Source" / "SpaceGame"
    results: list[tuple[str, int, str]] = []
    # Matches FPaths::ProjectContentDir() / TEXT("Places/...") or FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Animation"), TEXT("SmartObjects"), ...)
    rx_slash = re.compile(r'FPaths::ProjectContentDir\(\)\s*/\s*TEXT\("([^"]+)"\)')
    rx_combine = re.compile(
        r'FPaths::ProjectContentDir\(\)\s*,\s*TEXT\("([^"]+)"\)(?:\s*,\s*TEXT\("([^"]+)"\))?'
    )
    rx_dynamic = re.compile(r'FPaths::ProjectContentDir\(\)\s*/\s*([A-Za-z_][A-Za-z0-9_]*)')

    for f in sorted(list(src_root.rglob("*.cpp")) + list(src_root.rglob("*.h"))):
        rel = f.relative_to(repo_root).as_posix()
        if "/Tests/" in rel:
            continue
        lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
        for idx, line in enumerate(lines, 1):
            stripped = line.strip()
            if stripped.startswith("//") or stripped.startswith("*"):
                continue
            if "FPaths::ProjectContentDir()" not in line:
                continue
            window = " ".join(l.strip() for l in lines[idx - 1 : min(len(lines), idx + 2)])
            m = rx_slash.search(window)
            if m:
                results.append((rel, idx, m.group(1).strip("/")))
                continue
            m2 = rx_combine.search(window)
            if m2:
                parts = [m2.group(1).strip("/")]
                if m2.group(2):
                    parts.append(m2.group(2).strip("/"))
                results.append((rel, idx, "/".join(parts)))
                continue
            m3 = rx_dynamic.search(window)
            if m3:
                # Special known case: PlanetActor.cpp StampManifestSubpathForTerrain -> Terrain/Stamps/...
                if f.name == "PlanetActor.cpp" and m3.group(1) == "Subpath":
                    results.append((rel, idx, "Terrain/Stamps"))
                else:
                    results.append((rel, idx, f"<dynamic:{m3.group(1)}>"))
    return results


def is_subpath_covered(subpath: str, staged_dirs: list[str]) -> bool:
    """Returns True if `subpath` (relative to `Content/`) is inside any staged directory."""
    norm = subpath.strip("/").lower()
    for d in staged_dirs:
        dn = d.strip("/").lower()
        if norm == dn or norm.startswith(dn + "/"):
            return True
    return False


def scan_cpp_non_editor_guards(repo_root: Path) -> list[tuple[str, int, str]]:
    """Finds unguarded editor-only includes/APIs in `Source/SpaceGame/` & `Source/PlanetCore/`."""
    rx_bad = re.compile(
        r'#\s*include\s*"(?:AssetCompilingManager|ShaderCompiler|UnrealEd|Editor)\.h"'
        r'|\bGShaderCompilingManager\b'
        r'|\bFAssetCompilingManager\b'
        r'|\bGEditor\b'
    )
    findings: list[tuple[str, int, str]] = []
    for base in (repo_root / "Source" / "SpaceGame", repo_root / "Source" / "PlanetCore"):
        if not base.exists():
            continue
        for f in sorted(list(base.rglob("*.h")) + list(base.rglob("*.cpp"))):
            lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
            stack: list[list[bool]] = []
            for idx, line in enumerate(lines, 1):
                s = line.strip()
                if s.startswith("#"):
                    if re.match(r'#\s*(?:if|ifdef|ifndef)\b', s):
                        is_ed = bool(re.search(r'\bWITH_EDITOR\b|\bWITH_EDITORONLY_DATA\b', s)) and not re.search(
                            r'!\s*WITH_EDITOR|ifndef\s+WITH_EDITOR', s
                        )
                        stack.append([is_ed, False])
                    elif re.match(r'#\s*elif\b', s) and stack:
                        is_ed = bool(re.search(r'\bWITH_EDITOR\b|\bWITH_EDITORONLY_DATA\b', s)) and not re.search(
                            r'!\s*WITH_EDITOR', s
                        )
                        stack[-1][0] = is_ed
                    elif re.match(r'#\s*else\b', s) and stack:
                        stack[-1][1] = True
                    elif re.match(r'#\s*endif\b', s) and stack:
                        stack.pop()
                in_editor = any(st[0] and not st[1] for st in stack)
                if s.startswith("//") or s.startswith("*"):
                    continue
                if not in_editor and rx_bad.search(line):
                    findings.append((f.relative_to(repo_root).as_posix(), idx, s))
    return findings


# These large libraries and cinematic faces are installed on the Linux
# build machine. Only the Mac source mirror can defer their disk check.
CLOUD_ONLY_COOK_MOUNTS: frozenset[str] = frozenset({
    "/Game/BlackAlder",
    "/Game/MSPresets",
    *(f"/Game/Portraits/High/MHC_{role}/{part}"
      for role in ("dock_master", "mechanic", "pilot")
      for part in ("Face", "Grooms")),
}) if sys.platform == "darwin" else frozenset()


def run_local_checks(repo_root: Path = REPO_ROOT, *, strict_cpp: bool = False, skip_content_dirs: bool = False) -> CheckReport:
    """Runs complete local packaging manifest, INI, target, and uproject validation."""
    report = CheckReport()

    default_game = repo_root / "Config" / "DefaultGame.ini"
    default_engine = repo_root / "Config" / "DefaultEngine.ini"
    linux_engine = repo_root / "Config" / "Linux" / "LinuxEngine.ini"
    uproject = repo_root / "SpaceGame.uproject"
    game_target = repo_root / "Source" / "SpaceGame.Target.cs"

    for required in (default_game, default_engine, linux_engine, uproject, game_target):
        if not required.is_file():
            report.errors.append(f"Missing required project file: {required.relative_to(repo_root)}")
    if not report.ok:
        return report

    try:
        dg = parse_ue_ini(default_game)
        de = parse_ue_ini(default_engine)
        le = parse_ue_ini(linux_engine)
    except ValueError as exc:
        report.errors.append(f"INI parse error: {exc}")
        return report

    # 1. DefaultGame.ini packaging flags
    if PACKAGING_SECTION not in dg:
        report.errors.append(f"DefaultGame.ini missing [{PACKAGING_SECTION}] section")
        return report

    expected_flags = {
        "bCookAll": "false",
        "bCompressed": "true",
        "UsePakFile": "true",
    }
    for key, want in expected_flags.items():
        got = get_ini_scalar(dg, PACKAGING_SECTION, key)
        if got is None or got.lower() != want:
            report.errors.append(f"DefaultGame.ini [{PACKAGING_SECTION}] {key}={got!r} (expected {want!r})")

    # 2. MapsToCook matches DefaultEngine.ini GameDefaultMap
    default_map = get_ini_scalar(de, GAME_MAPS_SECTION, "GameDefaultMap")
    try:
        maps_to_cook = get_ini_struct_paths(dg, PACKAGING_SECTION, "MapsToCook", field_name="FilePath")
    except ValueError as exc:
        report.errors.append(str(exc))
        maps_to_cook = []
    if not default_map:
        report.errors.append("DefaultEngine.ini missing GameDefaultMap")
    elif default_map not in maps_to_cook:
        report.errors.append(
            f"DefaultGame.ini MapsToCook ({maps_to_cook}) does not include GameDefaultMap ({default_map!r})"
        )
    else:
        report.info.append(f"MapsToCook matches GameDefaultMap: {default_map}")

    # 3. DirectoriesToAlwaysCook existence & coverage
    try:
        cook_dirs = get_ini_struct_paths(dg, PACKAGING_SECTION, "DirectoriesToAlwaysCook", field_name="Path")
    except ValueError as exc:
        report.errors.append(str(exc))
        cook_dirs = []

    if not cook_dirs:
        report.errors.append("DefaultGame.ini has empty DirectoriesToAlwaysCook")
    for mount in cook_dirs:
        if skip_content_dirs:
            continue
        disk = resolve_ue_mount_to_disk(repo_root, mount)
        if disk is None or not disk.is_dir():
            if mount in CLOUD_ONLY_COOK_MOUNTS:
                report.info.append(f"Cloud-only cook mount deferred to Linux validation: {mount}")
                continue
            report.errors.append(f"DirectoriesToAlwaysCook entry does not exist on disk: {mount} -> {disk}")

    # Ensure /Game/Art (parent of /Game/Art/Orbital, Modular, Ships, Cities) is cooked
    if not any(d == "/Game/Art" or d == "/Game/Art/Orbital" for d in cook_dirs):
        report.errors.append("DirectoriesToAlwaysCook must cover /Game/Art (including /Game/Art/Orbital V6 stations)")
    report.info.append(f"DirectoriesToAlwaysCook validated: {len(cook_dirs)} directories")

    # 4. DirectoriesToAlwaysStageAsUFS & DirectoriesToAlwaysStageAsNonUFS
    try:
        ufs_dirs = get_ini_struct_paths(dg, PACKAGING_SECTION, "DirectoriesToAlwaysStageAsUFS", field_name="Path")
        non_ufs_dirs = get_ini_struct_paths(dg, PACKAGING_SECTION, "DirectoriesToAlwaysStageAsNonUFS", field_name="Path")
    except ValueError as exc:
        report.errors.append(str(exc))
        ufs_dirs, non_ufs_dirs = [], []

    for label, entries in (("DirectoriesToAlwaysStageAsUFS", ufs_dirs), ("DirectoriesToAlwaysStageAsNonUFS", non_ufs_dirs)):
        for rel_dir in entries:
            if rel_dir.startswith("/Game"):
                report.errors.append(f"{label} entry must be Content-relative (no /Game prefix): {rel_dir!r}")
                continue
            disk = repo_root / "Content" / rel_dir
            if not skip_content_dirs and not disk.is_dir():
                report.errors.append(f"{label} path does not exist on disk: Content/{rel_dir}")

    all_staged = ufs_dirs + non_ufs_dirs
    runtime_reads = extract_runtime_content_dir_subpaths(repo_root)
    for src_rel, lineno, subpath in runtime_reads:
        if subpath.startswith("<dynamic:"):
            report.warnings.append(f"Dynamic ProjectContentDir read in {src_rel}:{lineno}: {subpath}")
            continue
        if not is_subpath_covered(subpath, all_staged):
            report.errors.append(
                f"Runtime FPaths::ProjectContentDir() read not covered by staging: "
                f"{src_rel}:{lineno} -> Content/{subpath}"
            )

    # PlanetCore uses POSIX std::fopen on Terrain/Stamps and Data/Planets -> MUST be NonUFS loose files!
    for fopen_dir in ("Terrain/Stamps", "Data/Planets"):
        if not is_subpath_covered(fopen_dir, non_ufs_dirs):
            report.errors.append(
                f"PlanetCore std::fopen() directory Content/{fopen_dir} MUST be in DirectoriesToAlwaysStageAsNonUFS"
            )
    report.info.append(
        f"Staging validated: {len(ufs_dirs)} UFS dirs + {len(non_ufs_dirs)} NonUFS dirs "
        f"covering {len(runtime_reads)} runtime ProjectContentDir reads"
    )

    # 5. DefaultEngine.ini + LinuxEngine.ini Vulkan SM6, Lumen, Nanite, VSM, zero M1 Mac nerfs
    targeted_rhis = [v for op, k, v in de.get(LINUX_TARGET_SECTION, []) if k == "TargetedRHIs" and op != "-"]
    if "SF_VULKAN_SM6" not in targeted_rhis:
        report.errors.append("DefaultEngine.ini missing +TargetedRHIs=SF_VULKAN_SM6 in LinuxTargetSettings")
    if (get_ini_scalar(de, RENDERER_SECTION, "r.Nanite.ProjectEnabled") or "").lower() != "true":
        report.errors.append("DefaultEngine.ini r.Nanite.ProjectEnabled must be True")
    if (get_ini_scalar(de, RENDERER_SECTION, "r.Shadow.Virtual.Enable") or "") != "1":
        report.errors.append("DefaultEngine.ini r.Shadow.Virtual.Enable must be 1")
    if (get_ini_scalar(de, RENDERER_SECTION, "r.SkinCache.CompileShaders") or "").lower() != "true":
        report.errors.append("DefaultEngine.ini r.SkinCache.CompileShaders must be True (required for MetaHuman grooms)")

    for ini_name, parsed in (("DefaultEngine.ini", de), ("LinuxEngine.ini", le)):
        for sec_name in (RENDERER_SECTION, SYSTEM_SETTINGS_SECTION):
            for key, bad_vals in FORBIDDEN_M1_NERF_SETTINGS.items():
                got = get_ini_scalar(parsed, sec_name, key)
                if got is not None and got.lower() in bad_vals:
                    report.errors.append(f"M1 Mac nerf detected in {ini_name} [{sec_name}]: {key}={got}")
    # Linux inherits the project pool unless its platform config overrides it.
    pool_size = get_ini_scalar(le, SYSTEM_SETTINGS_SECTION, "r.Streaming.PoolSize")
    if pool_size is None:
        pool_size = get_ini_scalar(de, SYSTEM_SETTINGS_SECTION, "r.Streaming.PoolSize")
    if not pool_size or int(pool_size) < 4096:
        report.errors.append(f"Effective Linux texture pool below 4096 MiB: {pool_size!r}")
    report.info.append("Vulkan SM6, Lumen, Nanite, VSM, SkinCache, and zero M1 nerfs verified")

    # 6. SpaceGame.uproject & SpaceGame.Target.cs sanity
    uproj_data = json.loads(uproject.read_text(encoding="utf-8"))
    editor_only_plugins = {
        "PythonScriptPlugin",
        "EditorScriptingUtilities",
        "ProceduralVegetationEditor",
        "Fab",
        "MetaHumanCharacter",
    }
    for plug in uproj_data.get("Plugins", []):
        name = plug.get("Name", "")
        if name in editor_only_plugins and plug.get("Enabled", False):
            allow = plug.get("TargetAllowList", [])
            if allow != ["Editor"]:
                report.errors.append(
                    f"SpaceGame.uproject editor-only plugin {name!r} must have TargetAllowList=[\"Editor\"] (got {allow!r})"
                )
    target_txt = game_target.read_text(encoding="utf-8")
    if "TargetType.Game" not in target_txt or '"SpaceGame"' not in target_txt or '"PlanetCore"' not in target_txt:
        report.errors.append("SpaceGame.Target.cs must define TargetType.Game with PlanetCore + SpaceGame modules")

    # 7. Report any unguarded WITH_EDITOR C++ lines (warning by default, error with --strict-cpp)
    cpp_issues = scan_cpp_non_editor_guards(repo_root)
    if cpp_issues:
        msg = (
            f"Found {len(cpp_issues)} unguarded non-editor C++ lines "
            f"(AssetCompilingManager.h / ShaderCompiler.h / GShaderCompilingManager) across "
            f"{len({x[0] for x in cpp_issues})} files — apply #if WITH_EDITOR guards before --build-game"
        )
        if strict_cpp:
            report.errors.append(msg)
        else:
            report.warnings.append(msg)
    else:
        report.info.append("C++ non-editor #if WITH_EDITOR audit: 0 unguarded editor-only headers/APIs")

    return report


# ---------------------------------------------------------------------------
# Remote AWS Command Builders & Log Analysis (Pure, Testable)
# ---------------------------------------------------------------------------

def build_game_compile_command(remote_work: str, *, config: str = "Development") -> str:
    """Returns the remote `Build.sh` command to compile standalone `SpaceGame` Linux binary."""
    project = f"{remote_work.rstrip('/')}/SpaceGame.uproject"
    return (
        f"{shlex.quote(REMOTE_BUILD_SH)} SpaceGame Linux {shlex.quote(config)} "
        f"-Project={shlex.quote(project)} -WaitMutex -NoUBA -NoUBALocal"
    )


def build_uat_package_command(
    remote_work: str,
    archive_dir: str = DEFAULT_ARCHIVE_DIR,
    *,
    config: str = "Development",
    include_build: bool = True,
    extra_uat_args: list[str] | None = None,
) -> str:
    """Returns the remote `RunUAT.sh BuildCookRun` command for Linux Vulkan SM6 packaging."""
    project = f"{remote_work.rstrip('/')}/SpaceGame.uproject"
    parts = [
        shlex.quote(REMOTE_RUNUAT_SH),
        "BuildCookRun",
        f"-project={shlex.quote(project)}",
        "-noP4",
        "-platform=Linux",
        f"-clientconfig={shlex.quote(config)}",
        *(["-build"] if include_build else []),
        "-cook",
        "-stage",
        "-pak",
        "-archive",
        f"-archivedirectory={shlex.quote(archive_dir)}",
        "-unattended",
        "-utf8output",
    ]
    if extra_uat_args:
        parts.extend(shlex.quote(a) for a in extra_uat_args)
    return " ".join(parts)


def build_smoke_test_args(
    remote_log: str,
    *,
    res_x: int = 1280,
    res_y: int = 720,
    extra_flags: list[str] | None = None,
) -> list[str]:
    """Returns command-line flags for the headless offscreen packaged-binary smoke test."""
    args = [
        "-RenderOffScreen",
        "-vulkan",
        "-sm6",
        "-Windowed",
        "-ForceRes",
        f"-ResX={res_x}",
        f"-ResY={res_y}",
        "-Unattended",
        "-NoSound",
        "-NoSplash",
        "-NoNpcs",
        f"-AbsLog={remote_log}",
    ]
    if extra_flags:
        args.extend(extra_flags)
    return args


def analyze_smoke_test_log(log_text: str) -> tuple[bool, list[str]]:
    """Inspects a packaged Linux binary smoke-test log for fatal errors and missing-mesh fallbacks."""
    problems: list[str] = []
    if not log_text.strip():
        return False, ["Smoke-test log is empty (binary may have failed to start)"]

    for lineno, line in enumerate(log_text.splitlines(), 1):
        for pat in SMOKE_FATAL_PATTERNS:
            if pat in line:
                problems.append(f"L{lineno} [FATAL/{pat}]: {line.strip()[:240]}")
                break
        else:
            for pat in SMOKE_MISSING_ASSET_PATTERNS:
                if pat in line:
                    problems.append(f"L{lineno} [MISSING_ASSET/{pat}]: {line.strip()[:240]}")
                    break

    return len(problems) == 0, problems


# ---------------------------------------------------------------------------
# AWS Machine #1 Remote Execution Actions (Only Invoked When Flagged)
# ---------------------------------------------------------------------------

def _load_cloud_modules() -> tuple[Any, Any]:
    import cloud_gpu  # noqa: PLC0415
    import cloud_ue  # noqa: PLC0415
    return cloud_gpu, cloud_ue


def action_build_game(args: argparse.Namespace) -> int:
    cloud_gpu, cloud_ue = _load_cloud_modules()
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        cloud_ue._rsync_push(state, ip, ["SpaceGame.uproject", "Config", "Source"])
    remote_work = state["remote_work"].rstrip("/")
    cmd = build_game_compile_command(remote_work, config=args.config)
    print(f"[build_v01] Compiling SpaceGame Linux {args.config} on AWS Machine #1...", flush=True)
    t0 = time.time()
    rc = cloud_ue._ssh_stream(state, ip, cmd)
    print(f"[build_v01] Game compile {'SUCCEEDED' if rc == 0 else 'FAILED'} in {time.time() - t0:.1f}s")
    return rc


def action_package(args: argparse.Namespace) -> int:
    cloud_gpu, cloud_ue = _load_cloud_modules()
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        sync_paths = ["SpaceGame.uproject", "Config", "Source"]
        if not args.sync_code_only:
            sync_paths.append("Content")
            if (REPO_ROOT / "Plugins").is_dir():
                sync_paths.append("Plugins")
        cloud_ue._rsync_push(state, ip, sync_paths)

    remote_work = state["remote_work"].rstrip("/")
    archive_dir = args.archive_dir.rstrip("/")
    uat_cmd = build_uat_package_command(
        remote_work,
        archive_dir=archive_dir,
        config=args.config,
        include_build=not args.skip_uat_build,
    )
    print(f"[build_v01] Running RunUAT BuildCookRun -> {archive_dir} ...", flush=True)
    t0 = time.time()
    rc = cloud_ue._ssh_stream(state, ip, f"mkdir -p {shlex.quote(archive_dir)} && {uat_cmd}")
    print(f"[build_v01] RunUAT BuildCookRun {'SUCCEEDED' if rc == 0 else 'FAILED'} in {time.time() - t0:.1f}s")
    if rc == 0:
        cloud_ue._ssh_stream(
            state,
            ip,
            f"ls -lh {shlex.quote(archive_dir)}/Linux/ && "
            f"find {shlex.quote(archive_dir)}/Linux -maxdepth 4 \\( -name '*.pak' -o -name 'SpaceGame' \\) -exec ls -lh {{}} +",
        )
    return rc


def action_smoke_test(args: argparse.Namespace) -> int:
    cloud_gpu, cloud_ue = _load_cloud_modules()
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    remote_work = state["remote_work"].rstrip("/")
    archive_dir = args.archive_dir.rstrip("/")
    remote_log = f"{remote_work}/Saved/Logs/v01_smoke_test.log"
    remote_stdout = f"{remote_work}/Saved/Logs/v01_smoke_test.stdout.log"
    extra_flags = shlex.split(args.extra_flags) if args.extra_flags else []
    smoke_args = build_smoke_test_args(remote_log, extra_flags=extra_flags)

    # Locate the packaged Linux binary inside archive_dir/Linux
    binary_candidates = [
        f"{archive_dir}/Linux/SpaceGame/Binaries/Linux/SpaceGame",
        f"{archive_dir}/Linux/SpaceGame.sh",
    ]
    py_runner = f"""
import os, signal, subprocess, sys, time
from pathlib import Path

candidates = {binary_candidates!r}
binary = next((c for c in candidates if Path(c).is_file()), None)
if not binary:
    print(f"[smoke] ERROR: packaged binary not found in {{candidates}}", file=sys.stderr)
    sys.exit(2)

log = Path({remote_log!r})
stdout_path = Path({remote_stdout!r})
log.parent.mkdir(parents=True, exist_ok=True)
log.unlink(missing_ok=True)

cmd = [binary, *{smoke_args!r}]
print(f"[smoke] Launching: {{' '.join(cmd)}}", flush=True)
t0 = time.time()
with stdout_path.open("w") as sf:
    p = subprocess.Popen(cmd, stdout=sf, stderr=subprocess.STDOUT)

duration = {int(args.smoke_seconds)}
early_exit = None
while time.time() - t0 < duration:
    rc = p.poll()
    if rc is not None:
        early_exit = rc
        break
    time.sleep(0.5)

if p.poll() is None:
    p.terminate()
    try:
        p.wait(timeout=5)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait()
    print(f"[smoke] Survived full {{duration}}s cleanly (terminated gracefully)", flush=True)
else:
    print(f"[smoke] Process exited early after {{time.time() - t0:.1f}}s with rc={{early_exit}}", flush=True)
    if early_exit != 0:
        sys.exit(3)
"""
    env_exports = [
        "if [ -f /etc/vulkan/icd.d/nvidia_icd.json ]; then export VK_ICD_FILENAMES=/etc/vulkan/icd.d/nvidia_icd.json VK_DRIVER_FILES=/etc/vulkan/icd.d/nvidia_icd.json; elif [ -f /usr/share/vulkan/icd.d/nvidia_icd.json ]; then export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/nvidia_icd.json VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.json; fi",
        "export __NV_PRIME_RENDER_OFFLOAD=1",
        "export __GLX_VENDOR_LIBRARY_NAME=nvidia",
    ]
    remote_cmd = " && ".join(env_exports) + f" && python3 -c {shlex.quote(py_runner)}"

    print(f"[build_v01] Running {args.smoke_seconds}s headless smoke test (-NoNpcs) on AWS Machine #1...", flush=True)
    run_rc = cloud_ue._ssh_stream(state, ip, remote_cmd)

    local_logs = REPO_ROOT / "Saved" / "Logs"
    local_logs.mkdir(parents=True, exist_ok=True)
    local_log = local_logs / "v01_smoke_test.log"
    local_log.unlink(missing_ok=True)
    rsh = cloud_gpu.ssh_rsh_string(state)
    subprocess.run(
        ["rsync", "-az", "-e", rsh, f"{cloud_gpu.ssh_target(state, ip)}:{remote_log}", str(local_log)],
        capture_output=True,
    )
    log_text = local_log.read_text(encoding="utf-8", errors="replace") if local_log.exists() else ""
    ok, problems = analyze_smoke_test_log(log_text)
    for item in problems[:20]:
        print(f"  PROBLEM: {item}")
    passed = ok and run_rc == 0
    print(
        f"[build_v01] Smoke test {'PASSED' if passed else 'FAILED'} "
        f"(rc={run_rc}, problems={len(problems)}, log={local_log.relative_to(REPO_ROOT)})"
    )
    return 0 if passed else 1


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="SpaceGame Build v0.1 Linux Vulkan SM6 packaging & smoke-test CLI."
    )
    parser.add_argument("--check-only", action="store_true", help="Run local packaging manifest & INI validation (no AWS/SSH)")
    parser.add_argument("--build-game", action="store_true", help="Compile standalone SpaceGame Linux Development binary on AWS #1")
    parser.add_argument("--package", action="store_true", help="Run RunUAT.sh BuildCookRun (-cook -stage -pak -archive) on AWS #1")
    parser.add_argument("--smoke-test", action="store_true", help="Launch archived Linux binary headless for 15s with -NoNpcs and verify 0 fatals/missing meshes")
    parser.add_argument("--strict-cpp", action="store_true", help="Fail --check-only if unguarded WITH_EDITOR C++ lines remain")
    parser.add_argument("--skip-content-dirs", action="store_true", help="Skip binary Content/ directory presence checks (for lightweight CI clones)")
    parser.add_argument("--config", default="Development", choices=("Development", "DebugGame", "Shipping"), help="Build configuration (default: Development)")
    parser.add_argument("--archive-dir", default=DEFAULT_ARCHIVE_DIR, help=f"Remote archive directory (default: {DEFAULT_ARCHIVE_DIR})")
    parser.add_argument("--no-sync", action="store_true", help="Skip rsync upload before remote build/package")
    parser.add_argument("--sync-code-only", action="store_true", help="During --package, sync only uproject/Config/Source (assume Content already synced)")
    parser.add_argument("--skip-uat-build", action="store_true", help="Omit -build from RunUAT.sh BuildCookRun (reuse --build-game output)")
    parser.add_argument("--smoke-seconds", type=int, default=15, help="Duration of headless smoke test in seconds (default: 15)")
    parser.add_argument("--extra-flags", default="", help="Extra UE command-line flags appended to --smoke-test")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    if not any((args.check_only, args.build_game, args.package, args.smoke_test)):
        parser.print_help()
        return 2

    if args.check_only:
        report = run_local_checks(REPO_ROOT, strict_cpp=args.strict_cpp, skip_content_dirs=args.skip_content_dirs)
        for line in report.info:
            print(f"[check] OK: {line}")
        for line in report.warnings:
            print(f"[check] WARN: {line}")
        for line in report.errors:
            print(f"[check] ERROR: {line}", file=sys.stderr)
        if not report.ok:
            print(f"[build_v01] Local check FAILED ({len(report.errors)} errors).", file=sys.stderr)
            return 1
        print(f"[build_v01] Local check PASSED ({len(report.warnings)} warnings).")

    if args.build_game:
        rc = action_build_game(args)
        if rc != 0:
            return rc

    if args.package:
        rc = action_package(args)
        if rc != 0:
            return rc

    if args.smoke_test:
        rc = action_smoke_test(args)
        if rc != 0:
            return rc

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

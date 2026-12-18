#!/usr/bin/env python3
"""SpaceGame AWS NVIDIA L4 Headless Unreal Engine 5.8.4 (Linux Vulkan SM6) CLI.

Offloads Unreal Engine 5.8 builds, automation tests, Python asset imports/remaps,
and full SM6 Nanite + Lumen offscreen screenshot showcases to the 500 GB persistent
AWS NVIDIA L4 workstation (`i-0a6fc01b4ea980621`), keeping 0% Mac CPU/GPU load and
ZERO Mac window pop-ups.

Examples:
    python3 Tools/cloud_ue.py sync --all
    python3 Tools/cloud_ue.py build
    python3 Tools/cloud_ue.py test
    python3 Tools/cloud_ue.py arden_showcase
    python3 Tools/cloud_ue.py ship_interior_showcase
    python3 Tools/cloud_ue.py city_interior_showcase
    python3 Tools/cloud_ue.py meridian_live_showcase
    python3 Tools/cloud_ue.py mos_karran_live_showcase
    python3 Tools/cloud_ue.py kharis_outpost_showcase
    python3 Tools/cloud_ue.py import_kits megacity_industrial_v1,shanty_v2,shanty_modular
    python3 Tools/cloud_ue.py vista arden --fast
    python3 Tools/cloud_ue.py vista arden --fast --extra "-NoLidarStamps" --shot-prefix vista_nolida_
    python3 Tools/cloud_ue.py remap groundworks_kit,urban_street_kit
    python3 Tools/cloud_ue.py script Tools/unreal/tiered_materials.py --pull-content Content/Materials
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "Tools"))

import cloud_gpu  # noqa: E402

REMOTE_UE_ROOT = "/home/ubuntu/UnrealEngine"
REMOTE_EDITOR = f"{REMOTE_UE_ROOT}/Engine/Binaries/Linux/UnrealEditor"
REMOTE_EDITOR_CMD = f"{REMOTE_UE_ROOT}/Engine/Binaries/Linux/UnrealEditor-Cmd"
REMOTE_BUILD_SH = f"{REMOTE_UE_ROOT}/Engine/Build/BatchFiles/Linux/Build.sh"

TROUBLE = (
    "Failed to compile Material",
    "missing usage flag",
    "Fatal error",
    "Assertion failed",
    "[content] failed",
    "Python script executed with errors",
)


def _rsync_push(state: dict, ip: str, rel_paths: list[str], *, delete: bool = False) -> None:
    remote_work = state["remote_work"].rstrip("/")
    rsh = cloud_gpu.ssh_rsh_string(state)
    valid = []
    for rp in rel_paths:
        norm = cloud_gpu.normalize_relpath(rp)
        if (REPO_ROOT / norm).exists():
            valid.append(norm)
    if not valid:
        return
    print(f"[cloud_ue] Syncing -> AWS: {', '.join(valid)}", flush=True)
    for norm in valid:
        local_path = REPO_ROOT / norm
        if local_path.is_dir():
            remote_dir = f"{remote_work}/{norm.rstrip('/')}"
            cloud_gpu.run_ssh_capture(state, ip, f"mkdir -p {shlex.quote(remote_dir)}", timeout=15)
            src = str(local_path) + "/"
            dst = f"{cloud_gpu.ssh_target(state, ip)}:{remote_dir}/"
        else:
            remote_parent = f"{remote_work}/{Path(norm).parent.as_posix()}"
            cloud_gpu.run_ssh_capture(state, ip, f"mkdir -p {shlex.quote(remote_parent)}", timeout=15)
            src = str(local_path)
            dst = f"{cloud_gpu.ssh_target(state, ip)}:{remote_work}/{norm}"
        cmd = [
            "rsync",
            "-az",
            "--exclude", ".DS_Store",
            "--exclude", "__pycache__/",
            "--exclude", "*.pyc",
            *(["--delete"] if delete else []),
            "-e", rsh,
            src,
            dst,
        ]
        proc = subprocess.run(cmd, cwd=REPO_ROOT)
        if proc.returncode != 0:
            raise RuntimeError(f"rsync push failed (exit {proc.returncode}) for {norm}")


def _rsync_pull(state: dict, ip: str, rel_path: str, *, include_glob: str | None = None) -> None:
    remote_work = state["remote_work"].rstrip("/")
    norm = cloud_gpu.normalize_relpath(rel_path)
    local_target = REPO_ROOT / norm
    local_target.mkdir(parents=True, exist_ok=True)
    rsh = cloud_gpu.ssh_rsh_string(state)
    src = f"{cloud_gpu.ssh_target(state, ip)}:{remote_work}/{norm.rstrip('/')}/"
    dst = str(local_target) + "/"
    extra = []
    if include_glob:
        extra = ["--include", include_glob, "--exclude", "*"]
    cmd = ["rsync", "-az", *extra, "-e", rsh, src, dst]
    proc = subprocess.run(cmd)
    if proc.returncode != 0:
        print(f"[cloud_ue] Warning: rsync pull returned {proc.returncode} for {norm}", file=sys.stderr)


def _ssh_stream(state: dict, ip: str, remote_cmd: str) -> int:
    remote_work = state["remote_work"].rstrip("/")
    wrapped = f"touch /tmp/last_job_ts && cd {shlex.quote(remote_work)} && {remote_cmd}"
    cmd = [*cloud_gpu.ssh_base_args(state), cloud_gpu.ssh_target(state, ip), wrapped]
    proc = subprocess.run(cmd)
    return proc.returncode


def _remote_run_until(
    state: dict,
    ip: str,
    ue_args: list[str],
    log_name: str,
    sentinels: list[str],
    *,
    timeout_s: int = 1800,
    grace_s: int = 4,
    extra_env: dict[str, str] | None = None,
    use_cmd: bool = False,
) -> tuple[str, float]:
    """Runs UnrealEditor / UnrealEditor-Cmd remotely on AWS L4 until sentinel or timeout."""
    remote_work = state["remote_work"].rstrip("/")
    remote_log = f"{remote_work}/Saved/Logs/{log_name}"
    remote_stdout = f"{remote_work}/Saved/Logs/{Path(log_name).stem}.stdout.log"
    binary = REMOTE_EDITOR_CMD if use_cmd else REMOTE_EDITOR

    env_exports = [
        "if [ -f /etc/vulkan/icd.d/nvidia_icd.json ]; then export VK_ICD_FILENAMES=/etc/vulkan/icd.d/nvidia_icd.json VK_DRIVER_FILES=/etc/vulkan/icd.d/nvidia_icd.json; elif [ -f /usr/share/vulkan/icd.d/nvidia_icd.json ]; then export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/nvidia_icd.json VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.json; fi",
        "export __NV_PRIME_RENDER_OFFLOAD=1",
        "export __GLX_VENDOR_LIBRARY_NAME=nvidia",
        "export LD_LIBRARY_PATH=\"/home/ubuntu/UnrealEngine/Engine/Binaries/Linux:/home/ubuntu/UnrealEngine/Engine/Plugins/ChaosClothAsset/Binaries/Linux:/home/ubuntu/UnrealEngine/Engine/Plugins/Runtime/HairStrands/Binaries/Linux:/home/ubuntu/UnrealEngine/Engine/Plugins/MetaHuman/MetaHumanCharacter/Binaries/Linux:/home/ubuntu/UnrealEngine/Engine/Plugins/Runtime/ProceduralMeshComponent/Binaries/Linux:/home/ubuntu/work/Binaries/Linux:${LD_LIBRARY_PATH:-}\"",
    ]
    if extra_env:
        for k, v in extra_env.items():
            env_exports.append(f"export {k}={shlex.quote(v)}")

    full_cmd_parts = [binary, f"{remote_work}/SpaceGame.uproject", *ue_args, f"-AbsLog={remote_log}"]
    cmd_json = repr(full_cmd_parts)
    sent_json = repr(sentinels)

    py_runner = f"""
import os, subprocess, sys, time
from pathlib import Path
log = Path({remote_log!r})
stdout_path = Path({remote_stdout!r})
log.parent.mkdir(parents=True, exist_ok=True)
log.unlink(missing_ok=True)
cmd = {cmd_json}
sentinels = {sent_json}
with stdout_path.open("w") as sf:
    p = subprocess.Popen(cmd, stdout=sf, stderr=subprocess.STDOUT)
started = time.time()
seen_at = None
last_touch = 0.0
while p.poll() is None:
    now = time.time()
    if now - last_touch > 30:
        Path("/tmp/last_job_ts").touch()
        last_touch = now
    time.sleep(1.0)
    txt = log.read_text(errors="replace") if log.exists() else ""
    if seen_at is None and any(s in txt for s in sentinels):
        seen_at = now
        print(f"[cloud_ue] Sentinel matched at {{now - started:.1f}}s", flush=True)
    if seen_at is not None and now - seen_at > {grace_s}:
        p.kill()
        break
    if now - started > {timeout_s}:
        print(f"[cloud_ue] Timed out after {timeout_s}s", flush=True)
        p.kill()
        break
p.wait()
print(f"[cloud_ue] Editor exited (rc={{p.returncode}}) in {{time.time() - started:.1f}}s", flush=True)
"""
    remote_script = f"mkdir -p {shlex.quote(remote_work)}/Saved/Logs {shlex.quote(remote_work)}/Saved/Shots && " + " && ".join(env_exports) + f" && python3 -c {shlex.quote(py_runner)}"

    t0 = time.time()
    _ssh_stream(state, ip, remote_script)
    elapsed = time.time() - t0

    # Pull log back locally
    local_logs = REPO_ROOT / "Saved" / "Logs"
    local_logs.mkdir(parents=True, exist_ok=True)
    rsh = cloud_gpu.ssh_rsh_string(state)
    local_log_path = local_logs / f"cloud_{log_name}"
    local_log_path.unlink(missing_ok=True)
    subprocess.run(
        ["rsync", "-az", "-e", rsh, f"{cloud_gpu.ssh_target(state, ip)}:{remote_log}", str(local_log_path)],
        capture_output=True,
    )
    text = local_log_path.read_text(errors="replace") if local_log_path.exists() else ""
    return text, elapsed


def _report_problems(text: str, prefixes: tuple[str, ...]) -> list[str]:
    problems: list[str] = []
    for line in text.splitlines():
        if any(p in line for p in prefixes):
            print("  " + line.split("]", 2)[-1].strip()[:240])
        if any(t in line for t in TROUBLE) or ("Error:" in line and "LogSpaceGame" in line):
            problems.append(line.strip()[:400])
    return problems


def cmd_sync(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    paths = ["SpaceGame.uproject", "Config", "Source", "Tools"]
    if args.all:
        paths.append("Content")
        if (REPO_ROOT / "Plugins").is_dir():
            paths.append("Plugins")
    else:
        paths.extend(["Content/Places", "Content/Terrain"])
        if args.extra_paths:
            paths.extend(args.extra_paths)
    _rsync_push(state, ip, paths)
    print("[cloud_ue] Sync complete.")
    return 0


def cmd_build(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        _rsync_push(state, ip, ["SpaceGame.uproject", "Config", "Source"])
    remote_work = state["remote_work"].rstrip("/")
    print("[cloud_ue] Compiling SpaceGameEditor (Linux Development) on AWS NVIDIA L4...", flush=True)
    t0 = time.time()
    rc = _ssh_stream(
        state,
        ip,
        f"{shlex.quote(REMOTE_BUILD_SH)} SpaceGameEditor Linux Development "
        f"-Project={shlex.quote(remote_work + '/SpaceGame.uproject')} -WaitMutex -NoUBA -NoUBALocal",
    )
    print(f"[cloud_ue] Linux build {'SUCCEEDED' if rc == 0 else 'FAILED'} in {time.time() - t0:.1f}s")
    return rc


def cmd_test(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        sync_paths = [
            "SpaceGame.uproject",
            "Config",
            "Content/Places",
            "Content/Terrain",
            "Content/Animation",
            "Content/Ships/V7",
            "SourceAssets/generated/city_interiors_v1/meridian_v10_interior_manifest.json",
            "SourceAssets/generated/city_interiors_v1/mos_karran_v3_interior_manifest.json",
            "SourceAssets/generated/cities/vesper_frostveil/frostveil_v1_interior_manifest.json",
            "SourceAssets/generated/cities/cinder_obsidian/obsidian_v1_interior_manifest.json",
        ]
        _rsync_push(state, ip, [p for p in sync_paths if (REPO_ROOT / p).exists()])
    filter_name = args.filter or "SpaceGame"
    text, took = _remote_run_until(
        state,
        ip,
        [
            "-Unattended",
            "-NullRHI",
            "-NoSound",
            "-NoSplash",
            f"-ExecCmds=Automation RunTests {filter_name}; Quit",
        ],
        "Automation.log",
        ["Automation Test Queue Empty", "Fatal error", "Assertion failed"],
        timeout_s=600,
        grace_s=3,
        use_cmd=True,
    )
    passed = 0
    failed = 0
    for line in text.splitlines():
        if "Test Completed. Result={" in line:
            print("  " + line.split("]", 2)[-1].strip()[:240])
            if "Result={Success}" in line:
                passed += 1
            else:
                failed += 1
    ok = passed > 0 and failed == 0 and "Fatal error" not in text
    print(f"[cloud_ue] Automation tests: {passed} passed, {failed} failed ({took:.1f}s)")
    return 0 if ok else 1


def _run_offscreen_showcase(
    state: dict,
    ip: str,
    name: str,
    flags: list[str],
    sentinel: str,
    pull_glob: str,
    log_prefixes: tuple[str, ...],
    *,
    timeout_s: int = 2400,
    res_x: int = 1600,
    res_y: int = 900,
) -> int:
    remote_work = state["remote_work"].rstrip("/")
    remote_shots = f"{remote_work}/Saved/Shots"
    _ssh_stream(state, ip, f"mkdir -p {shlex.quote(remote_shots)} && rm -f {shlex.quote(remote_shots)}/{pull_glob}")

    ue_args = [
        "-game",
        "-RenderOffScreen",
        "-vulkan",
        "-sm6",
        "-Windowed",
        "-ForceRes",
        f"-ResX={res_x}",
        f"-ResY={res_y}",
        "-ini:Engine:[SystemSettings]:r.ScreenPercentage=100",
        "-Unattended",
        "-NoSound",
        "-NoSplash",
        *flags,
        f"-PlanetShotDir={remote_shots}",
    ]
    text, took = _remote_run_until(
        state,
        ip,
        ue_args,
        f"{name}.log",
        [sentinel, "Fatal error", "Assertion failed"],
        timeout_s=timeout_s,
        grace_s=4,
        use_cmd=False,
    )
    problems = _report_problems(text, log_prefixes)
    for line in problems[:12]:
        print("  PROBLEM " + line)
    _rsync_pull(state, ip, "Saved/Shots", include_glob=pull_glob)
    found = sorted(p.name for p in (REPO_ROOT / "Saved/Shots").glob(pull_glob))
    ok = sentinel in text and len(found) > 0 and not problems
    print(f"[cloud_ue] {name} {'PASSED' if ok else 'FAILED'} in {took:.1f}s ({len(found)} shots pulled: {', '.join(found[:10])})")
    return 0 if ok else 1


def _format_ue_csv_flag(flag_name: str, raw_csv: str) -> str:
    """Formats a comma-separated UE5 `-Key=a,b,c` flag so `FParse::Value` never truncates at `,`.

    UE5's `FParse::Value(..., OutVal)` defaults to `bShouldStopOnSeparator = true`, stopping at
    the first unquoted comma `,`. Passing `", "` between multiple tokens causes UE5 Linux
    `FCommandLine::BuildFromArgV` to auto-wrap the RHS in double quotes (`-Key="a, b, c"`),
    allowing `FParse::Value` to read the entire list before `ParseIntoArray(",")` + Trim!
    """
    tokens = [tok.strip().strip('"').strip("'") for tok in raw_csv.split(",")]
    tokens = [tok for tok in tokens if tok]
    if not tokens:
        return f"{flag_name}={raw_csv.strip()}"
    if len(tokens) == 1:
        return f"{flag_name}={tokens[0]}"
    return f"{flag_name}={', '.join(tokens)}"


def cmd_arden_showcase(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        _rsync_push(state, ip, ["Content/Places", "Content/Terrain"])
    flags = ["-PlanetArdenShowcase"]
    if args.sites:
        flags.append(_format_ue_csv_flag("-ShowcaseSites", args.sites))
    if args.extra:
        flags.extend(shlex.split(args.extra))
    return _run_offscreen_showcase(
        state,
        ip,
        "ArdenShowcase",
        flags,
        "[arden_showcase] done",
        "arden_live_*.png",
        ("[arden_showcase]", "[site]", "[arden-manifest]", "[perf]"),
        res_x=args.res_x,
        res_y=args.res_y,
    )


def cmd_v6_fleet_showcase(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        _rsync_push(state, ip, ["Content/Places", "Content/Terrain"])
    flags = ["-PlanetV6FleetShowcase"]
    if args.extra:
        flags.extend(shlex.split(args.extra))
    return _run_offscreen_showcase(
        state,
        ip,
        "V6FleetShowcase",
        flags,
        "[v6_fleet] done",
        "v6_fleet_*.png",
        ("[v6_fleet]", "[site]", "[perf]"),
        res_x=args.res_x,
        res_y=args.res_y,
    )


def cmd_ship_interior_showcase(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        _rsync_push(state, ip, ["Content/Ships/V7", "Content/Places", "Content/Terrain"])
    flags = ["-PlanetV6FleetShowcase", "-PlanetShipInteriorShowcase"]
    if args.extra:
        flags.extend(shlex.split(args.extra))
    return _run_offscreen_showcase(
        state,
        ip,
        "ShipInteriorShowcase",
        flags,
        "[ship_int_live] done",
        "ship_int_live_*.png",
        ("[ship_int_live]", "[site]", "[perf]"),
        res_x=args.res_x,
        res_y=args.res_y,
    )


def cmd_city_interior_showcase(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        _rsync_push(state, ip, ["Content/Places", "Content/Terrain"])
    flags = ["-PlanetV6FleetShowcase", "-PlanetCityInteriorShowcase"]
    if args.extra:
        flags.extend(shlex.split(args.extra))
    return _run_offscreen_showcase(
        state,
        ip,
        "CityInteriorShowcase",
        flags,
        "[city_int_showcase] done",
        "city_int_live_*.png",
        ("[city_int_showcase]", "[site]", "[perf]"),
        res_x=args.res_x,
        res_y=args.res_y,
    )


def cmd_meridian_live_showcase(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        _rsync_push(state, ip, ["Content/Places", "Content/Terrain"])
    flags = ["-PlanetV6FleetShowcase", "-PlanetMeridianLiveShowcase"]
    if args.extra:
        flags.extend(shlex.split(args.extra))
    return _run_offscreen_showcase(
        state,
        ip,
        "MeridianLiveShowcase",
        flags,
        "[meridian_live] done",
        "meridian_live_*.png",
        ("[meridian_live]", "[site]", "[perf]"),
        res_x=args.res_x,
        res_y=args.res_y,
    )


def cmd_mos_karran_live_showcase(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        _rsync_push(state, ip, ["Content/Places", "Content/Terrain"])
    flags = ["-PlanetV6FleetShowcase", "-PlanetMosKarranLiveShowcase"]
    if args.extra:
        flags.extend(shlex.split(args.extra))
    return _run_offscreen_showcase(
        state,
        ip,
        "MosKarranLiveShowcase",
        flags,
        "[mos_karran_live] done",
        "mos_karran_live_*.png",
        ("[mos_karran_live]", "[site]", "[perf]"),
        res_x=args.res_x,
        res_y=args.res_y,
    )


def cmd_kharis_outpost_showcase(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        _rsync_push(state, ip, ["Content/Places", "Content/Terrain"])
    flags = ["-PlanetV6FleetShowcase", "-PlanetKharisOutpostShowcase"]
    if args.extra:
        flags.extend(shlex.split(args.extra))
    return _run_offscreen_showcase(
        state,
        ip,
        "KharisOutpostShowcase",
        flags,
        "[kharis_outpost_live] done",
        "kharis_outpost_live_*.png",
        ("[kharis_outpost_live]", "[site]", "[perf]"),
        res_x=args.res_x,
        res_y=args.res_y,
    )


def cmd_diegetic_screen_showcase(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        _rsync_push(state, ip, ["Content/Ships/V7", "Content/Places"])
    flags = ["-PlanetV6FleetShowcase", "-PlanetDiegeticScreenShowcase"]
    if args.extra:
        flags.extend(shlex.split(args.extra))
    return _run_offscreen_showcase(
        state,
        ip,
        "DiegeticScreenShowcase",
        flags,
        "[diegetic_ui_live] done",
        "diegetic_ui_live_*.png",
        ("[diegetic_ui_live]", "[perf]"),
        res_x=args.res_x,
        res_y=args.res_y,
    )


def cmd_lighting_showcase(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        _rsync_push(state, ip, ["Content/Ships/V7", "Content/Places", "Content/Terrain"])
    flags = ["-PlanetV6FleetShowcase", "-PlanetLightingShowcase"]
    if args.extra:
        flags.extend(shlex.split(args.extra))
    return _run_offscreen_showcase(
        state,
        ip,
        "LightingShowcase",
        flags,
        "[lighting_live] done",
        "lighting_live_*.png",
        ("[lighting_live]", "[site]", "[perf]"),
        res_x=args.res_x,
        res_y=args.res_y,
    )


def cmd_npc_living_showcase(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        _rsync_push(
            state,
            ip,
            ["Content/Ships/V7", "Content/Places", "Content/Terrain", "Content/Animation/SmartObjects"],
        )
    flags = ["-PlanetV6FleetShowcase", "-PlanetNpcLivingShowcase"]
    if args.extra:
        flags.extend(shlex.split(args.extra))
    rc = _run_offscreen_showcase(
        state,
        ip,
        "NpcLivingShowcase",
        flags,
        "[npc_living_live] done",
        "npc_living_live_*.png",
        ("[npc_living_live]", "[site]", "[perf]"),
        res_x=args.res_x,
        res_y=args.res_y,
    )
    _rsync_pull(state, ip, "Saved/Reports", include_glob="npc_living_showcase_telemetry.json")
    return rc


def cmd_combat_showcase(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        _rsync_push(
            state,
            ip,
            ["Content/Ships/V7", "Content/Places", "Content/Terrain", "Content/Animation/SmartObjects"],
        )
    flags = ["-PlanetV6FleetShowcase", "-PlanetCombatShowcase"]
    if args.extra:
        flags.extend(shlex.split(args.extra))
    rc = _run_offscreen_showcase(
        state,
        ip,
        "CombatShowcase",
        flags,
        "[combat_live] done",
        "combat_live_*.png",
        ("[combat_live]", "[site]", "[perf]"),
        res_x=args.res_x,
        res_y=args.res_y,
    )
    _rsync_pull(state, ip, "Saved/Shots", include_glob="combat_live_report.json")
    _rsync_pull(state, ip, "Saved/Reports", include_glob="combat_live_report.json")
    return rc


def cmd_ship_systems_showcase(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        _rsync_push(
            state,
            ip,
            ["Content/Ships/V7", "Content/Places", "Content/Terrain", "Content/Animation/SmartObjects"],
        )
    flags = ["-PlanetV6FleetShowcase", "-PlanetShipSystemsShowcase"]
    if args.extra:
        flags.extend(shlex.split(args.extra))
    rc = _run_offscreen_showcase(
        state,
        ip,
        "ShipSystemsShowcase",
        flags,
        "[ship_sys_live] done",
        "ship_sys_live_*.png",
        ("[ship_sys_live]", "[site]", "[perf]"),
        res_x=args.res_x,
        res_y=args.res_y,
    )
    _rsync_pull(state, ip, "Saved/Shots", include_glob="ship_sys_live_report.json")
    _rsync_pull(state, ip, "Saved/Reports", include_glob="ship_sys_live_report.json")
    return rc


def cmd_space_ops_showcase(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        _rsync_push(
            state,
            ip,
            ["Content/Ships/V7", "Content/Places", "Content/Terrain", "Content/Animation/SmartObjects"],
        )
    flags = ["-PlanetV6FleetShowcase", "-PlanetSpaceOpsShowcase"]
    if args.extra:
        flags.extend(shlex.split(args.extra))
    rc = _run_offscreen_showcase(
        state,
        ip,
        "SpaceOpsShowcase",
        flags,
        "[space_ops_live] done",
        "space_ops_live_*.png",
        ("[space_ops_live]", "[site]", "[perf]"),
        res_x=args.res_x,
        res_y=args.res_y,
    )
    _rsync_pull(state, ip, "Saved/Shots", include_glob="space_ops_live_report.json")
    _rsync_pull(state, ip, "Saved/Reports", include_glob="space_ops_live_report.json")
    return rc


def cmd_cloudbase_showcase(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        _rsync_push(
            state,
            ip,
            ["Content/Ships/V7", "Content/Places", "Content/Terrain"],
        )
    flags = ["-PlanetV6FleetShowcase", "-PlanetCloudBaseShowcase"]
    if args.extra:
        flags.extend(shlex.split(args.extra))
    rc = _run_offscreen_showcase(
        state,
        ip,
        "CloudBaseShowcase",
        flags,
        "[cloudbase_live] done",
        "cloudbase_live_*.png",
        ("[cloudbase_live]", "[site]", "[perf]"),
        res_x=args.res_x,
        res_y=args.res_y,
    )
    _rsync_pull(state, ip, "Saved/Shots", include_glob="cloudbase_live_report.json")
    _rsync_pull(state, ip, "Saved/Reports", include_glob="cloudbase_live_report.json")
    return rc


def cmd_player_showcase(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        _rsync_push(
            state,
            ip,
            ["Content/Ships/V7", "Content/Places", "Content/Terrain", "Content/Animation"],
        )
    flags = ["-PlanetV6FleetShowcase", "-PlanetPlayerShowcase"]
    if args.extra:
        flags.extend(shlex.split(args.extra))
    rc = _run_offscreen_showcase(
        state,
        ip,
        "PlayerShowcase",
        flags,
        "[player_live] done",
        "player_live_*.png",
        ("[player_live]", "[site]", "[perf]"),
        res_x=args.res_x,
        res_y=args.res_y,
    )
    _rsync_pull(state, ip, "Saved/Shots", include_glob="player_live_report.json")
    _rsync_pull(state, ip, "Saved/Reports", include_glob="player_live_report.json")
    return rc


def build_world_life_showcase_flags(extra: str | None = None) -> list[str]:
    """Builds UE5 command-line flags for the 8-shot universe World-Life MetaHuman & Traffic showcase."""
    flags = ["-PlanetV6FleetShowcase", "-PlanetWorldLifeShowcase"]
    if extra:
        flags.extend(shlex.split(extra))
    return flags


def cmd_world_life_showcase(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        sync_paths = [
            "SpaceGame.uproject",
            "Content/Ships/V7",
            "Content/Places",
            "Content/Terrain",
            "Content/Animation",
            "Content/MetaHumans/CustomOutfits",
            "Content/MetaHumans/cast.json",
        ]
        if (REPO_ROOT / "Plugins" / "MetaHumanCrowdContent").is_dir():
            sync_paths.append("Plugins/MetaHumanCrowdContent")
        _rsync_push(state, ip, sync_paths)
    flags = build_world_life_showcase_flags(extra=args.extra)
    rc = _run_offscreen_showcase(
        state,
        ip,
        "WorldLifeShowcase",
        flags,
        "[world_life] done",
        "world_life_*.png",
        ("[world_life]", "[MetaHuman]", "[site]", "[perf]"),
        res_x=args.res_x,
        res_y=args.res_y,
    )
    _rsync_pull(state, ip, "Saved/Shots", include_glob="world_life_report.json")
    _rsync_pull(state, ip, "Saved/Reports", include_glob="world_life_report.json")
    return rc


def build_weathering_parity_showcase_flags(extra: str | None = None) -> list[str]:
    """Builds UE5 command-line flags for the exact 8-shot Cycles-vs-UE5.8 Weathering Parity showcase."""
    flags = ["-PlanetV6FleetShowcase", "-PlanetWeatheringParityShowcase"]
    if extra:
        flags.extend(shlex.split(extra))
    return flags


def cmd_weathering_parity_showcase(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        sync_paths = [
            "SpaceGame.uproject",
            "Content/Places",
            "Content/Terrain",
            "Content/Data/World",
        ]
        _rsync_push(state, ip, sync_paths)
    flags = build_weathering_parity_showcase_flags(extra=args.extra)
    rc = _run_offscreen_showcase(
        state,
        ip,
        "WeatheringParityShowcase",
        flags,
        "[weathering_parity] done",
        "parity_*.png",
        ("[weathering_parity]", "[site]", "[perf]"),
        res_x=args.res_x,
        res_y=args.res_y,
    )
    _rsync_pull(state, ip, "Saved/Shots", include_glob="weathering_parity_report.json")
    _rsync_pull(state, ip, "Saved/Reports", include_glob="weathering_parity_report.json")
    return rc


def build_anim_gym_flags(
    *,
    mode: str | None = None,
    clips: str | None = None,
    frames: int | None = None,
    fps: float | None = None,
    extra: str | None = None,
) -> list[str]:
    """Builds UE5 command-line showcase flags for `anim_gym` and `kimodo_gym`."""
    flags = ["-PlanetV6FleetShowcase", "-PlanetAnimGymShowcase"]
    mode_norm = (mode or "").strip().lower()
    if mode_norm in ("kimodo", "kimodo_poc"):
        flags.append("-AnimGymMode=kimodo")
    if clips:
        flags.append(_format_ue_csv_flag("-AnimGymClips", clips))
    if frames:
        flags.append(f"-AnimGymFrames={frames}")
    if fps:
        flags.append(f"-AnimGymFps={fps}")
    if extra:
        flags.extend(shlex.split(extra))
    return flags


def cmd_anim_gym(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        _rsync_push(
            state,
            ip,
            ["Content/Places", "Content/Terrain", "Content/Animation"],
        )
    mode_norm = (getattr(args, "mode", None) or "").strip().lower()
    is_kimodo = mode_norm in ("kimodo", "kimodo_poc")
    flags = build_anim_gym_flags(
        mode=mode_norm or None,
        clips=args.clips,
        frames=args.frames,
        fps=args.fps,
        extra=args.extra,
    )
    rc = _run_offscreen_showcase(
        state,
        ip,
        "KimodoAnimGymShowcase" if is_kimodo else "AnimGymShowcase",
        flags,
        "[anim_gym] done",
        "anim_gym_kimodo_*.png" if is_kimodo else "anim_gym_*.png",
        ("[anim_gym]", "[kimodo_gym]", "[site]", "[perf]"),
        res_x=args.res_x,
        res_y=args.res_y,
    )
    _rsync_pull(state, ip, "Saved/Shots", include_glob="anim_gym_telemetry.json")
    _rsync_pull(state, ip, "Saved/Reports", include_glob="anim_gym_telemetry.json")
    if is_kimodo:
        _rsync_pull(state, ip, "Saved/Shots", include_glob="kimodo_anim_gym_telemetry.json")
        _rsync_pull(state, ip, "Saved/Reports", include_glob="kimodo_anim_gym_telemetry.json")
    return rc


def cmd_kimodo_gym(args: argparse.Namespace) -> int:
    """Dedicated 5-clip NVIDIA Kimodo PoC MetaHuman showcase capture (36 frames @ 18 FPS per clip)."""
    args.mode = "kimodo"
    return cmd_anim_gym(args)


def _run_phase_b_editor_script(
    state: dict,
    ip: str,
    rel_script: str,
    *,
    timeout_s: int = 1800,
    extra_env: dict[str, str] | None = None,
) -> tuple[bool, float]:
    remote_work = state["remote_work"].rstrip("/")
    norm_script = cloud_gpu.normalize_relpath(rel_script)
    text, took = _remote_run_until(
        state,
        ip,
        [
            "-Unattended",
            "-NullRHI",
            "-NoSound",
            "-NoSplash",
            f"-ExecutePythonScript={remote_work}/{norm_script}",
            "-ini:Engine:[/Script/Engine.RendererSettings]:r.GenerateMeshDistanceFields=False",
        ],
        f"PhaseB_{Path(norm_script).stem}.log",
        ["[script] done", "[content] done", "Python script executed with errors", "Fatal error"],
        timeout_s=timeout_s,
        grace_s=5,
        extra_env=extra_env,
        use_cmd=True,
    )
    problems = _report_problems(text, ("[script]", "[content]", "[SpaceGame", "[PhaseB"))
    for line in problems[:12]:
        print("  PROBLEM " + line)
    ok = ("[script] done" in text or "[content] done" in text) and not problems
    print(f"[cloud_ue] {norm_script} {'SUCCEEDED' if ok else 'FAILED'} in {took:.1f}s")
    return ok, took


def cmd_phase_b_retarget(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        _rsync_push(
            state,
            ip,
            ["Tools", "Content/Animation/SmartObjects", "Content/MetaHumans/cast.json"],
        )
    base_env: dict[str, str] = {}
    for kv in args.env:
        if "=" in kv:
            k, v = kv.split("=", 1)
            base_env[k] = v

    setup_env = {**base_env, "SPACEGAME_CREATE_FOLDERS": "1"}
    ok_setup, t_setup = _run_phase_b_editor_script(
        state,
        ip,
        "Tools/unreal/setup_metahuman_animation_pipeline.py",
        timeout_s=args.timeout,
        extra_env=setup_env,
    )
    ok_retarget, t_retarget = _run_phase_b_editor_script(
        state,
        ip,
        "Tools/unreal/build_metahuman_retarget_and_rig.py",
        timeout_s=args.timeout,
        extra_env=base_env or None,
    )
    if not args.no_pull:
        _rsync_pull(state, ip, "Content/Animation")
        _rsync_pull(state, ip, "Saved/Reports")
    ok = ok_setup and ok_retarget
    print(f"[cloud_ue] phase_b_retarget {'SUCCEEDED' if ok else 'FAILED'} in {t_setup + t_retarget:.1f}s")
    return 0 if ok else 1


def cmd_phase_b_contextual(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        _rsync_push(state, ip, ["Tools", "Content/Animation/SmartObjects"])
    base_env: dict[str, str] = {}
    for kv in args.env:
        if "=" in kv:
            k, v = kv.split("=", 1)
            base_env[k] = v

    ok_ca, t_ca = _run_phase_b_editor_script(
        state,
        ip,
        "Tools/unreal/build_smart_object_contextual_anims.py",
        timeout_s=args.timeout,
        extra_env=base_env or None,
    )
    ok_cov, t_cov = _run_phase_b_editor_script(
        state,
        ip,
        "Tools/unreal/verify_gasp_clip_coverage.py",
        timeout_s=args.timeout,
        extra_env=base_env or None,
    )
    if not args.no_pull:
        _rsync_pull(state, ip, "Content/Animation/Contextual")
        _rsync_pull(state, ip, "Content/Animation/MetaHuman/FacialMoods")
        _rsync_pull(state, ip, "Saved/Reports")
    ok = ok_ca and ok_cov
    print(f"[cloud_ue] phase_b_contextual {'SUCCEEDED' if ok else 'FAILED'} in {t_ca + t_cov:.1f}s")
    return 0 if ok else 1


def cmd_phase_b_combat(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        _rsync_push(state, ip, ["Tools", "Content/Animation/SmartObjects"])
    base_env: dict[str, str] = {}
    for kv in args.env:
        if "=" in kv:
            k, v = kv.split("=", 1)
            base_env[k] = v

    ok_combat, t_combat = _run_phase_b_editor_script(
        state,
        ip,
        "Tools/unreal/build_combat_cover_anims.py",
        timeout_s=args.timeout,
        extra_env=base_env or None,
    )
    if not args.no_pull:
        _rsync_pull(state, ip, "Content/Animation")
        _rsync_pull(state, ip, "Saved/Reports", include_glob="combat_cover_anims_report.json")
    print(f"[cloud_ue] phase_b_combat {'SUCCEEDED' if ok_combat else 'FAILED'} in {t_combat:.1f}s")
    return 0 if ok_combat else 1


def cmd_vista(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        _rsync_push(state, ip, ["Content/Terrain"])
    flags = ["-PlanetVistaTest"]
    if args.worlds:
        if "," in args.worlds:
            flags.append(f"-VistaWorlds={args.worlds}")
        else:
            flags.append(f"-VistaWorld={args.worlds}")
    if args.fast:
        flags.append("-VistaFast")
    if args.reuse:
        flags.append("-VistaReusePins")
    if args.repin:
        flags.append("-VistaRepin")
    if args.extra:
        flags.extend(shlex.split(args.extra))
    return _run_offscreen_showcase(
        state,
        ip,
        "Vista",
        flags,
        "[vista] done",
        "vista_*.png",
        ("[vista]", "[perf]", "[stamps]"),
        res_x=args.res_x,
        res_y=args.res_y,
    )


def cmd_tier2_closeup(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        _rsync_push(state, ip, ["Content/Terrain"])
    flags = ["-PlanetVistaTest", f"-VistaWorld={args.world}", "-VistaTier2Closeup"]
    if args.fast:
        flags.append("-VistaFast")
    if args.extra:
        flags.extend(shlex.split(args.extra))
    return _run_offscreen_showcase(
        state,
        ip,
        "Tier2Closeup",
        flags,
        "[vista] done",
        "tier2_*.png",
        ("[vista]", "[stamps]"),
        res_x=args.res_x,
        res_y=args.res_y,
    )


def cmd_kit(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    if not args.no_sync:
        _rsync_push(state, ip, ["Content/Places", "Content/Terrain"])
    flags = ["-PlanetKitTest", f"-OutpostAs={args.site}"]
    if args.extra:
        flags.extend(shlex.split(args.extra))
    return _run_offscreen_showcase(
        state,
        ip,
        "Kit",
        flags,
        "[kit] done",
        "kit_*.png",
        ("[kit]", "[site]", "[perf]"),
        res_x=args.res_x,
        res_y=args.res_y,
    )


def cmd_script(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    rel_script = cloud_gpu.normalize_relpath(args.script)
    _rsync_push(state, ip, ["Tools", *args.sync_in])
    remote_work = state["remote_work"].rstrip("/")
    extra_env: dict[str, str] = {}
    for kv in args.env:
        if "=" in kv:
            k, v = kv.split("=", 1)
            extra_env[k] = v
    text, took = _remote_run_until(
        state,
        ip,
        [
            "-Unattended",
            "-NullRHI",
            "-NoSound",
            "-NoSplash",
            f"-ExecutePythonScript={remote_work}/{rel_script}",
            "-ini:Engine:[/Script/Engine.RendererSettings]:r.GenerateMeshDistanceFields=False",
        ],
        f"Script_{Path(rel_script).stem}.log",
        ["[script] done", "[content] done", "Python script executed with errors", "Fatal error"],
        timeout_s=args.timeout,
        grace_s=5,
        extra_env=extra_env,
        use_cmd=True,
    )
    problems = _report_problems(text, ("[script]", "[content]", "[SpaceGame Importer]"))
    for line in problems[:12]:
        print("  PROBLEM " + line)
    for pull_dir in args.pull_content:
        _rsync_pull(state, ip, pull_dir)
    ok = ("[script] done" in text or "[content] done" in text) and not problems
    print(f"[cloud_ue] script {rel_script} {'SUCCEEDED' if ok else 'FAILED'} in {took:.1f}s")
    return 0 if ok else 1


def cmd_import_kits(args: argparse.Namespace) -> int:
    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    requested = [tok.strip() for tok in args.kits.split(",") if tok.strip()]
    if not requested:
        raise ValueError("Provide one or more comma-separated kit names (e.g. megacity_industrial_v1,shanty_v2,shanty_modular).")

    reg_path = REPO_ROOT / "SourceAssets" / "generated" / "modular_master_registry.json"
    reg = json.loads(reg_path.read_text(encoding="utf-8")) if reg_path.exists() else {}
    kit_lookup: dict[str, tuple[str, str]] = {}
    for kit in reg.get("modular_kits", []):
        src = kit.get("source_dir") or ""
        ue_dir = kit.get("ue_content_folder") or ""
        for key in (kit.get("dir_name"), kit.get("culture")):
            if key:
                kit_lookup[key.lower()] = (src, ue_dir)
    for alias in ("shanty_modular", "frontiershanty", "frontier_shanty"):
        kit_lookup[alias] = ("SourceAssets/generated/loc_kit/shanty_modular", "/Game/Art/Modular/FrontierShanty")

    sync_in: list[str] = ["Tools", "SourceAssets/generated/modular_master_registry.json"]
    pull_dirs: list[str] = ["Content/Data/ModularKits"]
    for kit_name in requested:
        entry = kit_lookup.get(kit_name.lower())
        if not entry:
            raise ValueError(f"Unknown modular kit '{kit_name}'. Check modular_master_registry.json or pass shanty_modular.")
        src_dir, ue_folder = entry
        if src_dir and src_dir not in sync_in:
            sync_in.append(src_dir)
        if ue_folder.startswith("/Game/"):
            content_rel = "Content/" + ue_folder[len("/Game/"):].strip("/")
            if content_rel not in pull_dirs:
                pull_dirs.append(content_rel)

    if not args.no_sync:
        _rsync_push(state, ip, sync_in)

    remote_work = state["remote_work"].rstrip("/")
    extra_env = {
        "SPACEGAME_KITS": ",".join(requested),
        "SPACEGAME_SKIP_SHIPS": "1",
    }
    if args.force:
        extra_env["SPACEGAME_FORCE"] = "1"

    text, took = _remote_run_until(
        state,
        ip,
        [
            "-Unattended",
            "-NullRHI",
            "-NoSound",
            "-NoSplash",
            f"-ExecutePythonScript={remote_work}/Tools/unreal/import_modular_kits.py",
            "-ini:Engine:[/Script/Engine.RendererSettings]:r.GenerateMeshDistanceFields=False",
        ],
        "ImportModularKits.log",
        ["[script] done", "[content] done", "Python script executed with errors", "Fatal error"],
        timeout_s=args.timeout,
        grace_s=5,
        extra_env=extra_env,
        use_cmd=True,
    )
    problems = _report_problems(text, ("[script]", "[content]", "[SpaceGame Importer]"))
    for line in problems[:12]:
        print("  PROBLEM " + line)
    if not args.no_pull:
        for pull_dir in pull_dirs:
            _rsync_pull(state, ip, pull_dir)
    ok = ("[script] done" in text or "[content] done" in text) and not problems
    print(f"[cloud_ue] import_kits ({','.join(requested)}) {'SUCCEEDED' if ok else 'FAILED'} in {took:.1f}s")
    return 0 if ok else 1


def main() -> int:
    parser = argparse.ArgumentParser(prog="cloud_ue.py", description="Headless UE 5.8.4 Linux Vulkan SM6 CLI on AWS NVIDIA L4.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_sync = sub.add_parser("sync", help="Sync project files to AWS NVIDIA L4.")
    p_sync.add_argument("--all", action="store_true", help="Sync full Content/ directory as well.")
    p_sync.add_argument("extra_paths", nargs="*", help="Extra repo-relative paths to sync.")
    p_sync.set_defaults(func=cmd_sync)

    p_build = sub.add_parser("build", help="Compile SpaceGameEditor for Linux Development on AWS L4.")
    p_build.add_argument("--no-sync", action="store_true")
    p_build.set_defaults(func=cmd_build)

    p_test = sub.add_parser("test", help="Run SpaceGame headless automation tests on AWS L4.")
    p_test.add_argument("--filter", default="SpaceGame")
    p_test.add_argument("--no-sync", action="store_true")
    p_test.set_defaults(func=cmd_test)

    p_arden = sub.add_parser("arden_showcase", help="Run offscreen Vulkan SM6 Arden showcase on AWS L4.")
    p_arden.add_argument("--sites", default=None)
    p_arden.add_argument("--extra", default=None)
    p_arden.add_argument("--res-x", type=int, default=1600)
    p_arden.add_argument("--res-y", type=int, default=900)
    p_arden.add_argument("--no-sync", action="store_true")
    p_arden.set_defaults(func=cmd_arden_showcase)

    p_v6f = sub.add_parser("v6_fleet_showcase", help="Run offscreen Vulkan SM6 V6 Star-Citizen fleet showcase on AWS L4.")
    p_v6f.add_argument("--extra", default=None)
    p_v6f.add_argument("--res-x", type=int, default=1600)
    p_v6f.add_argument("--res-y", type=int, default=900)
    p_v6f.add_argument("--no-sync", action="store_true")
    p_v6f.set_defaults(func=cmd_v6_fleet_showcase)

    p_ship_int = sub.add_parser(
        "ship_interior_showcase",
        help="Run offscreen Vulkan SM6 V7 ship cockpit sightline & interior walk-in showcase on AWS L4.",
    )
    p_ship_int.add_argument("--extra", default=None)
    p_ship_int.add_argument("--res-x", type=int, default=1600)
    p_ship_int.add_argument("--res-y", type=int, default=900)
    p_ship_int.add_argument("--no-sync", action="store_true")
    p_ship_int.set_defaults(func=cmd_ship_interior_showcase)

    p_city_int = sub.add_parser(
        "city_interior_showcase",
        help="Run offscreen Vulkan SM6 Track Q6 city interior streaming showcase on AWS L4.",
    )
    p_city_int.add_argument("--extra", default=None)
    p_city_int.add_argument("--res-x", type=int, default=1600)
    p_city_int.add_argument("--res-y", type=int, default=900)
    p_city_int.add_argument("--no-sync", action="store_true")
    p_city_int.set_defaults(func=cmd_city_interior_showcase)

    p_mer_live = sub.add_parser(
        "meridian_live_showcase",
        help="Run offscreen Vulkan SM6 Port Meridian V11 live full-city showcase on AWS L4.",
    )
    p_mer_live.add_argument("--extra", default=None)
    p_mer_live.add_argument("--res-x", type=int, default=1600)
    p_mer_live.add_argument("--res-y", type=int, default=900)
    p_mer_live.add_argument("--no-sync", action="store_true")
    p_mer_live.set_defaults(func=cmd_meridian_live_showcase)

    p_mk_live = sub.add_parser(
        "mos_karran_live_showcase",
        help="Run offscreen Vulkan SM6 Mos Karran V4 live Kharis desert city showcase on AWS L4.",
    )
    p_mk_live.add_argument("--extra", default=None)
    p_mk_live.add_argument("--res-x", type=int, default=1600)
    p_mk_live.add_argument("--res-y", type=int, default=900)
    p_mk_live.add_argument("--no-sync", action="store_true")
    p_mk_live.set_defaults(func=cmd_mos_karran_live_showcase)

    p_kh_out = sub.add_parser(
        "kharis_outpost_showcase",
        help="Run offscreen Vulkan SM6 Kharis flagship outposts showcase (Red-Bastion, Red-Slag, Sirocco Arch) on AWS L4.",
    )
    p_kh_out.add_argument("--extra", default=None)
    p_kh_out.add_argument("--res-x", type=int, default=1600)
    p_kh_out.add_argument("--res-y", type=int, default=900)
    p_kh_out.add_argument("--no-sync", action="store_true")
    p_kh_out.set_defaults(func=cmd_kharis_outpost_showcase)

    p_dieg = sub.add_parser(
        "diegetic_screen_showcase",
        help="Run offscreen Vulkan SM6 Star-Citizen diegetic 3D screen UI & 8 interactive cockpit MFDs showcase on AWS.",
    )
    p_dieg.add_argument("--extra", default=None)
    p_dieg.add_argument("--res-x", type=int, default=1600)
    p_dieg.add_argument("--res-y", type=int, default=900)
    p_dieg.add_argument("--no-sync", action="store_true")
    p_dieg.set_defaults(func=cmd_diegetic_screen_showcase)

    p_light = sub.add_parser(
        "lighting_showcase",
        help="Run offscreen Vulkan SM6 Track L1 Day + Dusk/Night comprehensive lighting showcase on AWS.",
    )
    p_light.add_argument("--extra", default=None)
    p_light.add_argument("--res-x", type=int, default=1600)
    p_light.add_argument("--res-y", type=int, default=900)
    p_light.add_argument("--no-sync", action="store_true")
    p_light.set_defaults(func=cmd_lighting_showcase)

    p_npc_live = sub.add_parser(
        "npc_living_showcase",
        help="Run offscreen Vulkan SM6 Phase B Living MetaHuman NPCs & Smart-Object 8-shot showcase on AWS.",
    )
    p_npc_live.add_argument("--extra", default=None)
    p_npc_live.add_argument("--res-x", type=int, default=1600)
    p_npc_live.add_argument("--res-y", type=int, default=900)
    p_npc_live.add_argument("--no-sync", action="store_true")
    p_npc_live.set_defaults(func=cmd_npc_living_showcase)

    p_combat = sub.add_parser(
        "combat_showcase",
        help="Run offscreen Vulkan SM6 Phase B VS2 Combat, Tactical Cover & CQC 8-shot showcase on AWS.",
    )
    p_combat.add_argument("--extra", default=None)
    p_combat.add_argument("--res-x", type=int, default=1600)
    p_combat.add_argument("--res-y", type=int, default=900)
    p_combat.add_argument("--no-sync", action="store_true")
    p_combat.set_defaults(func=cmd_combat_showcase)

    p_ship_sys = sub.add_parser(
        "ship_systems_showcase",
        help="Run offscreen Vulkan SM6 Track S-FULL Articulated V7 Ship Systems & Crew 8-shot showcase on AWS.",
    )
    p_ship_sys.add_argument("--extra", default=None)
    p_ship_sys.add_argument("--res-x", type=int, default=1600)
    p_ship_sys.add_argument("--res-y", type=int, default=900)
    p_ship_sys.add_argument("--no-sync", action="store_true")
    p_ship_sys.set_defaults(func=cmd_ship_systems_showcase)

    p_space_ops = sub.add_parser(
        "space_ops_showcase",
        help="Run offscreen Vulkan SM6 Spaceflight, Orbital Stations, Warp & V7 Fleet Space Combat 8-shot showcase on AWS.",
    )
    p_space_ops.add_argument("--extra", default=None)
    p_space_ops.add_argument("--res-x", type=int, default=1600)
    p_space_ops.add_argument("--res-y", type=int, default=900)
    p_space_ops.add_argument("--no-sync", action="store_true")
    p_space_ops.set_defaults(func=cmd_space_ops_showcase)

    p_cloudbase = sub.add_parser(
        "cloudbase_showcase",
        help="Run offscreen Vulkan SM6 Cloudspire Garrison alpine cloud military base 4-shot showcase on AWS.",
    )
    p_cloudbase.add_argument("--extra", default=None)
    p_cloudbase.add_argument("--res-x", type=int, default=1600)
    p_cloudbase.add_argument("--res-y", type=int, default=900)
    p_cloudbase.add_argument("--no-sync", action="store_true")
    p_cloudbase.set_defaults(func=cmd_cloudbase_showcase)

    p_player = sub.add_parser(
        "player_showcase",
        help="Run offscreen Vulkan SM6 Playable MetaHuman 1P & 3P 4-shot verification showcase on AWS.",
    )
    p_player.add_argument("--extra", default=None)
    p_player.add_argument("--res-x", type=int, default=1600)
    p_player.add_argument("--res-y", type=int, default=900)
    p_player.add_argument("--no-sync", action="store_true")
    p_player.set_defaults(func=cmd_player_showcase)

    p_world_life = sub.add_parser(
        "world_life_showcase",
        help="Run offscreen Vulkan SM6 8-shot Universe World-Life MetaHuman & Moving AI Traffic showcase on AWS.",
    )
    p_world_life.add_argument("--extra", default=None)
    p_world_life.add_argument("--res-x", type=int, default=1600)
    p_world_life.add_argument("--res-y", type=int, default=900)
    p_world_life.add_argument("--no-sync", action="store_true")
    p_world_life.set_defaults(func=cmd_world_life_showcase)

    p_wparity = sub.add_parser(
        "weathering_parity_showcase",
        help="Run offscreen Vulkan SM6 exact 8-shot Cycles-vs-UE5.8 Weathering Parity showcase (4 streets + 4 interiors, zero NPCs) on AWS.",
    )
    p_wparity.add_argument("--extra", default=None)
    p_wparity.add_argument("--res-x", type=int, default=1600)
    p_wparity.add_argument("--res-y", type=int, default=900)
    p_wparity.add_argument("--no-sync", action="store_true")
    p_wparity.set_defaults(func=cmd_weathering_parity_showcase)

    p_animgym = sub.add_parser(
        "anim_gym",
        help="Run offscreen Vulkan SM6 MetaHuman Animation Gym showcase on AWS (core 10-clip or --mode kimodo 5-clip).",
    )
    p_animgym.add_argument("--mode", choices=("core", "kimodo", "kimodo_poc"), default="core", help="Showcase mode ('core' or 'kimodo').")
    p_animgym.add_argument("--clips", default=None, help="Optional comma-separated clip filter.")
    p_animgym.add_argument("--frames", type=int, default=None, help="Optional frames per clip override (e.g. 36).")
    p_animgym.add_argument("--fps", type=float, default=None, help="Optional FPS override (e.g. 18.0).")
    p_animgym.add_argument("--extra", default=None)
    p_animgym.add_argument("--res-x", type=int, default=1280)
    p_animgym.add_argument("--res-y", type=int, default=720)
    p_animgym.add_argument("--no-sync", action="store_true")
    p_animgym.set_defaults(func=cmd_anim_gym)

    p_kimodo_gym = sub.add_parser(
        "kimodo_gym",
        help="Run dedicated 5-clip NVIDIA Kimodo PoC MetaHuman Animation Gym showcase (36 frames @ 18 FPS per clip) on AWS.",
    )
    p_kimodo_gym.add_argument("--clips", default=None, help="Optional comma-separated Kimodo clip filter.")
    p_kimodo_gym.add_argument("--frames", type=int, default=None, help="Optional frames per clip override (default 36).")
    p_kimodo_gym.add_argument("--fps", type=float, default=None, help="Optional FPS override (default 18.0).")
    p_kimodo_gym.add_argument("--extra", default=None)
    p_kimodo_gym.add_argument("--res-x", type=int, default=1280)
    p_kimodo_gym.add_argument("--res-y", type=int, default=720)
    p_kimodo_gym.add_argument("--no-sync", action="store_true")
    p_kimodo_gym.set_defaults(func=cmd_kimodo_gym)

    p_pb_ret = sub.add_parser(
        "phase_b_retarget",
        help="Run Phase B MetaHuman folder scaffolding + IK Rig / GASP retarget / Control Rig pipeline on AWS.",
    )
    p_pb_ret.add_argument("--no-sync", action="store_true")
    p_pb_ret.add_argument("--no-pull", action="store_true")
    p_pb_ret.add_argument("--env", action="append", default=[])
    p_pb_ret.add_argument("--timeout", type=int, default=1800)
    p_pb_ret.set_defaults(func=cmd_phase_b_retarget)

    p_pb_ca = sub.add_parser(
        "phase_b_contextual",
        help="Run Phase B ContextualAnimSceneAsset builder + GASP clip coverage verification on AWS.",
    )
    p_pb_ca.add_argument("--no-sync", action="store_true")
    p_pb_ca.add_argument("--no-pull", action="store_true")
    p_pb_ca.add_argument("--env", action="append", default=[])
    p_pb_ca.add_argument("--timeout", type=int, default=1800)
    p_pb_ca.set_defaults(func=cmd_phase_b_contextual)

    p_pb_combat = sub.add_parser(
        "phase_b_combat",
        help="Run Phase B VS2 Combat/Cover PoseSearch DBs, AimOffset & ContextualAnim builder on AWS.",
    )
    p_pb_combat.add_argument("--no-sync", action="store_true")
    p_pb_combat.add_argument("--no-pull", action="store_true")
    p_pb_combat.add_argument("--env", action="append", default=[])
    p_pb_combat.add_argument("--timeout", type=int, default=1800)
    p_pb_combat.set_defaults(func=cmd_phase_b_combat)

    p_vista = sub.add_parser("vista", help="Run offscreen Vulkan SM6 planetary vista showcase on AWS L4.")
    p_vista.add_argument("worlds", nargs="?", default="arden")
    p_vista.add_argument("--fast", action="store_true")
    p_vista.add_argument("--reuse", action="store_true")
    p_vista.add_argument("--repin", action="store_true")
    p_vista.add_argument("--extra", default=None)
    p_vista.add_argument("--res-x", type=int, default=1600)
    p_vista.add_argument("--res-y", type=int, default=900)
    p_vista.add_argument("--no-sync", action="store_true")
    p_vista.set_defaults(func=cmd_vista)

    p_t2 = sub.add_parser("tier2_closeup", help="Run isolated 5-30m close-up Tier 2 (TErosion) OFF/ON/MASK showcase on AWS L4.")
    p_t2.add_argument("world", nargs="?", default="arden")
    p_t2.add_argument("--fast", action="store_true")
    p_t2.add_argument("--extra", default=None)
    p_t2.add_argument("--res-x", type=int, default=1600)
    p_t2.add_argument("--res-y", type=int, default=900)
    p_t2.add_argument("--no-sync", action="store_true")
    p_t2.set_defaults(func=cmd_tier2_closeup)

    p_kit = sub.add_parser("kit", help="Run offscreen Vulkan SM6 single-site kit test on AWS L4.")
    p_kit.add_argument("site", default="arden_loc_37")
    p_kit.add_argument("--extra", default=None)
    p_kit.add_argument("--res-x", type=int, default=1600)
    p_kit.add_argument("--res-y", type=int, default=900)
    p_kit.add_argument("--no-sync", action="store_true")
    p_kit.set_defaults(func=cmd_kit)

    p_script = sub.add_parser("script", help="Run an Unreal Python editor script headlessly on AWS L4.")
    p_script.add_argument("script")
    p_script.add_argument("--sync-in", action="append", default=[])
    p_script.add_argument("--pull-content", action="append", default=[])
    p_script.add_argument("--env", action="append", default=[])
    p_script.add_argument("--timeout", type=int, default=1800)
    p_script.set_defaults(func=cmd_script)

    p_import_kits = sub.add_parser(
        "import_kits",
        help="Import targeted modular kits (including shanty_modular) on AWS UE 5.8 and pull Content/ .uassets back.",
    )
    p_import_kits.add_argument("kits", help="Comma-separated kit names, e.g. megacity_industrial_v1,shanty_v2,shanty_modular")
    p_import_kits.add_argument("--force", action="store_true")
    p_import_kits.add_argument("--no-sync", action="store_true")
    p_import_kits.add_argument("--no-pull", action="store_true")
    p_import_kits.add_argument("--timeout", type=int, default=1800)
    p_import_kits.set_defaults(func=cmd_import_kits)

    args = parser.parse_args()
    try:
        return int(args.func(args))
    except Exception as exc:
        print(f"[cloud_ue] ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

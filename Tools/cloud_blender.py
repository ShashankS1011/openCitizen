#!/usr/bin/env python3
"""SpaceGame AWS Cloud Blender & Python Worker CLI.

Offloads headless Blender and heavy Python texture/asset generation jobs to a
hardened AWS EC2 worker (c7i.4xlarge, 16 vCPU, 32 GB RAM) with 0% Mac CPU load.
Designed for 4-8 concurrent local subagents running jobs in parallel without
clobbering each other's files.

State is stored outside the repo at ~/.cache/spacegame_cloud_blender.json.
SSH private key lives outside the repo (configure via SPACEGAME_SSH_KEY).

Examples:
    python3 Tools/cloud_blender.py status
    python3 Tools/cloud_blender.py up
    python3 Tools/cloud_blender.py stop

    # Run a Blender builder script and pull back only its output subdirectory:
    python3 Tools/cloud_blender.py blender Tools/blender/build_cliff_kit.py \\
        --sync-out SourceAssets/generated/cliffs -- --out-dir SourceAssets/generated/cliffs

    # Run a pure-Python texture generator:
    python3 Tools/cloud_blender.py py Tools/assets/generate_ship_textures.py \\
        --sync-out SourceAssets/generated/ship_textures

    # Run a quick remote command / expression:
    python3 Tools/cloud_blender.py ssh "blender -b --factory-startup --python-expr 'import bpy; print(bpy.app.version_string)'"
"""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import shlex
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parent.parent
STATE_PATH = Path.home() / ".cache" / "spacegame_cloud_blender.json"
TOOLS_SYNC_LOCK = Path("/tmp/spacegame_cloud_blender_sync_tools.lock")

DEFAULT_CONFIG: dict[str, Any] = {
    "profile": os.environ.get("SPACEGAME_AWS_PROFILE", "default"),
    "region": os.environ.get("SPACEGAME_AWS_REGION", "us-east-1"),
    "instance_id": os.environ.get("SPACEGAME_BLENDER_INSTANCE_ID", ""),
    "instance_name": "spacegame-blender-96core",
    "instance_type": "c7a.24xlarge",
    "security_group_id": os.environ.get("SPACEGAME_BLENDER_SG_ID", ""),
    "key_path": os.environ.get("SPACEGAME_SSH_KEY", str(Path.home() / ".ssh" / "id_ed25519")),
    "remote_user": "ubuntu",
    "remote_work": "/home/ubuntu/work",
    "last_public_ip": "",
}


# ---------------------------------------------------------------------------
# State & AWS Helpers
# ---------------------------------------------------------------------------

def load_state() -> dict[str, Any]:
    state = dict(DEFAULT_CONFIG)
    if STATE_PATH.exists():
        try:
            with STATE_PATH.open("r", encoding="utf-8") as fh:
                loaded = json.load(fh)
            if isinstance(loaded, dict):
                state.update(loaded)
        except (OSError, json.JSONDecodeError):
            pass
    return state


def save_state(state: dict[str, Any]) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = STATE_PATH.with_suffix(f".tmp.{os.getpid()}")
    with tmp_path.open("w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=2, sort_keys=True)
        fh.write("\n")
    os.replace(tmp_path, STATE_PATH)


def run_aws(state: dict[str, Any], args: list[str], *, parse_json: bool = True) -> Any:
    cmd = [
        "aws",
        "--profile",
        state["profile"],
        "--region",
        state["region"],
        *args,
    ]
    if parse_json and "--output" not in args:
        cmd.extend(["--output", "json"])
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(
            f"AWS CLI failed (exit {proc.returncode}): {' '.join(cmd)}\n{proc.stderr.strip()}"
        )
    if not parse_json:
        return proc.stdout.strip()
    out = proc.stdout.strip()
    return json.loads(out) if out else {}


def fetch_public_ip() -> str:
    with urllib.request.urlopen("https://checkip.amazonaws.com", timeout=10) as resp:
        ip = resp.read().decode("utf-8").strip()
    if not ip or any(c not in "0123456789." for c in ip):
        raise RuntimeError(f"Unexpected public IP response: {ip!r}")
    return ip


def describe_worker(state: dict[str, Any]) -> dict[str, Any]:
    instance_id = state.get("instance_id")
    if instance_id:
        try:
            data = run_aws(
                state,
                ["ec2", "describe-instances", "--instance-ids", instance_id],
            )
            reservations = data.get("Reservations", [])
            if reservations and reservations[0].get("Instances"):
                inst = reservations[0]["Instances"][0]
                if inst.get("State", {}).get("Name") != "terminated":
                    return inst
        except RuntimeError:
            pass

    # Fallback: discover by Name tag
    data = run_aws(
        state,
        [
            "ec2",
            "describe-instances",
            "--filters",
            f"Name=tag:Name,Values={state['instance_name']}",
            "Name=instance-state-name,Values=pending,running,stopping,stopped",
        ],
    )
    for res in data.get("Reservations", []):
        for inst in res.get("Instances", []):
            state["instance_id"] = inst["InstanceId"]
            for sg in inst.get("SecurityGroups", []):
                if sg.get("GroupName") == "spacegame-blender-sg":
                    state["security_group_id"] = sg["GroupId"]
            save_state(state)
            return inst

    raise RuntimeError(
        f"No active/stopped EC2 instance found for {state['instance_name']} "
        f"(profile={state['profile']}, region={state['region']})."
    )


def ensure_sg_allows_my_ip(state: dict[str, Any], sg_id: str, my_ip: str) -> bool:
    """Ensures TCP/22 ingress on sg_id allows ONLY my_ip/32. Returns True if updated."""
    target_cidr = f"{my_ip}/32"
    data = run_aws(
        state,
        ["ec2", "describe-security-groups", "--group-ids", sg_id],
    )
    groups = data.get("SecurityGroups", [])
    if not groups:
        raise RuntimeError(f"Security group {sg_id} not found.")

    existing_cidrs: list[str] = []
    for perm in groups[0].get("IpPermissions", []):
        if perm.get("IpProtocol") == "tcp" and perm.get("FromPort") == 22 and perm.get("ToPort") == 22:
            for rng in perm.get("IpRanges", []):
                cidr = rng.get("CidrIp")
                if cidr:
                    existing_cidrs.append(cidr)

    stale_cidrs = [c for c in existing_cidrs if c != target_cidr]
    needs_add = target_cidr not in existing_cidrs

    if stale_cidrs:
        revoke_payload = json.dumps(
            [
                {
                    "IpProtocol": "tcp",
                    "FromPort": 22,
                    "ToPort": 22,
                    "IpRanges": [{"CidrIp": c} for c in stale_cidrs],
                }
            ]
        )
        run_aws(
            state,
            [
                "ec2",
                "revoke-security-group-ingress",
                "--group-id",
                sg_id,
                "--ip-permissions",
                revoke_payload,
            ],
        )

    if needs_add:
        auth_payload = json.dumps(
            [
                {
                    "IpProtocol": "tcp",
                    "FromPort": 22,
                    "ToPort": 22,
                    "IpRanges": [{"CidrIp": target_cidr, "Description": "Mac operator SSH access"}],
                }
            ]
        )
        run_aws(
            state,
            [
                "ec2",
                "authorize-security-group-ingress",
                "--group-id",
                sg_id,
                "--ip-permissions",
                auth_payload,
            ],
        )

    return bool(stale_cidrs or needs_add)


# ---------------------------------------------------------------------------
# SSH & Rsync Helpers
# ---------------------------------------------------------------------------

def ssh_base_args(state: dict[str, Any], *, connect_timeout: int = 10) -> list[str]:
    key_path = os.path.expanduser(state["key_path"])
    if not os.path.exists(key_path):
        raise RuntimeError(f"SSH key not found at {key_path}")
    return [
        "ssh",
        "-i",
        key_path,
        "-o",
        "StrictHostKeyChecking=no",
        "-o",
        "UserKnownHostsFile=/dev/null",
        "-o",
        "LogLevel=ERROR",
        "-o",
        f"ConnectTimeout={connect_timeout}",
        "-o",
        "ServerAliveInterval=30",
        "-o",
        "ServerAliveCountMax=6",
        "-o",
        "BatchMode=yes",
    ]


def ssh_rsh_string(state: dict[str, Any]) -> str:
    return " ".join(shlex.quote(arg) for arg in ssh_base_args(state))


def ssh_target(state: dict[str, Any], ip: str) -> str:
    return f"{state['remote_user']}@{ip}"


def run_ssh_capture(
    state: dict[str, Any],
    ip: str,
    remote_cmd: str,
    *,
    timeout: int = 20,
) -> subprocess.CompletedProcess[str]:
    cmd = [*ssh_base_args(state, connect_timeout=min(timeout, 10)), ssh_target(state, ip), remote_cmd]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def resolve_running_ip(state: dict[str, Any], *, force_refresh: bool = False) -> str:
    cached_ip = state.get("last_public_ip", "").strip()
    if cached_ip and not force_refresh:
        try:
            probe = run_ssh_capture(state, cached_ip, "true", timeout=8)
            if probe.returncode == 0:
                return cached_ip
        except (subprocess.TimeoutExpired, OSError):
            pass

    inst = describe_worker(state)
    inst_state = inst.get("State", {}).get("Name", "unknown")
    ip = inst.get("PublicIpAddress", "")
    if inst_state != "running" or not ip:
        raise RuntimeError(
            f"Worker {inst.get('InstanceId')} is '{inst_state}' (IP: {ip or 'none'}). "
            f"Run: python3 Tools/cloud_blender.py up"
        )
    if ip != state.get("last_public_ip"):
        state["last_public_ip"] = ip
        save_state(state)
    return ip


def normalize_relpath(path_str: str) -> str:
    p = Path(path_str)
    if p.is_absolute():
        try:
            p = p.resolve().relative_to(REPO_ROOT.resolve())
        except ValueError as exc:
            raise ValueError(f"Path must be inside repo {REPO_ROOT}: {path_str}") from exc
    rel = p.as_posix().lstrip("./")
    if not rel or rel.startswith(".."):
        raise ValueError(f"Invalid repo-relative path: {path_str}")
    return rel


def rsync_push_tools(state: dict[str, Any], ip: str) -> None:
    """Concurrency-safe upload of Tools/ to remote workspace."""
    remote_work = state["remote_work"].rstrip("/")
    rsh = ssh_rsh_string(state)
    local_tools = str(REPO_ROOT / "Tools") + "/"
    remote_tools = f"{ssh_target(state, ip)}:{remote_work}/Tools/"

    TOOLS_SYNC_LOCK.parent.mkdir(parents=True, exist_ok=True)
    with TOOLS_SYNC_LOCK.open("w", encoding="utf-8") as lock_fh:
        fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX)
        try:
            cmd = [
                "rsync",
                "-az",
                "--exclude=__pycache__/",
                "--exclude=*.pyc",
                "--exclude=.DS_Store",
                "-e",
                rsh,
                local_tools,
                remote_tools,
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True)
            if proc.returncode != 0:
                raise RuntimeError(f"rsync Tools/ failed:\n{proc.stderr.strip()}")
        finally:
            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)


def rsync_push_path(state: dict[str, Any], ip: str, rel_path: str) -> None:
    """Uploads a repo-relative file or directory to remote workspace (never --delete)."""
    rel = normalize_relpath(rel_path)
    local_path = REPO_ROOT / rel
    if not local_path.exists():
        raise FileNotFoundError(f"--sync-in path does not exist locally: {local_path}")

    remote_work = state["remote_work"].rstrip("/")
    rsh = ssh_rsh_string(state)

    if local_path.is_dir():
        remote_dir = f"{remote_work}/{rel}"
        mkdir_res = run_ssh_capture(state, ip, f"mkdir -p {shlex.quote(remote_dir)}", timeout=15)
        if mkdir_res.returncode != 0:
            raise RuntimeError(f"Failed to create remote dir {remote_dir}: {mkdir_res.stderr.strip()}")
        src = str(local_path) + "/"
        dst = f"{ssh_target(state, ip)}:{remote_dir}/"
    else:
        remote_parent = f"{remote_work}/{Path(rel).parent.as_posix()}"
        mkdir_res = run_ssh_capture(state, ip, f"mkdir -p {shlex.quote(remote_parent)}", timeout=15)
        if mkdir_res.returncode != 0:
            raise RuntimeError(f"Failed to create remote dir {remote_parent}: {mkdir_res.stderr.strip()}")
        src = str(local_path)
        dst = f"{ssh_target(state, ip)}:{remote_work}/{rel}"

    cmd = [
        "rsync",
        "-az",
        "--exclude=.DS_Store",
        "-e",
        rsh,
        src,
        dst,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"rsync --sync-in '{rel}' failed:\n{proc.stderr.strip()}")


def rsync_pull_path(state: dict[str, Any], ip: str, rel_path: str) -> None:
    """Pulls a repo-relative file or directory back from remote workspace (never --delete)."""
    rel = normalize_relpath(rel_path)
    remote_work = state["remote_work"].rstrip("/")
    remote_full = f"{remote_work}/{rel}"
    rsh = ssh_rsh_string(state)

    # Detect whether remote path is a directory, file, or missing
    probe = run_ssh_capture(
        state,
        ip,
        f"if [ -d {shlex.quote(remote_full)} ]; then echo DIR; "
        f"elif [ -f {shlex.quote(remote_full)} ]; then echo FILE; "
        f"else echo MISSING; fi",
        timeout=15,
    )
    kind = probe.stdout.strip()
    if kind == "MISSING":
        print(f"[cloud_blender] Warning: remote --sync-out path not found: {rel}", file=sys.stderr)
        return

    local_path = REPO_ROOT / rel
    if kind == "DIR":
        local_path.mkdir(parents=True, exist_ok=True)
        src = f"{ssh_target(state, ip)}:{remote_full}/"
        dst = str(local_path) + "/"
    else:
        local_path.parent.mkdir(parents=True, exist_ok=True)
        src = f"{ssh_target(state, ip)}:{remote_full}"
        dst = str(local_path)

    cmd = [
        "rsync",
        "-az",
        "--exclude=.DS_Store",
        "-e",
        rsh,
        src,
        dst,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"rsync --sync-out '{rel}' failed:\n{proc.stderr.strip()}")


# ---------------------------------------------------------------------------
# Subcommands
# ---------------------------------------------------------------------------

def cmd_status(args: argparse.Namespace) -> int:
    state = load_state()
    inst = describe_worker(state)

    inst_id = inst["InstanceId"]
    inst_state = inst.get("State", {}).get("Name", "unknown")
    inst_type = inst.get("InstanceType", "unknown")
    lifecycle = inst.get("InstanceLifecycle", "on-demand")
    az = inst.get("Placement", {}).get("AvailabilityZone", "unknown")
    ip = inst.get("PublicIpAddress", "")

    if ip and ip != state.get("last_public_ip"):
        state["last_public_ip"] = ip
        save_state(state)

    print(f"Instance ID : {inst_id}")
    print(f"State       : {inst_state}")
    print(f"Type        : {inst_type} ({lifecycle})")
    print(f"Region / AZ : {state['region']} / {az}")
    print(f"Public IP   : {ip or '(none)'}")

    if inst_state != "running" or not ip:
        print("Blender     : not running (run 'python3 Tools/cloud_blender.py up' to start)")
        return 0

    try:
        probe = run_ssh_capture(
            state,
            ip,
            "blender --version | head -n 1 && "
            "echo JOBS=$( (pgrep -x blender; pgrep -u ubuntu -x python3) 2>/dev/null | wc -l ) && "
            "echo LOAD=$(cut -d' ' -f1-3 /proc/loadavg)",
            timeout=12,
        )
        if probe.returncode == 0:
            lines = [ln.strip() for ln in probe.stdout.strip().splitlines() if ln.strip()]
            blender_line = lines[0] if lines else "unknown"
            extra = " | ".join(lines[1:]) if len(lines) > 1 else ""
            print(f"Blender     : READY ({blender_line})")
            if extra:
                print(f"Worker Load : {extra}")
        else:
            print(f"Blender     : SSH unreachable ({probe.stderr.strip() or 'try running up to refresh SG IP'})")
    except subprocess.TimeoutExpired:
        print("Blender     : SSH timed out (your Mac public IP may have changed — run 'python3 Tools/cloud_blender.py up')")

    return 0


def cmd_up(args: argparse.Namespace) -> int:
    state = load_state()
    inst = describe_worker(state)
    inst_id = inst["InstanceId"]
    inst_state = inst.get("State", {}).get("Name", "unknown")

    # Determine Security Group ID
    sg_id = state.get("security_group_id", "")
    for sg in inst.get("SecurityGroups", []):
        if sg.get("GroupName") == "spacegame-blender-sg" or not sg_id:
            sg_id = sg["GroupId"]
            break

    # Refresh /32 IP allowlist before connecting
    my_ip = fetch_public_ip()
    if sg_id:
        changed = ensure_sg_allows_my_ip(state, sg_id, my_ip)
        state["security_group_id"] = sg_id
        if changed:
            print(f"[cloud_blender] Updated Security Group {sg_id} TCP/22 -> {my_ip}/32")
        else:
            print(f"[cloud_blender] Security Group {sg_id} already allows TCP/22 from {my_ip}/32")

    if inst_state == "stopping":
        print(f"[cloud_blender] Waiting for {inst_id} to finish stopping...")
        run_aws(state, ["ec2", "wait", "instance-stopped", "--instance-ids", inst_id], parse_json=False)
        inst_state = "stopped"

    if inst_state == "stopped":
        print(f"[cloud_blender] Starting EC2 instance {inst_id}...")
        run_aws(state, ["ec2", "start-instances", "--instance-ids", inst_id])
        run_aws(state, ["ec2", "wait", "instance-running", "--instance-ids", inst_id], parse_json=False)
    elif inst_state == "pending":
        print(f"[cloud_blender] Waiting for EC2 instance {inst_id} to enter running state...")
        run_aws(state, ["ec2", "wait", "instance-running", "--instance-ids", inst_id], parse_json=False)
    elif inst_state == "running":
        print(f"[cloud_blender] Instance {inst_id} is already running.")
    else:
        raise RuntimeError(f"Cannot start instance {inst_id} in state '{inst_state}'.")

    inst = describe_worker(state)
    ip = inst.get("PublicIpAddress", "")
    if not ip:
        raise RuntimeError(f"Instance {inst_id} is running but has no PublicIpAddress.")

    state["last_public_ip"] = ip
    save_state(state)

    print(f"[cloud_blender] Waiting for SSH on {ip}...")
    deadline = time.time() + 120
    last_err = ""
    while time.time() < deadline:
        try:
            probe = run_ssh_capture(
                state,
                ip,
                "touch /tmp/last_job_ts && mkdir -p /home/ubuntu/work && blender --version | head -n 1",
                timeout=10,
            )
            if probe.returncode == 0:
                version = probe.stdout.strip()
                print(f"[cloud_blender] READY: {inst_id} @ {ip} ({version})")
                return 0
            last_err = probe.stderr.strip()
        except subprocess.TimeoutExpired:
            last_err = "SSH connect timeout"
        time.sleep(3)

    raise RuntimeError(f"Timed out waiting for SSH on {ip}: {last_err}")


def cmd_stop(args: argparse.Namespace) -> int:
    state = load_state()
    inst = describe_worker(state)
    inst_id = inst["InstanceId"]
    inst_state = inst.get("State", {}).get("Name", "unknown")

    if inst_state == "stopped":
        print(f"[cloud_blender] Instance {inst_id} is already stopped ($0/hr compute).")
        return 0

    print(f"[cloud_blender] Stopping {inst_id} ({inst_state} -> stopped)...")
    run_aws(state, ["ec2", "stop-instances", "--instance-ids", inst_id])
    state["last_public_ip"] = ""
    save_state(state)

    if not args.no_wait:
        run_aws(state, ["ec2", "wait", "instance-stopped", "--instance-ids", inst_id], parse_json=False)
        print(f"[cloud_blender] Stopped {inst_id} cleanly ($0/hr compute).")
    else:
        print(f"[cloud_blender] Stop requested for {inst_id}.")
    return 0


def run_remote_job(args: argparse.Namespace, *, mode: str) -> int:
    state = load_state()
    script_rel = normalize_relpath(args.script)
    local_script = REPO_ROOT / script_rel
    if not local_script.is_file():
        print(f"[cloud_blender] Error: script not found: {local_script}", file=sys.stderr)
        return 2

    ip = resolve_running_ip(state)
    remote_work = state["remote_work"].rstrip("/")

    # 1. Sync Tools/ (concurrency-locked) unless --no-sync-tools
    if not args.no_sync_tools:
        rsync_push_tools(state, ip)

    # 2. Sync optional extra input paths
    for rel_in in args.sync_in or []:
        rsync_push_path(state, ip, rel_in)

    # 3. Build remote command (strip leading '--' separator if present)
    script_args = list(args.script_args or [])
    if script_args and script_args[0] == "--":
        script_args = script_args[1:]

    if mode == "blender":
        exec_parts = [
            "blender",
            "-b",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "-P",
            script_rel,
        ]
        if script_args:
            exec_parts.append("--")
            exec_parts.extend(script_args)
    elif mode == "py":
        exec_parts = ["python3", "-u", script_rel, *script_args]
    else:
        raise ValueError(f"Unknown mode: {mode}")

    exec_str = " ".join(shlex.quote(p) for p in exec_parts)
    remote_cmd = (
        f"touch /tmp/last_job_ts && "
        f"cd {shlex.quote(remote_work)} && "
        f"{exec_str}; "
        f"rc=$?; touch /tmp/last_job_ts; exit $rc"
    )

    t0 = time.time()
    ssh_cmd = [*ssh_base_args(state), ssh_target(state, ip), remote_cmd]
    proc = subprocess.run(ssh_cmd)
    elapsed = time.time() - t0

    if proc.returncode != 0:
        print(
            f"[cloud_blender] Remote {mode} job failed (exit {proc.returncode}) after {elapsed:.1f}s: {script_rel}",
            file=sys.stderr,
        )
        if not args.sync_out_on_error:
            return proc.returncode

    # 4. Pull back outputs (never --delete!)
    sync_outs = args.sync_out if args.sync_out else ["SourceAssets/generated"]
    for rel_out in sync_outs:
        rsync_pull_path(state, ip, rel_out)

    print(
        f"[cloud_blender] Completed {mode} job in {elapsed:.1f}s "
        f"(synced: {', '.join(sync_outs)})",
        flush=True,
    )
    return proc.returncode


def cmd_ssh(args: argparse.Namespace) -> int:
    state = load_state()
    ip = resolve_running_ip(state)
    remote_work = state["remote_work"].rstrip("/")

    if not args.remote_cmd:
        ssh_cmd = [*ssh_base_args(state), ssh_target(state, ip)]
    else:
        joined = " ".join(args.remote_cmd)
        remote = f"touch /tmp/last_job_ts && cd {shlex.quote(remote_work)} && {joined}"
        ssh_cmd = [*ssh_base_args(state), ssh_target(state, ip), remote]
    proc = subprocess.run(ssh_cmd)
    return proc.returncode


# ---------------------------------------------------------------------------
# Argument Parser
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cloud_blender.py",
        description="Manage and run headless Blender & Python jobs on AWS EC2.",
    )
    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_status = sub.add_parser("status", help="Show worker EC2 state, IP, and Blender readiness.")
    p_status.set_defaults(func=cmd_status)

    p_up = sub.add_parser("up", help="Update SG /32 IP, start worker if stopped, wait for SSH.")
    p_up.set_defaults(func=cmd_up)

    p_stop = sub.add_parser("stop", help="Stop worker EC2 instance ($0/hr compute).")
    p_stop.add_argument("--no-wait", action="store_true", help="Do not wait for stopped state.")
    p_stop.set_defaults(func=cmd_stop)

    for mode, help_text in (
        ("blender", "Run a headless Blender Python script on the cloud worker."),
        ("py", "Run a Python 3 script on the cloud worker."),
    ):
        p_job = sub.add_parser(mode, help=help_text)
        p_job.add_argument("script", help="Repo-relative path to the script (e.g. Tools/blender/...py).")
        p_job.add_argument(
            "--sync-in",
            action="append",
            default=[],
            metavar="REL_PATH",
            help="Extra repo-relative input file/dir to upload before running (repeatable).",
        )
        p_job.add_argument(
            "--sync-out",
            action="append",
            default=[],
            metavar="REL_PATH",
            help="Repo-relative output file/dir to pull back after running (repeatable; default: SourceAssets/generated).",
        )
        p_job.add_argument(
            "--no-sync-tools",
            action="store_true",
            help="Skip uploading Tools/ before running.",
        )
        p_job.add_argument(
            "--sync-out-on-error",
            action="store_true",
            help="Still pull --sync-out paths even if the remote script exits non-zero.",
        )
        p_job.set_defaults(func=lambda a, m=mode: run_remote_job(a, mode=m))

    p_ssh = sub.add_parser("ssh", help="Run a shell command on the cloud worker (or open interactive shell).")
    p_ssh.add_argument("remote_cmd", nargs=argparse.REMAINDER, help="Command to execute on worker.")
    p_ssh.set_defaults(func=cmd_ssh)

    return parser


def main(argv: list[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()

    # For 'blender' and 'py', split on '--' cleanly so --sync-out/--sync-in work
    # both before and after <script>, while everything after '--' passes verbatim
    # to the remote script (including --help, --out-dir, etc.).
    script_args: list[str] = []
    if raw_argv and raw_argv[0] in ("blender", "py"):
        if "--" in raw_argv:
            sep_idx = raw_argv.index("--")
            cli_argv = raw_argv[:sep_idx]
            script_args = raw_argv[sep_idx + 1 :]
            args = parser.parse_args(cli_argv)
        else:
            args, extra = parser.parse_known_args(raw_argv)
            script_args = extra
        args.script_args = script_args
    else:
        args = parser.parse_args(raw_argv)

    try:
        return int(args.func(args))
    except Exception as exc:
        print(f"[cloud_blender] ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""SpaceGame AWS NVIDIA GPU Workstation CLI.

Provisions, manages, and dispatches headless Blender 5.2.1 Cycles OptiX/CUDA
renders, Python jobs, and Unreal Engine 5 Linux/Vulkan GPU workloads on a
hardened AWS EC2 NVIDIA GPU workstation (g6.4xlarge / g6.2xlarge / g5.*).

Designed for 4-8 concurrent local subagents running jobs in parallel without
clobbering each other's files (fcntl.flock Tools sync, never rsync --delete).

State is stored outside the repo at ~/.cache/spacegame_cloud_gpu.json.
SSH private key lives outside the repo (configure via SPACEGAME_SSH_KEY).

Examples:
    python3 Tools/cloud_gpu.py quota
    python3 Tools/cloud_gpu.py provision
    python3 Tools/cloud_gpu.py status
    python3 Tools/cloud_gpu.py up
    python3 Tools/cloud_gpu.py stop
    python3 Tools/cloud_gpu.py benchmark

    # Run a GPU-accelerated Blender script and pull back its output directory:
    python3 Tools/cloud_gpu.py blender Tools/blender/build_hero.py \\
        --sync-out SourceAssets/generated/hero -- --out-dir SourceAssets/generated/hero

    # Run a pure-Python GPU/CUDA or texture generator script:
    python3 Tools/cloud_gpu.py py Tools/assets/generate_textures.py \\
        --sync-out SourceAssets/generated/textures

    # Run a quick remote command:
    python3 Tools/cloud_gpu.py ssh "nvidia-smi && vulkaninfo --summary | head -n 30"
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
STATE_PATH = Path.home() / ".cache" / "spacegame_cloud_gpu.json"
TOOLS_SYNC_LOCK = Path("/tmp/spacegame_cloud_gpu_sync_tools.lock")

QUOTA_OD_GVT = "L-DB2E81BA"
QUOTA_SPOT_GVT = "L-3819A6DF"

GPU_INSTANCE_SPECS: dict[str, dict[str, Any]] = {
    "g6.4xlarge": {"vcpus": 16, "ram_gb": 64, "gpu": "NVIDIA L4 (24 GB VRAM)", "od_hr": 1.3232},
    "g6.2xlarge": {"vcpus": 8, "ram_gb": 32, "gpu": "NVIDIA L4 (24 GB VRAM)", "od_hr": 0.9776},
    "g5.4xlarge": {"vcpus": 16, "ram_gb": 64, "gpu": "NVIDIA A10G (24 GB VRAM)", "od_hr": 1.6240},
    "g5.2xlarge": {"vcpus": 8, "ram_gb": 32, "gpu": "NVIDIA A10G (24 GB VRAM)", "od_hr": 1.2120},
}

DEFAULT_CONFIG: dict[str, Any] = {
    "profile": os.environ.get("SPACEGAME_AWS_PROFILE", "default"),
    "region": os.environ.get("SPACEGAME_AWS_REGION", "us-east-1"),
    "instance_id": os.environ.get("SPACEGAME_GPU_INSTANCE_ID", ""),
    "instance_name": "spacegame-gpu-workstation",
    "instance_type": "g6.4xlarge",
    "lifecycle": "spot",
    "security_group_id": os.environ.get("SPACEGAME_AWS_SG_ID", ""),
    "security_group_name": "spacegame-gpu-sg",
    "vpc_id": os.environ.get("SPACEGAME_AWS_VPC_ID", ""),
    "key_name": os.environ.get("SPACEGAME_SSH_KEY_NAME", ""),
    "key_path": os.environ.get("SPACEGAME_SSH_KEY", str(Path.home() / ".ssh" / "id_ed25519")),
    "remote_user": "ubuntu",
    "remote_work": "/home/ubuntu/work",
    "ami_id": "ami-0ba1ac2e319bff082",
    "volume_gb": 120,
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


def get_gpu_quotas(state: dict[str, Any]) -> dict[str, float]:
    od_data = run_aws(
        state,
        ["service-quotas", "get-service-quota", "--service-code", "ec2", "--quota-code", QUOTA_OD_GVT],
    )
    spot_data = run_aws(
        state,
        ["service-quotas", "get-service-quota", "--service-code", "ec2", "--quota-code", QUOTA_SPOT_GVT],
    )
    return {
        "on_demand_vcpu": float(od_data.get("Quota", {}).get("Value", 0.0)),
        "spot_vcpu": float(spot_data.get("Quota", {}).get("Value", 0.0)),
    }


def get_pending_gpu_quota_cases(state: dict[str, Any]) -> list[dict[str, Any]]:
    data = run_aws(
        state,
        ["service-quotas", "list-requested-service-quota-change-history", "--service-code", "ec2"],
    )
    out = []
    for req in data.get("RequestedQuotas", []):
        if req.get("QuotaCode") in (QUOTA_OD_GVT, QUOTA_SPOT_GVT):
            out.append(req)
    return out


def find_latest_dlami(state: dict[str, Any]) -> tuple[str, str]:
    data = run_aws(
        state,
        [
            "ec2",
            "describe-images",
            "--owners",
            "amazon",
            "--filters",
            "Name=name,Values=Deep Learning Base OSS Nvidia Driver GPU AMI (Ubuntu 24.04)*",
            "Name=architecture,Values=x86_64",
            "Name=state,Values=available",
        ],
    )
    images = sorted(data.get("Images", []), key=lambda x: x.get("CreationDate", ""))
    if not images:
        raise RuntimeError(
            "No AWS Deep Learning Base OSS Nvidia Driver GPU AMI (Ubuntu 24.04) found in "
            f"{state['region']}."
        )
    latest = images[-1]
    return latest["ImageId"], latest["Name"]


def describe_worker(state: dict[str, Any], *, allow_missing: bool = False) -> dict[str, Any] | None:
    instance_id = state.get("instance_id", "").strip()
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
            state["instance_type"] = inst.get("InstanceType", state["instance_type"])
            for sg in inst.get("SecurityGroups", []):
                if sg.get("GroupName") == state["security_group_name"]:
                    state["security_group_id"] = sg["GroupId"]
            save_state(state)
            return inst

    if allow_missing:
        return None
    raise RuntimeError(
        f"No active/stopped EC2 GPU workstation found for {state['instance_name']} "
        f"(profile={state['profile']}, region={state['region']}). "
        "Run 'python3 Tools/cloud_gpu.py quota' then 'python3 Tools/cloud_gpu.py provision'."
    )


def ensure_security_group(state: dict[str, Any]) -> str:
    sg_id = state.get("security_group_id", "").strip()
    if sg_id:
        try:
            data = run_aws(state, ["ec2", "describe-security-groups", "--group-ids", sg_id])
            if data.get("SecurityGroups"):
                return sg_id
        except RuntimeError:
            pass

    data = run_aws(
        state,
        [
            "ec2",
            "describe-security-groups",
            "--filters",
            f"Name=group-name,Values={state['security_group_name']}",
        ],
    )
    groups = data.get("SecurityGroups", [])
    if groups:
        sg_id = groups[0]["GroupId"]
        state["security_group_id"] = sg_id
        save_state(state)
        return sg_id

    created = run_aws(
        state,
        [
            "ec2",
            "create-security-group",
            "--group-name",
            state["security_group_name"],
            "--description",
            "Hardened SSH-only security group for SpaceGame AWS NVIDIA GPU Workstation",
            "--vpc-id",
            state["vpc_id"],
            "--tag-specifications",
            f"ResourceType=security-group,Tags=[{{Key=Name,Value={state['security_group_name']}}},{{Key=Project,Value=space-game-unreal}}]",
        ],
    )
    sg_id = created["GroupId"]
    state["security_group_id"] = sg_id
    save_state(state)
    return sg_id


def ensure_sg_allows_my_ip(state: dict[str, Any], sg_id: str, my_ip: str) -> bool:
    """Ensures TCP/22 ingress on sg_id allows ONLY my_ip/32. Returns True if updated."""
    target_cidr = f"{my_ip}/32"
    data = run_aws(state, ["ec2", "describe-security-groups", "--group-ids", sg_id])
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
    assert inst is not None
    inst_state = inst.get("State", {}).get("Name", "unknown")
    ip = inst.get("PublicIpAddress", "")
    if inst_state != "running" or not ip:
        raise RuntimeError(
            f"GPU workstation {inst.get('InstanceId')} is '{inst_state}' (IP: {ip or 'none'}). "
            f"Run: python3 Tools/cloud_gpu.py up"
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
            mkdir_res = run_ssh_capture(state, ip, f"mkdir -p {shlex.quote(remote_work)}/Tools", timeout=15)
            if mkdir_res.returncode != 0:
                raise RuntimeError(f"Failed to create remote Tools dir: {mkdir_res.stderr.strip()}")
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
        print(f"[cloud_gpu] Warning: remote --sync-out path not found: {rel}", file=sys.stderr)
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

def cmd_quota(args: argparse.Namespace) -> int:
    state = load_state()
    quotas = get_gpu_quotas(state)
    cases = get_pending_gpu_quota_cases(state)

    print(f"Region          : {state['region']} (profile={state['profile']})")
    print(f"On-Demand G/VT  : {quotas['on_demand_vcpu']:.0f} vCPUs ({QUOTA_OD_GVT})")
    print(f"Spot G/VT       : {quotas['spot_vcpu']:.0f} vCPUs ({QUOTA_SPOT_GVT})")

    if cases:
        print("\nQuota Increase Requests:")
        for req in cases:
            print(
                f"  - {req.get('QuotaCode')} -> {req.get('DesiredValue'):.0f} vCPUs | "
                f"Status={req.get('Status')} | Case={req.get('CaseId', 'pending')} | "
                f"Created={req.get('Created', '')}"
            )

    # Fetch live Spot prices
    spot_data = run_aws(
        state,
        [
            "ec2",
            "describe-spot-price-history",
            "--instance-types",
            "g6.4xlarge",
            "g6.2xlarge",
            "g5.4xlarge",
            "g5.2xlarge",
            "--product-descriptions",
            "Linux/UNIX",
            "--max-items",
            "24",
        ],
    )
    cheapest: dict[str, tuple[float, str]] = {}
    for item in spot_data.get("SpotPriceHistory", []):
        itype = item["InstanceType"]
        price = float(item["SpotPrice"])
        az = item["AvailabilityZone"]
        if itype not in cheapest or price < cheapest[itype][0]:
            cheapest[itype] = (price, az)

    print("\nGPU Instance Options (us-east-1):")
    for itype, spec in GPU_INSTANCE_SPECS.items():
        spot_str = (
            f"${cheapest[itype][0]:.4f}/hr ({cheapest[itype][1]})"
            if itype in cheapest
            else "n/a"
        )
        print(
            f"  - {itype:11s} | {spec['vcpus']:2d} vCPU, {spec['ram_gb']:2d} GB RAM, {spec['gpu']:24s} | "
            f"Spot: {spot_str:24s} | On-Demand: ${spec['od_hr']:.4f}/hr"
        )

    if quotas["on_demand_vcpu"] < 8 and quotas["spot_vcpu"] < 8:
        print(
            "\n[cloud_gpu] BLOCKED: G/VT vCPU quota is currently 0. "
            "Wait for AWS Support approval on the open cases above, then run:\n"
            "  python3 Tools/cloud_gpu.py provision"
        )
        return 2

    print("\n[cloud_gpu] Quota READY! Run: python3 Tools/cloud_gpu.py provision")
    return 0


def cmd_provision(args: argparse.Namespace) -> int:
    state = load_state()

    existing = describe_worker(state, allow_missing=True)
    old_instance_id = ""
    if existing is not None:
        if not getattr(args, "replace", False):
            print(
                f"[cloud_gpu] GPU workstation already exists: {existing['InstanceId']} "
                f"({existing.get('InstanceType')}, state={existing.get('State', {}).get('Name')})."
            )
            print("[cloud_gpu] Run 'python3 Tools/cloud_gpu.py up' to start/connect (or pass --replace to relocate to an open AZ).")
            return 0
        old_instance_id = existing["InstanceId"]
        print(
            f"[cloud_gpu] --replace set: will launch a fresh GPU workstation in an open AZ "
            f"and terminate stranded {old_instance_id} only after launch succeeds."
        )

    quotas = get_gpu_quotas(state)
    od_vcpu = quotas["on_demand_vcpu"]
    spot_vcpu = quotas["spot_vcpu"]

    # Pick lifecycle & instance type based on quota
    lifecycle = args.lifecycle
    if lifecycle == "auto":
        if spot_vcpu >= 8:
            lifecycle = "spot"
        elif od_vcpu >= 8:
            lifecycle = "on-demand"
        else:
            cases = get_pending_gpu_quota_cases(state)
            case_str = ", ".join(
                f"{c.get('QuotaCode')}={c.get('Status')} (Case {c.get('CaseId', 'n/a')})" for c in cases
            )
            raise RuntimeError(
                f"G/VT GPU vCPU quota is 0 (On-Demand={od_vcpu:.0f}, Spot={spot_vcpu:.0f}). "
                f"Cannot launch NVIDIA GPU instance until AWS Support approves quota increase. "
                f"Open cases: {case_str or 'none'}."
            )

    avail_vcpu = spot_vcpu if lifecycle == "spot" else od_vcpu
    if args.instance_type == "auto":
        if avail_vcpu >= 16:
            candidates = ["g6.4xlarge", "g5.4xlarge", "g6.2xlarge", "g5.2xlarge"]
        elif avail_vcpu >= 8:
            candidates = ["g6.2xlarge", "g5.2xlarge"]
        else:
            raise RuntimeError(
                f"Insufficient {lifecycle} G/VT quota ({avail_vcpu:.0f} vCPUs; need >= 8)."
            )
    else:
        need = GPU_INSTANCE_SPECS[args.instance_type]["vcpus"]
        if avail_vcpu < need:
            raise RuntimeError(
                f"{args.instance_type} requires {need} vCPUs, but {lifecycle} G/VT quota is {avail_vcpu:.0f}."
            )
        candidates = [args.instance_type]

    sg_id = ensure_security_group(state)
    my_ip = fetch_public_ip()
    ensure_sg_allows_my_ip(state, sg_id, my_ip)
    print(f"[cloud_gpu] Hardened Security Group {sg_id} TCP/22 -> {my_ip}/32")

    ami_id, ami_name = find_latest_dlami(state)
    print(f"[cloud_gpu] Selected AMI: {ami_id} ({ami_name})")

    volume_gb = max(int(args.volume_gb), 80)
    block_device = json.dumps(
        [
            {
                "DeviceName": "/dev/sda1",
                "Ebs": {
                    "VolumeSize": volume_gb,
                    "VolumeType": "gp3",
                    "Iops": 3000,
                    "Throughput": 250,
                    "Encrypted": True,
                    "DeleteOnTermination": True,
                },
            }
        ]
    )

    launched_inst = None
    last_err = ""
    az_order = ["us-east-1f", "us-east-1a", "us-east-1b", "us-east-1d", "us-east-1c"]
    for itype in candidates:
        for az in az_order:
            run_args = [
                "ec2",
                "run-instances",
                "--image-id",
                ami_id,
                "--instance-type",
                itype,
                "--placement",
                f"AvailabilityZone={az}",
                "--key-name",
                state["key_name"],
                "--security-group-ids",
                sg_id,
                "--block-device-mappings",
                block_device,
                "--metadata-options",
                "HttpTokens=required,HttpEndpoint=enabled,HttpPutResponseHopLimit=2",
                "--instance-initiated-shutdown-behavior",
                "stop",
                "--tag-specifications",
                (
                    f"ResourceType=instance,Tags=[{{Key=Name,Value={state['instance_name']}}},"
                    "{Key=Project,Value=space-game-unreal},{Key=Role,Value=gpu-workstation}]"
                ),
                (
                    f"ResourceType=volume,Tags=[{{Key=Name,Value={state['instance_name']}-root}},"
                    "{Key=Project,Value=space-game-unreal}]"
                ),
            ]
            if lifecycle == "spot":
                run_args.extend(
                    [
                        "--instance-market-options",
                        "MarketType=spot,SpotOptions={SpotInstanceType=persistent,InstanceInterruptionBehavior=stop}",
                    ]
                )

            print(f"[cloud_gpu] Launching {itype} in {az} ({lifecycle}, {volume_gb} GB encrypted gp3, IMDSv2)...")
            try:
                resp = run_aws(state, run_args)
                launched_inst = resp["Instances"][0]
                break
            except RuntimeError as exc:
                last_err = str(exc)
                if "InsufficientInstanceCapacity" in last_err or "SpotMaxPriceTooLow" in last_err or "Unsupported" in last_err:
                    print(f"[cloud_gpu] Capacity unavailable for {itype} in {az}, trying next AZ...", file=sys.stderr)
                    continue
                raise
        if launched_inst:
            break

    if not launched_inst:
        raise RuntimeError(f"Failed to launch any GPU instance candidate: {last_err}")

    inst_id = launched_inst["InstanceId"]
    inst_type = launched_inst["InstanceType"]
    state["instance_id"] = inst_id
    state["instance_type"] = inst_type
    state["lifecycle"] = lifecycle
    state["ami_id"] = ami_id
    state["volume_gb"] = volume_gb
    save_state(state)

    print(f"[cloud_gpu] Launched {inst_id} ({inst_type}). Waiting for running state...")
    run_aws(state, ["ec2", "wait", "instance-running", "--instance-ids", inst_id], parse_json=False)
    if old_instance_id and old_instance_id != inst_id:
        print(f"[cloud_gpu] New GPU {inst_id} is running! Terminating stranded {old_instance_id}...")
        run_aws(state, ["ec2", "terminate-instances", "--instance-ids", old_instance_id])

    inst = describe_worker(state)
    assert inst is not None
    ip = inst.get("PublicIpAddress", "")
    if not ip:
        raise RuntimeError(f"Instance {inst_id} has no PublicIpAddress.")
    state["last_public_ip"] = ip
    save_state(state)

    print(f"[cloud_gpu] Waiting for SSH on {ip}...")
    deadline = time.time() + 180
    ssh_ok = False
    while time.time() < deadline:
        try:
            probe = run_ssh_capture(state, ip, "true", timeout=10)
            if probe.returncode == 0:
                ssh_ok = True
                break
        except subprocess.TimeoutExpired:
            pass
        time.sleep(4)
    if not ssh_ok:
        raise RuntimeError(f"Timed out waiting for SSH on {ip}")

    print("[cloud_gpu] Uploading Tools/ and running bootstrap_gpu.sh...")
    rsync_push_tools(state, ip)
    boot_cmd = (
        f"chmod +x {shlex.quote(state['remote_work'])}/Tools/aws_workstation/bootstrap_gpu.sh && "
        f"bash {shlex.quote(state['remote_work'])}/Tools/aws_workstation/bootstrap_gpu.sh"
    )
    proc = subprocess.run([*ssh_base_args(state), ssh_target(state, ip), boot_cmd])
    if proc.returncode != 0:
        raise RuntimeError(f"bootstrap_gpu.sh failed with exit {proc.returncode}")

    if not args.skip_benchmark:
        print("\n[cloud_gpu] Running live Cycles OptiX/CUDA GPU benchmark...")
        bench_args = argparse.Namespace(
            script="Tools/aws_workstation/benchmark_optix.py",
            sync_in=[],
            sync_out=["SourceAssets/generated/gpu_benchmark"],
            no_sync_tools=True,
            sync_out_on_error=False,
            script_args=["--out-dir", "SourceAssets/generated/gpu_benchmark"],
        )
        rc = run_remote_job(bench_args, mode="blender")
        if rc != 0:
            raise RuntimeError(f"GPU benchmark failed with exit {rc}")

    print(f"\n[cloud_gpu] GPU Workstation READY & RUNNING: {inst_id} ({inst_type}) @ {ip}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    state = load_state()
    inst = describe_worker(state, allow_missing=True)

    if inst is None:
        print(f"Instance    : (not provisioned yet — name={state['instance_name']})")
        print(f"Sec Group   : {state['security_group_id']} ({state['security_group_name']})")
        quotas = get_gpu_quotas(state)
        print(
            f"G/VT Quotas : On-Demand={quotas['on_demand_vcpu']:.0f} vCPUs ({QUOTA_OD_GVT}), "
            f"Spot={quotas['spot_vcpu']:.0f} vCPUs ({QUOTA_SPOT_GVT})"
        )
        print("Next step   : python3 Tools/cloud_gpu.py quota  |  python3 Tools/cloud_gpu.py provision")
        return 0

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
        print("GPU Stack   : not running (run 'python3 Tools/cloud_gpu.py up' to start)")
        return 0

    try:
        probe = run_ssh_capture(
            state,
            ip,
            "nvidia-smi --query-gpu=name,memory.total,utilization.gpu,driver_version --format=csv,noheader | head -n 1 && "
            "blender --version | head -n 1 && "
            "vulkaninfo --summary 2>/dev/null | grep -E 'deviceName|apiVersion' | head -n 2 | tr '\\n' ' ' && echo '' && "
            "echo JOBS=$( (pgrep -x blender; pgrep -u ubuntu -x python3) 2>/dev/null | wc -l ) && "
            "echo LOAD=$(cut -d' ' -f1-3 /proc/loadavg)",
            timeout=15,
        )
        if probe.returncode == 0:
            lines = [ln.strip() for ln in probe.stdout.splitlines() if ln.strip()]
            if len(lines) >= 1:
                print(f"GPU         : {lines[0]}")
            if len(lines) >= 2:
                print(f"Blender     : READY ({lines[1]})")
            if len(lines) >= 3:
                print(f"Vulkan      : {lines[2]}")
            if len(lines) >= 4:
                print(f"Worker Load : {' | '.join(lines[3:])}")
        else:
            print(f"GPU Stack   : SSH unreachable ({probe.stderr.strip() or 'run up to refresh SG IP'})")
    except subprocess.TimeoutExpired:
        print("GPU Stack   : SSH timed out (Mac public IP may have changed — run 'python3 Tools/cloud_gpu.py up')")

    return 0


def ensure_ue58_ebs_mounted(state: dict[str, Any], ip: str) -> None:
    """Idempotently mount the persistent >300G ext4 UE 5.8 EBS partition at /mnt/ue58."""
    mount_script = (
        "set -euo pipefail; "
        "MNT=/mnt/ue58; "
        "CHECK_DIR=/mnt/ue58/home/ubuntu/work/Content; "
        "if mountpoint -q \"$MNT\"; then "
        "  SRC=$(findmnt -no SOURCE \"$MNT\" 2>/dev/null || echo unknown); "
        "  if [ -d \"$CHECK_DIR\" ]; then "
        "    echo \"ALREADY_MOUNTED $SRC\"; exit 0; "
        "  else "
        "    echo \"MOUNTED_MISSING_CONTENT $SRC\"; exit 2; "
        "  fi; "
        "fi; "
        "FOUND=0; "
        "while read -r dev size fstype mnt; do "
        "  [ -n \"${dev:-}\" ] || continue; "
        "  if [ \"${fstype:-}\" = \"ext4\" ] && [ -z \"${mnt:-}\" ] && [ \"${size:-0}\" -gt 322122547200 ]; then "
        "    FOUND=1; "
        "    sudo mkdir -p \"$MNT\"; "
        "    if sudo mount \"$dev\" \"$MNT\"; then "
        "      if [ -d \"$CHECK_DIR\" ]; then "
        "        echo \"MOUNTED $dev\"; exit 0; "
        "      fi; "
        "      sudo umount \"$MNT\" || true; "
        "    fi; "
        "  fi; "
        "done < <(sudo lsblk -b -rnpo NAME,SIZE,FSTYPE,MOUNTPOINT); "
        "if [ -L /home/ubuntu/work/Saved ] || [ -L /home/ubuntu/work/Content ]; then "
        "  echo \"MISSING_UE58_VOLUME found_candidates=$FOUND\"; exit 3; "
        "fi; "
        "echo \"NO_UE58_VOLUME\""
    )
    res = run_ssh_capture(state, ip, f"bash -c {shlex.quote(mount_script)}", timeout=30)
    out = res.stdout.strip()
    err = res.stderr.strip()
    if res.returncode == 0:
        if out.startswith("ALREADY_MOUNTED "):
            dev = out.split(" ", 1)[1]
            print(f"[cloud_gpu] UE58 EBS already mounted: {dev} -> /mnt/ue58 (Content verified)")
        elif out.startswith("MOUNTED "):
            dev = out.split(" ", 1)[1]
            print(f"[cloud_gpu] Auto-mounted UE58 EBS: {dev} -> /mnt/ue58 (Content verified)")
        elif out == "NO_UE58_VOLUME":
            pass
        else:
            print(f"[cloud_gpu] UE58 EBS check: {out}")
        return
    raise RuntimeError(
        f"Failed to mount/verify persistent UE58 EBS volume at /mnt/ue58 "
        f"(exit={res.returncode}, out={out!r}, err={err!r})"
    )


def cmd_up(args: argparse.Namespace) -> int:
    state = load_state()
    inst = describe_worker(state)
    assert inst is not None
    inst_id = inst["InstanceId"]
    inst_state = inst.get("State", {}).get("Name", "unknown")

    sg_id = state.get("security_group_id", "")
    for sg in inst.get("SecurityGroups", []):
        if sg.get("GroupName") == state["security_group_name"] or not sg_id:
            sg_id = sg["GroupId"]
            break

    my_ip = fetch_public_ip()
    if sg_id:
        changed = ensure_sg_allows_my_ip(state, sg_id, my_ip)
        state["security_group_id"] = sg_id
        if changed:
            print(f"[cloud_gpu] Updated Security Group {sg_id} TCP/22 -> {my_ip}/32")
        else:
            print(f"[cloud_gpu] Security Group {sg_id} already allows TCP/22 from {my_ip}/32")

    if inst_state == "stopping":
        print(f"[cloud_gpu] Waiting for {inst_id} to finish stopping...")
        run_aws(state, ["ec2", "wait", "instance-stopped", "--instance-ids", inst_id], parse_json=False)
        inst_state = "stopped"

    if inst_state == "stopped":
        print(f"[cloud_gpu] Starting GPU EC2 instance {inst_id}...")
        run_aws(state, ["ec2", "start-instances", "--instance-ids", inst_id])
        run_aws(state, ["ec2", "wait", "instance-running", "--instance-ids", inst_id], parse_json=False)
    elif inst_state == "pending":
        print(f"[cloud_gpu] Waiting for GPU EC2 instance {inst_id} to enter running state...")
        run_aws(state, ["ec2", "wait", "instance-running", "--instance-ids", inst_id], parse_json=False)
    elif inst_state == "running":
        print(f"[cloud_gpu] Instance {inst_id} is already running.")
    else:
        raise RuntimeError(f"Cannot start instance {inst_id} in state '{inst_state}'.")

    inst = describe_worker(state)
    assert inst is not None
    ip = inst.get("PublicIpAddress", "")
    if not ip:
        raise RuntimeError(f"Instance {inst_id} is running but has no PublicIpAddress.")

    state["last_public_ip"] = ip
    save_state(state)

    print(f"[cloud_gpu] Waiting for SSH & NVIDIA GPU on {ip}...")
    deadline = time.time() + 150
    last_err = ""
    while time.time() < deadline:
        try:
            probe = run_ssh_capture(
                state,
                ip,
                "touch /tmp/last_job_ts && mkdir -p /home/ubuntu/work && "
                "nvidia-smi --query-gpu=name,memory.total --format=csv,noheader | head -n 1 && "
                "blender --version | head -n 1",
                timeout=12,
            )
            if probe.returncode == 0:
                ensure_ue58_ebs_mounted(state, ip)
                lines = [ln.strip() for ln in probe.stdout.strip().splitlines() if ln.strip()]
                info = " | ".join(lines)
                print(f"[cloud_gpu] READY: {inst_id} @ {ip} ({info})")
                return 0
            last_err = probe.stderr.strip()
        except subprocess.TimeoutExpired:
            last_err = "SSH connect timeout"
        time.sleep(3)

    raise RuntimeError(f"Timed out waiting for SSH on {ip}: {last_err}")


def cmd_stop(args: argparse.Namespace) -> int:
    state = load_state()
    inst = describe_worker(state)
    assert inst is not None
    inst_id = inst["InstanceId"]
    inst_state = inst.get("State", {}).get("Name", "unknown")

    if inst_state == "stopped":
        print(f"[cloud_gpu] Instance {inst_id} is already stopped ($0/hr compute).")
        return 0

    print(f"[cloud_gpu] Stopping {inst_id} ({inst_state} -> stopped)...")
    run_aws(state, ["ec2", "stop-instances", "--instance-ids", inst_id])
    state["last_public_ip"] = ""
    save_state(state)

    if not args.no_wait:
        run_aws(state, ["ec2", "wait", "instance-stopped", "--instance-ids", inst_id], parse_json=False)
        print(f"[cloud_gpu] Stopped {inst_id} cleanly ($0/hr compute).")
    else:
        print(f"[cloud_gpu] Stop requested for {inst_id}.")
    return 0


def run_remote_job(args: argparse.Namespace, *, mode: str) -> int:
    state = load_state()
    script_rel = normalize_relpath(args.script)
    local_script = REPO_ROOT / script_rel
    if not local_script.is_file():
        print(f"[cloud_gpu] Error: script not found: {local_script}", file=sys.stderr)
        return 2

    ip = resolve_running_ip(state)
    remote_work = state["remote_work"].rstrip("/")

    if not args.no_sync_tools:
        rsync_push_tools(state, ip)

    for rel_in in args.sync_in or []:
        rsync_push_path(state, ip, rel_in)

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
        f"SPACEGAME_GPU_WORKER=1 CYCLES_DEVICE=OPTIX {exec_str}; "
        f"rc=$?; touch /tmp/last_job_ts; exit $rc"
    )

    t0 = time.time()
    ssh_cmd = [*ssh_base_args(state), ssh_target(state, ip), remote_cmd]
    proc = subprocess.run(ssh_cmd)
    elapsed = time.time() - t0

    if proc.returncode != 0:
        print(
            f"[cloud_gpu] Remote {mode} job failed (exit {proc.returncode}) after {elapsed:.1f}s: {script_rel}",
            file=sys.stderr,
        )
        if not args.sync_out_on_error:
            return proc.returncode

    sync_outs = args.sync_out if args.sync_out else ["SourceAssets/generated"]
    for rel_out in sync_outs:
        rsync_pull_path(state, ip, rel_out)

    print(
        f"[cloud_gpu] Completed {mode} job in {elapsed:.1f}s "
        f"(synced: {', '.join(sync_outs)})",
        flush=True,
    )
    return proc.returncode


def cmd_benchmark(args: argparse.Namespace) -> int:
    bench_args = argparse.Namespace(
        script="Tools/aws_workstation/benchmark_optix.py",
        sync_in=[],
        sync_out=["SourceAssets/generated/gpu_benchmark"],
        no_sync_tools=False,
        sync_out_on_error=False,
        script_args=[
            "--out-dir",
            "SourceAssets/generated/gpu_benchmark",
            "--samples",
            str(args.samples),
        ],
    )
    return run_remote_job(bench_args, mode="blender")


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
        prog="cloud_gpu.py",
        description="Provision and run GPU-accelerated Blender Cycles OptiX/CUDA & Python jobs on AWS EC2.",
    )
    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_quota = sub.add_parser("quota", help="Check AWS G/VT GPU vCPU quotas, pending cases, and live Spot prices.")
    p_quota.set_defaults(func=cmd_quota)

    p_prov = sub.add_parser(
        "provision",
        help="Provision hardened NVIDIA GPU EC2 workstation, bootstrap Blender 5.2.1 + Vulkan, and benchmark OptiX.",
    )
    p_prov.add_argument(
        "--instance-type",
        choices=["auto", *GPU_INSTANCE_SPECS.keys()],
        default="auto",
        help="GPU instance type (default: auto selects best within quota, preferring g6.4xlarge).",
    )
    p_prov.add_argument(
        "--lifecycle",
        choices=["auto", "spot", "on-demand"],
        default="auto",
        help="Spot (persistent, stop on interrupt) or On-Demand (default: auto prefers Spot if quota allows).",
    )
    p_prov.add_argument(
        "--volume-gb",
        type=int,
        default=120,
        help="Encrypted gp3 root volume size in GB (default: 120).",
    )
    p_prov.add_argument(
        "--skip-benchmark",
        action="store_true",
        help="Skip running the post-bootstrap Cycles OptiX benchmark.",
    )
    p_prov.add_argument(
        "--replace",
        action="store_true",
        help="Relocate to an open AZ if existing stopped GPU instance hits InsufficientInstanceCapacity.",
    )
    p_prov.set_defaults(func=cmd_provision)

    p_status = sub.add_parser("status", help="Show GPU workstation state, GPU health, Blender & Vulkan readiness.")
    p_status.set_defaults(func=cmd_status)

    p_up = sub.add_parser("up", help="Update SG /32 IP, start GPU workstation if stopped, wait for SSH & GPU.")
    p_up.set_defaults(func=cmd_up)

    p_stop = sub.add_parser("stop", help="Stop GPU workstation EC2 instance ($0/hr compute).")
    p_stop.add_argument("--no-wait", action="store_true", help="Do not wait for stopped state.")
    p_stop.set_defaults(func=cmd_stop)

    p_bench = sub.add_parser("benchmark", help="Run the 100k-tri Cycles OptiX/CUDA GPU benchmark.")
    p_bench.add_argument("--samples", type=int, default=64, help="Cycles samples (default: 64).")
    p_bench.set_defaults(func=cmd_benchmark)

    for mode, help_text in (
        ("blender", "Run a headless Blender Python script on the AWS NVIDIA GPU workstation."),
        ("py", "Run a Python 3 script on the AWS NVIDIA GPU workstation."),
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

    p_ssh = sub.add_parser("ssh", help="Run a shell command on the GPU workstation (or open interactive shell).")
    p_ssh.add_argument("remote_cmd", nargs=argparse.REMAINDER, help="Command to execute on workstation.")
    p_ssh.set_defaults(func=cmd_ssh)

    return parser


def main(argv: list[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()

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
        print(f"[cloud_gpu] ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

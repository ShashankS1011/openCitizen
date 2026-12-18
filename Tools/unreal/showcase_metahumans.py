#!/usr/bin/env python3
"""Headless AWS NVIDIA L4 UE 5.8.4 Vulkan SM6 live in-game MetaHuman showcase runner.

Captures 4 1600x900 live in-game SpaceGame screenshots at Timberline Cross (arden_loc_32)
featuring our assembled UE 5.8 MetaHumans wearing UE's default shipped DefaultGarment clothes:
  1. Saved/Shots/mh_ingame_1_cast_lineup_in_world.png
  2. Saved/Shots/mh_ingame_2_hero_portraits_closeup.png
  3. Saved/Shots/mh_ingame_3_street_and_ship_scale.png
  4. Saved/Shots/mh_ingame_4_diverse_crowd_mix.png

Usage:
    python3 Tools/unreal/showcase_metahumans.py
    python3 Tools/unreal/showcase_metahumans.py --res-x 1600 --res-y 900
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "Tools"))

import cloud_gpu  # noqa: E402
import cloud_ue  # noqa: E402


def wait_for_aws_editor_idle(state: dict, ip: str, max_wait_s: int = 600) -> None:
    deadline = time.time() + max_wait_s
    while time.time() < deadline:
        res = cloud_gpu.run_ssh_capture(
            state, ip, "ps -eo comm | grep -q '^UnrealEditor' && echo BUSY || echo IDLE", timeout=15
        )
        if res.stdout.strip() == "IDLE":
            return
        print("[mh_showcase] Waiting for another UnrealEditor process on AWS to finish...", flush=True)
        time.sleep(10)
    raise RuntimeError("Timed out waiting for AWS UnrealEditor to become idle")


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture 4 live in-game UE 5.8 MetaHuman screenshots on AWS L4.")
    parser.add_argument("--res-x", type=int, default=1600)
    parser.add_argument("--res-y", type=int, default=900)
    parser.add_argument("--timeout", type=int, default=1800)
    args = parser.parse_args()

    state = cloud_gpu.load_state()
    ip = cloud_gpu.resolve_running_ip(state)
    wait_for_aws_editor_idle(state, ip)

    rc = cloud_ue._run_offscreen_showcase(
        state,
        ip,
        "MetaHumanShowcase",
        ["-PlanetMetaHumanShowcase"],
        "[mh_showcase] done",
        "mh_ingame_*.png",
        ("[mh_showcase]", "[site]", "[perf]"),
        timeout_s=args.timeout,
        res_x=args.res_x,
        res_y=args.res_y,
    )
    return rc


if __name__ == "__main__":
    raise SystemExit(main())

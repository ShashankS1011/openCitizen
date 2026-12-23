#!/usr/bin/env python3
"""SpaceGame Automated QA Harness Runner (`Tools/qa/auto_qa_runner.py`).

Turnkey orchestrator for syncing C++ source to AWS GPU Machine #1, incrementally compiling
ONLY the `SpaceGame Linux Development` binary (~40-90 s), dropping it straight into the
packaged Linux archive (`/mnt/ue58/Builds/SpaceGame_v0.4_Linux/Linux/SpaceGame/Binaries/Linux/SpaceGame`)
without re-cooking the 13 GB pak, running the `-AutoQA` 6-suite / 34-scenario offscreen sweep
under a hard wall-clock watchdog (`timeout 900`), downloading `auto_qa_metrics.json`, logs, and
PNGs, generating 6 crisp labeled JPEG contact sheets (`< 850 KB` each), and printing a structured
Pass/Fail scorecard.

Example:
    python3 Tools/qa/auto_qa_runner.py --host <GPU_HOST_IP> --suite all --wave wave1
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

# Auto-reexec into a Python environment with Pillow if the active interpreter lacks PIL.
try:
    from PIL import Image, ImageDraw, ImageFont  # type: ignore[import-not-found]
except ModuleNotFoundError:
    for candidate in (
        "/opt/homebrew/bin/python3",
        "/Library/Frameworks/Python.framework/Versions/3.12/bin/python3",
        "/usr/local/bin/python3",
    ):
        if candidate != sys.executable and Path(candidate).is_file():
            os.execv(candidate, [candidate, *sys.argv])
    raise

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_HOST = os.environ.get("SPACEGAME_GPU_HOST", "")
DEFAULT_USER = os.environ.get("SPACEGAME_GPU_USER", "ubuntu")
DEFAULT_KEY = os.environ.get("SPACEGAME_SSH_KEY", str(Path.home() / ".ssh" / "id_ed25519"))
DEFAULT_REMOTE_WORK = "/home/ubuntu/work"
DEFAULT_REMOTE_UE_ROOT = "/home/ubuntu/UnrealEngine"
DEFAULT_ARCHIVE_DIR = "/mnt/ue58/Builds/SpaceGame_v0.4_Linux"
DEFAULT_COORDINATOR_SHOTS = REPO_ROOT / "Saved" / "Review"

SUITE_SHEETS: list[tuple[str, str, str, tuple[int, int]]] = [
    ("motion_cam",    "sheet_01_motion_cam.jpg",    "Suite 1: Motion, Grounding, Grass & Ship Camera (01-06)", (3, 2)),
    ("meridian_deep", "sheet_02_meridian_deep.jpg", "Suite 2: Port Meridian Deep Audit (07-14)",               (4, 2)),
    ("mos_karran",    "sheet_03_mos_karran.jpg",    "Suite 3: Mos Karran & Kharis Redrock (15-19)",            (3, 2)),
    ("outposts",      "sheet_04_outposts.jpg",      "Suite 4: Planetary Outposts & Settlements (20-25)",       (3, 2)),
    ("stations",      "sheet_05_stations.jpg",      "Suite 5: Orbital Stations & Arden Orbit (26-29)",         (2, 2)),
    ("planets",       "sheet_06_planets.jpg",       "Suite 6: Natural Biomes, Grass & Water (30-34)",          (3, 2)),
    ("characters",    "sheet_07_characters.jpg",    "Crew and residents in Valehaven",                         (3, 2)),
    ("flight",        "sheet_08_flight.jpg",        "Wyvern flight dynamics",                                  (1, 1)),
    ("dialogue",      "sheet_09_dialogue.jpg",      "A local courier run in Valehaven",                         (3, 2)),
    ("tide_line",     "sheet_22_tide_line.jpg",       "Crescent Bay   /   Board, sail, walk and return",           (3, 2)),
    ("harbour",       "sheet_16_harbour.jpg",        "Meridian NEXT   /   The quays, ferry and waterbus",        (3, 3)),
    ("meridian_next", "sheet_10_meridian_next.jpg", "Meridian NEXT   /   Crown Quay, venues and transit",         (3, 4)),
    ("wyvern",        "sheet_11_wyvern.jpg",         "Wyvern   /   Walkaround, cockpit, takeoff and landing",     (3, 4)),
    ("introductions", "sheet_40_introductions.jpg",   "Guided walks   /   Valehaven and Highport", (2, 1)),
    ("city_walks",    "sheet_41_city_walks.jpg",      "Guided walks   /   Meridian and Mos Karris", (2, 1)),
    ("flight_album",  "sheet_63_flight_album.jpg",   "The window seat   /   Flight album", (2, 1)),
    ("guest_flight",  "sheet_47_guest_flight.jpg",   "Wyvern   /   Invitation, flight and cancellation", (3, 1)),
    ("pilot_stride",  "sheet_50_pilot_stride.jpg",   "Pilot   /   Start, stop, turn and crouch", (2, 2)),
    ("pilot_stairs",  "sheet_51_pilot_stairs.jpg",   "Meridian NEXT   /   Saffron Steps on foot", (2, 2)),
    ("pilot_bench",   "sheet_55_pilot_bench.jpg",    "Valehaven   /   Take a seat and stand up", (2, 1)),
    ("pilot_scanner", "sheet_61_pilot_scanner.jpg",  "Hand scanner   /   Reach, dial, stow and recovery", (2, 2)),
    ("questions",     "sheet_72_questions.jpg",     "Valehaven   /   Rock, paper, scissors", (3, 2)),
    ("replies",       "sheet_62_replies.jpg",        "Valehaven   /   Stories, interruptions and listening", (2, 2)),
    ("pilot_touch",   "sheet_64_pilot_touch.jpg",    "Wellhouse 07   /   Calling the lift", (2, 1)),
    ("resident_stride", "sheet_70_resident_stride.jpg", "Residents   /   Saffron Steps and the Arden foothills", (3, 1)),
    ("resident_attention", "sheet_71_resident_attention.jpg", "Valehaven   /   Turning, listening and passing by", (3, 1)),
    ("resident_corners", "sheet_74_resident_corners.jpg", "Valehaven   /   Rounding a corner and passing a neighbour", (2, 1)),
    ("controller",    "sheet_77_controller.jpg",     "Valehaven   /   Conversation and port services", (2, 1)),
    ("caravan",       "sheet_65_caravan.jpg",        "Mos Karris   /   Beyond the six gates", (2, 2)),
    ("archive_survey", "sheet_88_archive_survey.jpg", "Meridian   /   The last landing at Arden Library", (2, 2)),
    ("reading_survey", "sheet_98_reading_survey.jpg", "Meridian   /   At the reading tables", (2, 2)),
    ("souk_survey", "sheet_89_souk_survey.jpg", "Mos Karris   /   The two trading houses", (2, 2)),
    ("concourse_survey", "sheet_101_concourse_survey.jpg", "Meridian   /   Entrance halls", (2, 2)),
    ("dock_survey",   "sheet_100_dock_survey.jpg",  "Meridian   /   Landing aprons", (2, 2)),
    ("span_survey",   "sheet_95_span_survey.jpg",   "Meridian   /   Third Bell to East Foundry", (2, 2)),
    ("harbour_survey",   "sheet_99_harbour_survey.jpg",   "Meridian   /   Pilot landing and canal gardens", (2, 2)),
    ("block_survey", "sheet_107_block_survey.jpg", "Meridian   /   Built space across four districts", (2, 2)),
    ("cuts_survey", "sheet_109_cuts_survey.jpg", "Meridian   /   Service passages and trading lanes", (2, 2)),
    ("bends_survey", "sheet_110_bends_survey.jpg", "Meridian   /   Around the corner", (2, 2)),
    ("gardens_survey", "sheet_111_gardens_survey.jpg", "Meridian   /   Planted courts", (2, 2)),
    ("studios_survey", "sheet_112_studios_survey.jpg", "Meridian   /   Inside the block", (2, 2)),
    ("stairs_survey", "sheet_113_stairs_survey.jpg", "Meridian   /   From street to upper gallery", (2, 2)),
    ("calendar_survey", "sheet_114_calendar_survey.jpg", "Meridian   /   Calendar Court at street level", (2, 2)),
    ("tents_survey", "sheet_115_tents_survey.jpg", "Meridian   /   Where the market lanes meet", (2, 2)),
    ("museums_survey", "sheet_116_museums_survey.jpg", "Meridian   /   Street galleries and the orchard", (2, 2)),
    ("spires_survey", "sheet_117_spires_survey.jpg", "Meridian   /   District silhouettes", (2, 2)),
    ("foundry", "sheet_118_foundry.jpg", "Meridian   /   The four levels of the Foundry", (3, 4)),
    ("calyx", "sheet_119_calyx.jpg", "Meridian   /   The streets above the Calyx", (3, 4)),
    ("district_blocks", "sheet_120_district_blocks.jpg", "Meridian   /   A walk through the district", (4, 4)),
    ("windward_survey",  "sheet_106_windward_survey.jpg",  "Meridian   /   Balconies and high avenues", (2, 2)),
    ("gallery_survey",   "sheet_103_gallery_survey.jpg",   "Meridian   /   Canal trades and the west gardens", (2, 2)),
    ("homes_survey", "sheet_90_homes_survey.jpg", "Meridian   /   A window on the quay", (3, 2)),
    ("frontier_works", "sheet_92_frontier_works.jpg", "Hale, Pelagos and Pale   /   The outposts", (2, 3)),
    ("frontier_margins", "sheet_104_frontier_margins.jpg", "Frosthold, Tycho and Tidewatch   /   At the threshold", (2, 2)),
    ("district_roofs", "sheet_102_district_roofs.jpg", "Mos Karris   /   District rooflines", (2, 2)),
    ("medina_vista", "sheet_93_medina_vista.jpg", "Mos Karris   /   The roofs of the Medina", (2, 2)),
    ("shop_survey", "sheet_94_shop_survey.jpg", "Meridian   /   Hillside shops and the Grand Bazaar", (4, 2)),
    ("kharis_street", "sheet_96_kharis_street.jpg", "Mos Karris   /   Along the market lane", (2, 2)),
    ("kharis_fringe", "sheet_97_kharis_fringe.jpg", "Mos Karris   /   Beyond the wall", (2, 2)),
    ("kharis_facades", "sheet_105_kharis_facades.jpg", "Mos Karris   /   Street workshops", (2, 2)),
    ("kharis_type", "sheet_108_kharis_type.jpg", "Mos Karris   /   Foundry and street lettering", (2, 2)),
    ("archive_way", "sheet_66_archive_way.jpg", "Archive Way   /   Signals and the library van", (2, 2)),
    ("reading_room", "sheet_67_reading_room.jpg", "Meridian   /   The reading room and tea courts", (2, 2)),
    ("tea_gate", "sheet_68_tea_gate.jpg", "Saffron   /   The tea garden and letter tube", (2, 2)),
    ("civic_mail", "sheet_69_civic_mail.jpg", "Civic Mail   /   Round trip", (2, 2)),
    ("woodland",      "sheet_53_woodland.jpg",       "Arden   /   Cones, leaves and the forest floor", (2, 2)),
    ("marsh",         "sheet_46_marsh.jpg",          "Valehaven   /   Inlet, reed beds and gravel", (1, 3)),
    ("waterline",     "sheet_44_waterline.jpg",     "Arden   /   Current, shoreline and western swell", (2, 2)),
    ("contacts",      "sheet_43_contacts.jpg",        "Valehaven   /   Exchange numbers, call and meet", (1, 1)),
    ("meadow",        "sheet_42_meadow.jpg",          "Arden   /   Foothill pasture and boot contact", (2, 1)),
    ("courier",       "sheet_21_courier.jpg",         "Valehaven   /   Street delivery",                               (1, 1)),
    ("galley",        "sheet_18_galley.jpg",          "Service   /   Order, drink, sit and leave",                  (1, 1)),
    ("freight",       "sheet_29_freight.jpg",          "Rim Dispatch   /   Stalls, check-in and tender releases", (2, 2)),
    ("orbital_decks", "sheet_20_orbital_decks.jpg", "Highport and Anchorage   /   Arrival, service and rim shuttle", (3, 4)),
    ("neighbours",    "sheet_27_neighbours.jpg",      "On foot   /   Take a side and hear their answer",               (2, 1)),
    ("visitors",      "sheet_36_visitors.jpg",       "Valehaven   /   Bench conversation, crossing and portrait",     (3, 1)),
    ("arrival",       "sheet_35_arrival.jpg",        "First arrival   /   On foot beside the Wyvern",               (1, 1)),
    ("fieldwork",     "sheet_28_fieldwork.jpg",       "Hand scanner   /   Habitat, field notes, machinery and filing", (2, 2)),
    ("river_detail",  "sheet_83_river.jpg", "Arden   /   Parallax at the waterline", (3, 1)),
    ("grass_survey",  "sheet_82_grass.jpg", "Arden   /   One meadow from 1.72 m to 1 km", (4, 2)),
    ("grass_flight",  "sheet_84_descent.jpg", "Arden   /   Approach over the valley", (1, 1)),
    ("surface_detail","sheet_81_surfaces.jpg", "Ground   /   Measured relief and trail margins", (4, 4)),
    ("cliff_survey",  "sheet_87_cliffs.jpg",          "Cliffs   /   From the foot of the wall to the rim", (5, 2)),
    ("grove_survey",  "sheet_86_groves.jpg",          "Arden   /   Forests in the valley and uplands", (2, 2)),
    ("island_survey", "sheet_85_islands.jpg",         "Pelagos   /   Approaching the archipelago", (3, 1)),
    ("mountains",     "sheet_79_mountains.jpg",       "Mountains   /   From the valley floor to the summit", (4, 2)),
    ("globes",        "sheet_78_globes.jpg",          "Planets   /   Crossing into high orbit", (4, 2)),
    ("dunes",         "sheet_56_dunes.jpg",            "Kharis   /   Approach, dunes, mesas and the limb", (2, 2)),
    ("aerial",        "sheet_54_aerial.jpg",           "Arden   /   Eye wall, rain bands and the limb", (2, 2)),
    ("marine",        "sheet_26_marine.jpg",          "Arden   /   Western low, cloud wall and sea state",           (2, 2)),
    ("weather",       "sheet_19_weather.jpg",         "Weather   /   Under cover to high orbit",                       (2, 4)),
    ("passerby",      "sheet_14_passerby.jpg",       "Starting a conversation with a moving resident",                  (1, 1)),
    ("arcade",         "sheet_33_arcade.jpg",      "Meridian and Highport   /   Station keepers and window shoppers", (2, 2)),
    ("winter_garden",  "sheet_38_winter_garden.jpg", "Meridian   /   Winter Garden from the street to the glass roof", (3, 2)),
    ("starling_post",  "sheet_45_starling_post.jpg", "Starling Post   /   From Highport to Meridian and back", (4, 2)),
    ("arcade_tour",   "sheet_57_arcade_tour.jpg",     "Meridian   /   Starling Post to Tern House", (2, 2)),
    ("uptown_arcade",   "sheet_58_uptown_arcade.jpg",     "Uptown   /   Two counters under the clock", (2, 2)),
    ("house_time",   "sheet_59_house_time.jpg",     "Meridian   /   An errand for the watchmaker", (2, 2)),
    ("arcade_districts",   "sheet_60_arcade_districts.jpg",     "Meridian   /   Four neighbourhood arcades", (2, 2)),
    ("rain_house",     "sheet_48_rain_house.jpg",    "Mos Karris   /   From Bell Orders to Wind Tea", (4, 2)),
    ("bastion",        "sheet_49_bastion.jpg",       "Mos Karris   /   West bastion by lift", (2, 1)),
    ("tern_house",     "sheet_42_tern_house.jpg",    "Meridian   /   Tern House, the room key and First Light", (4, 2)),
    ("streetcars",     "sheet_39_streetcars.jpg",    "Meridian   /   Q1 boarding, crossings and the four-stop loop", (3, 1)),
    ("saffron",        "sheet_32_saffron.jpg",     "Meridian   /   Crown Quay services and the Saffron Steps", (4, 2)),
    ("capital_quay",   "sheet_31_capital_quay.jpg", "Meridian   /   Spice Pier, Lantern Room and the capital berths", (3, 2)),
    ("concord",        "sheet_25_concord.jpg",       "Meridian   /   The Capitol crossing and terrace",               (2, 1)),
    ("civic_court",    "sheet_91_civic_court.jpg",   "Meridian   /   Parliament steps, public chamber and garden",     (2, 2)),
    ("wall_walk",      "sheet_24_wall_walk.jpg",     "Kharis   /   The courtyard houses and roof terraces",       (2, 2)),
    ("medina_service","sheet_23_medina_service.jpg", "Kharis   /   Wellhouse 07 and the hostel desk",              (3, 1)),
    ("medina_high",   "sheet_17_medina_high.jpg",    "Kharis   /   Upper market, steps and bridge",               (2, 2)),
    ("medina",        "sheet_13_medina.jpg",         "Kharis   /   Medina doorways, trades and upper rooms",      (3, 4)),
    ("footwork",      "sheet_15_footwork.jpg",       "Player   /   Deliberate steps and pivots",                 (3, 1)),
    ("movement",      "sheet_12_movement.jpg",       "Player   /   Gait, turns, stance changes and landing",      (3, 2)),
]


def ssh_base_args(key_path: str) -> list[str]:
    # A private, caller-owned ControlPath lets repeated image, log and
    # metrics transfers share an existing SSH connection. Opt in per job.
    socket = os.environ.get("SPACEGAME_QA_SSH_SOCKET")
    reuse = ["-S", socket] if socket else []
    return [
        "ssh", *reuse,
        "-i", key_path,
        "-o", "StrictHostKeyChecking=accept-new",
        "-o", "BatchMode=yes",
        "-o", "ServerAliveInterval=30",
        "-o", "ServerAliveCountMax=10",
        "-o", "ConnectTimeout=45",
    ]


def rsync_rsh(key_path: str) -> str:
    return shlex.join(ssh_base_args(key_path))


def run_ssh_stream(host: str, user: str, key_path: str, remote_cmd: str) -> int:
    cmd = [*ssh_base_args(key_path), f"{user}@{host}", remote_cmd]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    assert proc.stdout is not None
    for line in proc.stdout:
        print(line, end="", flush=True)
    return proc.wait()


def sync_cpp_source(host: str, user: str, key_path: str, remote_work: str) -> None:
    print(f"[auto-qa] Syncing C++ Source + Config + SpaceGame.uproject -> {user}@{host}:{remote_work}", flush=True)
    t0 = time.time()
    rsh = rsync_rsh(key_path)
    items = ["SpaceGame.uproject", "Config", "Source"]
    cmd = [
        # Preserve server mtimes on unchanged files, stamp changed headers now.
        # Delayed pushes can predate the last UHT action despite new UCLASS line
        # numbers and otherwise leave stale *.generated.h definitions in place.
        "rsync", "-azc", "--no-times",
        "--exclude", ".DS_Store",
        "--exclude", "__pycache__",
        "-e", rsh,
        *[str(REPO_ROOT / it) for it in items],
        f"{user}@{host}:{remote_work.rstrip('/')}/",
    ]
    res = subprocess.run(cmd, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"rsync push failed with code {res.returncode}")
    print(f"[auto-qa] Source sync completed in {time.time() - t0:.1f}s", flush=True)


def build_and_install_binary(
    host: str,
    user: str,
    key_path: str,
    remote_work: str,
    remote_ue_root: str,
    archive_dir: str,
    config: str = "Development",
) -> None:
    build_sh = f"{remote_ue_root.rstrip('/')}/Engine/Build/BatchFiles/Linux/Build.sh"
    project = f"{remote_work.rstrip('/')}/SpaceGame.uproject"
    built_bin = f"{remote_work.rstrip('/')}/Binaries/Linux/SpaceGame"
    if config != "Development":
        built_bin = f"{remote_work.rstrip('/')}/Binaries/Linux/SpaceGame-Linux-{config}"
    target_bin = f"{archive_dir.rstrip('/')}/Linux/SpaceGame/Binaries/Linux/SpaceGame"

    remote_cmd = (
        f"set -e && "
        f"{shlex.quote(build_sh)} SpaceGame Linux {shlex.quote(config)} "
        f"-Project={shlex.quote(project)} -WaitMutex -NoUBA -NoUBALocal -NoHotReload && "
        f"ls -lh {shlex.quote(built_bin)} && "
        f"install -m 755 {shlex.quote(built_bin)} {shlex.quote(target_bin)}.new && "
        f"mv -f {shlex.quote(target_bin)}.new {shlex.quote(target_bin)} && "
        f"ls -lh {shlex.quote(target_bin)}"
    )
    print(f"[auto-qa] Compiling SpaceGame Linux {config} & dropping into {target_bin}...", flush=True)
    t0 = time.time()
    rc = run_ssh_stream(host, user, key_path, remote_cmd)
    if rc != 0:
        raise RuntimeError(f"Remote UBT compile failed with rc={rc}")
    print(f"[auto-qa] Compile + binary drop-in SUCCEEDED in {time.time() - t0:.1f}s", flush=True)


def linux_ue_flag(flag: str) -> str:
    """Unwrap literal -ExecCmds quotes before UE reconstructs the Linux command line.

    shlex.quote already keeps the whole console batch in one argv element.
    UE adds quotes to values containing spaces. A second pair can make
    the token after the first space look like a travel destination.
    """
    key, eq, value = flag.partition("=")
    if key.lower() == "-execcmds" and len(value) >= 2 and value[0] == value[-1] == '"':
        return key + eq + value[1:-1]
    return flag


def stage_plan(raw: str) -> tuple[int, ...]:
    """One game and one save state, in caller order, with one output stem per view."""
    plan: list[int] = []
    for part in raw.split(","):
        m = re.fullmatch(r"([0-9]{1,4})(?:-([0-9]{1,4}))?", part.strip())
        if not m:
            raise argparse.ArgumentTypeError("Use a list like 35-40,213,266-267")
        first, last = int(m[1]), int(m[2] or m[1])
        if first < 1 or first > last or len(plan) + last - first + 1 > 1024:
            raise argparse.ArgumentTypeError("Use ascending ranges of positive stage IDs, at most 1024 views")
        plan.extend(range(first, last + 1))
    if len(set(plan)) != len(plan):
        raise argparse.ArgumentTypeError("Each stage needs a unique output name. Remove duplicate IDs")
    return tuple(plan)


# Sunshine creates this at service startup. Pulse can restart independently,
# in which case exporting the missing sink opens SDL's dummy output instead.
# Keep the QA profile pointed at the capture bus without changing the user's
# default device. Only run this once display and streaming locks have passed.
DISPLAY_AUDIO = (
    'export PULSE_SERVER=unix:$XDG_RUNTIME_DIR/pulse/native PULSE_SINK=SpaceGameSink; '
    """has_sink() { pactl list short sinks | cut -f2 | grep -Fx "$PULSE_SINK" >/dev/null; }; """
    'if ! has_sink; then '
    'pactl load-module module-null-sink sink_name="$PULSE_SINK" '
    'sink_properties=device.description=SpaceGameSink >/dev/null || exit 49; fi; '
    'has_sink || exit 49; '
    'pactl list short sources | cut -f2 | grep -Fx "$PULSE_SINK.monitor" >/dev/null || exit 49'
)


def run_remote_auto_qa(
    host: str,
    user: str,
    key_path: str,
    remote_work: str,
    archive_dir: str,
    suite: str,
    stage: int,
    wave: str,
    timeout_sec: int,
    with_npcs: bool = False,
    extra_args: tuple[str, ...] = (),
    with_sound: bool = False,
    display: bool = False,
) -> tuple[str, str]:
    remote_shot_dir = f"{remote_work.rstrip('/')}/Saved/AutoQA_{wave}"
    remote_log = f"{remote_work.rstrip('/')}/Saved/Logs/auto_qa_{wave}.log"
    binary = f"{archive_dir.rstrip('/')}/Linux/SpaceGame/Binaries/Linux/SpaceGame"

    ue_flags = [
        "-AutoQA",
        f"-AutoQASuite={suite}",
        f"-AutoQAShotDir={remote_shot_dir}",
        "-vulkan",
        "-sm6",
        "-ForceRes",
        "-ResX=1920",
        "-ResY=1080",
        "-Unattended",
        "-NoSplash",
        "-nopause",
        f"-AbsLog={remote_log}",
    ]
    if display:
        # Exercise the same Vulkan swapchain as the Linux streaming build.
        # A test must never read or resave the Moonlight player's campaign.
        reserved = {"-renderoffscreen", "-windowed", "-userdir", "-savename", "-fullscreen"}
        if any(f.partition("=")[0].lower() in reserved for f in extra_args):
            raise ValueError("A display test manages its own window and save profile")
        ue_flags.extend(("-FullScreen", f"-UserDir={remote_shot_dir}_profile", f"-SaveName=qa_{wave}"))
    else:
        ue_flags.extend(("-RenderOffScreen", "-Windowed"))
    if stage > 0:
        ue_flags.append(f"-AutoQAStage={stage}")

    if not with_sound:
        ue_flags.append("-NoSound")
    if not with_npcs:
        ue_flags.append("-NoNpcs")
    ue_flags.extend(map(linux_ue_flag, extra_args))

    env_setup = (
        "if [ -f /etc/vulkan/icd.d/nvidia_icd.json ]; then "
        "export VK_ICD_FILENAMES=/etc/vulkan/icd.d/nvidia_icd.json VK_DRIVER_FILES=/etc/vulkan/icd.d/nvidia_icd.json; "
        "elif [ -f /usr/share/vulkan/icd.d/nvidia_icd.json ]; then "
        "export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/nvidia_icd.json VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.json; fi; "
        "export __NV_PRIME_RENDER_OFFLOAD=1; "
        "export __GLX_VENDOR_LIBRARY_NAME=nvidia"
    )
    if with_sound or display:
        env_setup += '; export XDG_RUNTIME_DIR="/run/user/$(id -u)"'
    before = "ulimit -c 0; "
    if display:
        before += (
            "clients=$(ss -tn state established) || exit 46; "
            r"""if printf '%s\n' "$clients" | grep -Eq ':(47984|47989|48010|47990)\b'; """
            "then echo 'Streaming client active'; exit 47; fi; "
            "if ps -C SpaceGame -C UnrealInsights -C UnrealEditor-Cmd -o comm= | grep -q .; "
            "then echo 'GPU already in use'; exit 48; fi; "
        )
        env_setup += (
            "; export DISPLAY=:0 SDL_VIDEODRIVER=x11 __GL_SYNC_TO_VBLANK=1"
            " SDL_VIDEO_X11_NET_WM_BYPASS_COMPOSITOR=0 SDL_VIDEO_MINIMIZE_ON_FOCUS_LOSS=0"
        )
        if with_sound:
            env_setup += "; " + DISPLAY_AUDIO
    else:
        env_setup += "; export SDL_VIDEODRIVER=dummy"
    quoted_flags = " ".join(shlex.quote(f) for f in ue_flags)
    remote_cmd = (
        before +
        f"mkdir -p {shlex.quote(str(Path(remote_log).parent))} && "
        f"mkdir {shlex.quote(remote_shot_dir)} && "
        f"{env_setup} && "
        f"timeout --signal=TERM --kill-after=15 {int(timeout_sec)} "
        f"{shlex.quote(binary)} {quoted_flags} 2>&1"
    )

    surface = "fullscreen X11" if display else "offscreen"
    print(f"[auto-qa] Running {surface} -AutoQASuite={suite} (timeout {timeout_sec}s)...", flush=True)
    t0 = time.time()
    rc = run_ssh_stream(host, user, key_path, remote_cmd)
    print(f"[auto-qa] Remote AutoQA finished in {time.time() - t0:.1f}s (shell rc={rc})", flush=True)
    if rc:
        raise RuntimeError(f"AutoQA exited with {rc}. Check {remote_log}. Use a fresh wave for each run.")
    return remote_shot_dir, remote_log


def preview_suffix(width: int) -> str:
    if width not in (0, 960, 1280):
        raise ValueError("Review width must be 0, 960 or 1280")
    return f"_preview_{width}" if width else "_preview"


def review_images(remote_shot_dir: str, ffmpeg: str = "", width: int = 0) -> str:
    """Generate optional review files on the rendering machine.
    Open and decode every PNG before conversion. Preserve originals and avoid
    adding files to the uncompressed result directory.
    """
    suffix = preview_suffix(width)
    script = f"width = {width}\nsuffix = {suffix!r}\n" + """
from pathlib import Path
from PIL import Image
import sys, json
root = Path(sys.argv[1])
source_sizes = {}
reviews = root.with_name(root.name + suffix)
reviews.mkdir(exist_ok=True)
for shot in root.rglob("*.png"):
    dest = reviews / shot.relative_to(root).with_suffix(".jpg")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(shot) as photo:
        photo.load()
        source_sizes[shot.relative_to(root).as_posix()] = photo.size
        frame = photo.convert("RGB")
        if width:
            frame.thumbnail((width, width), Image.Resampling.LANCZOS)
            frame.save(dest, quality=88, subsampling=2, optimize=True)
        else:
            frame.save(dest, quality=94, subsampling=0)
if width:
    (reviews/"source-sizes.json").write_text(json.dumps(source_sizes, sort_keys=True))
"""
    script += "\n" + Path(__file__).with_name("review_clip.py").read_text(encoding="utf-8")
    prefix = f"IMAGEIO_FFMPEG_EXE={shlex.quote(ffmpeg)} " if ffmpeg else ""
    return f"{prefix}python3 -c {shlex.quote(script)} {shlex.quote(remote_shot_dir.rstrip('/'))}"


def review_path(raw_dir: Path, name: str) -> Path:
    original = raw_dir / name
    if original.is_file() or not name.lower().endswith(".png"):
        return original
    return (raw_dir / "preview" / name).with_suffix(".jpg")


def verify_capture(raw_dir: Path, name: str, width: int, source_sizes: dict) -> str:
    """Validate both the original and its optional scaled review copy."""
    image = review_path(raw_dir, name)
    expected = (1920, 1080)
    if width and image.suffix.lower() == ".jpg":
        original = tuple(source_sizes.get(name, ()))
        if original != expected:
            return f"Bad or missing source resolution {original}"
        expected = (width, width*9//16)
    with Image.open(image) as shot:
        if shot.size != expected:
            return f"Bad resolution {shot.size}"
        shot.verify()
    return ""


def sheet_frame(raw_dir: Path, view: dict[str, Any]) -> Path:
    # The end-of-take image verifies release. Show the contact itself
    # on the sheet when a corresponding in-action still was recorded.
    names = {235: "glance_235", 239: "glance_239", 250: "bench_seated", 251: "bench_lap",
             286: "touch_286", 287: "touch_287", 322: "pad_322_history", 323: "pad_323_clerk",
             **{i: f"resident_{i}" for i in (*range(308, 314), 320, 321)}}
    stage = int(view.get("id", 0))
    if stage in names and not view.get("skipped"):
        path = review_path(raw_dir, names[stage] + ".png")
        if path.is_file():
            return path
    return review_path(raw_dir, str(view.get("file", "")))


def download_results(
    host: str,
    user: str,
    key_path: str,
    remote_shot_dir: str,
    remote_log: str,
    out_dir: Path,
    jpeg_review: bool = False,
    ffmpeg: str = "",
    width: int = 0,
) -> tuple[Path, Path, Path]:
    raw_dir = out_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    if (raw_dir / "auto_qa_metrics.json").exists() or (out_dir / "auto_qa_metrics.json").exists():
        raise FileExistsError(f"Prior metrics in {out_dir}. Use a fresh output directory or --skip-run.")
    rsh = rsync_rsh(key_path)

    profile = "JPEGs" if jpeg_review else "PNGs"
    print(f"[auto-qa] Downloading {profile} + metrics + log -> {out_dir}", flush=True)
    if jpeg_review:
        if run_ssh_stream(host, user, key_path, review_images(remote_shot_dir, ffmpeg, width)):
            raise RuntimeError("Remote JPEG preview failed. Retry with --download-only for full PNGs.")
        subprocess.run(["rsync", "-az", "-e", rsh, f"{user}@{host}:{remote_shot_dir.rstrip('/')}{preview_suffix(width)}/",
                        f"{raw_dir}/preview/"], check=True)
    subprocess.run(
        ["rsync", "-az", "-e", rsh, *(["--exclude=*.png", "--exclude=/sequence/"] if jpeg_review else []),
         f"{user}@{host}:{remote_shot_dir.rstrip('/')}/", f"{raw_dir}/"],
        check=True,
    )
    local_log = out_dir / "auto_qa.log"
    subprocess.run(
        ["rsync", "-az", "-e", rsh, f"{user}@{host}:{remote_log}", str(local_log)],
        check=True,
    )
    metrics_src = raw_dir / "auto_qa_metrics.json"
    metrics_dst = out_dir / "auto_qa_metrics.json"
    if metrics_src.is_file():
        metrics_dst.write_bytes(metrics_src.read_bytes())
    return raw_dir, metrics_dst, local_log


# ---------------------------------------------------------------------------
# Quantitative Pass / Warn / Fail Classification
# ---------------------------------------------------------------------------

ARRIVAL_PROBES = {
    "freight": {
        148: "service_post=1",
        149: "service_post=1",
        150: "dispatch=1",
        151: "dispatch=1",
    },
    "tide_line": {
        129: "trip=0-1 landed=1",
        132: "trip=1-0 landed=1",
    },
    "arcade": {
        174: "records=1",
        175: "parcels=1",
        176: "visitors=1",
        177: "mail=1",
    },
    "winter_garden": {
        178: "archive=1",
        179: "flowers=1",
        180: "graft=1",
        181: "sundial=1",
        182: "balcony=1",
    },
    "flight_album": {284: "album 1", 285: "album 1"},
    "guest_flight": {
        216: "memory 1",
        217: "memory 1",
        218: "memory 1",
    },
    "pilot_stride": {stage: "stride=1" for stage in range(232, 236)},
    "pilot_stairs": {stage: "stride=1" for stage in range(236, 240)},
    "pilot_bench": {250: "bench=1", 251: "bench=1"},
    "pilot_scanner": {stage: "scanner=1" for stage in range(276, 280)},
    "questions": {stage: "played=1" for stage in range(314, 320)},
    "replies": {stage: "delivery=1" for stage in range(280, 284)},
    "pilot_touch": {286: "touch=1", 287: "touch=1"},
    "resident_stride": {stage: "resident=1" for stage in range(308,311)},
    "resident_attention": {stage: "resident=1" for stage in range(311,314)},
    "mountains": {stage: "summit_view=1" for stage in range(344,352)},
    "cliff_survey": {stage: "summit_view=1" for stage in range(400,410)},
    "grove_survey": {stage: "summit_view=1" for stage in range(396,400)},
    "island_survey": {stage: "summit_view=1" for stage in range(393,396)},
    "grass_survey": {stage: "meadow=1" for stage in (*range(382,386),389,390,391)},
    "grass_flight": {392: "meadow=1"},
    "globes": {stage: "globe=1" for stage in range(336,344)},
    "resident_corners": {stage: "resident=1" for stage in (320,321)},
    "controller": {stage: "controller=1" for stage in (322,323)},
    "caravan": {i: "caravan=1" for i in range(288,292)},
    "arcade_tour": {256: "terminal=1", 257: "waterbus=1", 258: "quay_guest=1", 259: "uptown=1"},
    "uptown_arcade": {260: "reserve=1", 261: "tailor=1", 262: "walkout=1", 263: "fitting=1"},
    "house_time": {264: "model=1", 265: "regulator=1", 266: "house_time=1", 267: "discount=1"},
    "arcade_districts": {268: "neon=1", 269: "central=1", 270: "atlas=1", 271: "summit=1"},
    "archive_survey": {stage: "archive_survey=1" for stage in range(410,414)},
    "reading_survey": {stage: "reading_survey=1" for stage in range(464,468)},
    "souk_survey": {stage: "souk_survey=1" for stage in range(414,418)},
    "concourse_survey": {stage: "station_fit=1" for stage in range(472,476)},
    "dock_survey": {stage: "dock_ok=1" for stage in range(456,460)},
    "span_survey": {stage: "span_survey=1" for stage in range(448,452)},
    "harbour_survey": {stage: "harbour_survey=1" for stage in range(468,472)},
    "block_survey": {stage: "quarter_ok=1" for stage in range(496, 500)},
    "cuts_survey": {stage: "quarter_ok=1" for stage in range(504, 508)},
    "bends_survey": {stage: "quarter_ok=1" for stage in range(508, 512)},
    "gardens_survey": {stage: "quarter_ok=1" for stage in range(512, 516)},
    "studios_survey": {stage: "quarter_ok=1" for stage in range(516, 520)},
    "stairs_survey": {stage: "quarter_ok=1" for stage in range(520, 524)},
    "calendar_survey": {stage: "quarter_ok=1" for stage in range(524, 528)},
    "tents_survey": {stage: "quarter_ok=1" for stage in range(528, 532)},
    "museums_survey": {stage: "quarter_ok=1" for stage in range(532, 536)},
    "spires_survey": {stage: "quarter_ok=1" for stage in range(536, 540)},
    "foundry": {stage: "quarter_ok=1" for stage in range(540, 552)},
    "calyx": {stage: "quarter_ok=1" for stage in range(552, 564)},
    "district_blocks": {stage: "quarter_ok=1" for stage in range(564, 580)},
    "windward_survey": {stage: "windward_survey=1" for stage in range(492,496)},
    "gallery_survey": {stage: "gallery_survey=1" for stage in range(480,484)},
    "homes_survey": {stage: "homes_survey=1" for stage in range(420,426)},
    "frontier_works": {stage: "frontier_ok=1" for stage in range(430,436)},
    "frontier_margins": {stage: "margin_ok=1" for stage in range(484, 488)},
    "district_roofs": {stage: "roof_fit=1" for stage in range(476,480)},
    "medina_vista": {stage: "vista=1" for stage in range(436,440)},
    "shop_survey": {stage: "shop_survey=1" for stage in range(440,448)},
    "kharis_street": {stage: "street_ok=1" for stage in range(452,456)},
    "kharis_fringe": {stage: "fringe_ok=1" for stage in range(460,464)},
    "kharis_facades": {stage: "facades_ok=1" for stage in range(488, 492)},
    "kharis_type": {stage: "type_ok=1" for stage in range(500, 504)},
    "archive_way": {292: "cross=1", 293: "brake=1", 294: "archive=1", 295: "folio=1"},
    "reading_room": {296: "reading=1", 297: "courts=1", 298: "buyer=1", 299: "taste=1"},
    "tea_gate": {300: "link=1", 301: "ember=1", 302: "letter=1", 303: "tube=1"},
    "civic_mail": {304: "reply=1", 305: "courier=1", 306: "news=1", 307: "returning=1"},
    "rain_house": {
        222: "bell=1",
        223: "dyeloft=1",
        224: "glaze=1",
        225: "climb=1",
        226: "retry=1",
        227: "lounge=1",
        228: "descent=1",
        229: "tea_shift=1",
    },
    "bastion": {230: "bastion=1", 231: "bastion=1"},
    "starling_post": {
        208: "rim=1",
        209: "letterpress=1",
        210: "to_meridian=1",
        211: "to_highport=1",
        212: "lantern=1",
        213: "cancel=1",
        214: "papermill=1",
        215: "gate_three=1",
    },
    "tern_house": {
        200: "reception=1",
        201: "club=1",
        202: "secured=1",
        203: "first_light=1",
        204: "afterhours=1",
        205: "tides=1",
        206: "telescope=1",
        207: "egress=1",
    },
    "streetcars": {
        183: "brake=1",
        184: "passage=1",
        185: "circuit=1",
    },
    "saffron": {
        162: "pastry=1",
        163: "intake=1",
        164: "clerk=1",
        165: "train=1",
        166: "spice=1",
        167: "lantern=1",
        168: "kitchen=1",
        169: "return=1",
    },
    "capital_quay": {
        156: "office=1",
        157: "lift=0-1 landed=1",
        158: "lift=1-2 landed=1",
        159: "lift=2-0 landed=1",
        160: "express=out delivered=1",
        161: "express=back delivered=1",
    },
    "civic_court": {stage: "civic_court=1" for stage in range(426, 430)},
    "concord": {
        140: "crossing=1",
        141: "terrace=1",
    },
    "wall_walk": {
        136: "loom=1",
        137: "lift=0-1 landed=1",
        138: "lift=1-2 landed=1",
        139: "lift=2-0 landed=1",
    },
    "medina_service": {
        133: "lift=0-3 landed=1",
        134: "reception=1",
        135: "lift=3-0 landed=1",
    },
}


def missing_arrival_probes(views: list[dict[str, Any]], suite: str, stage: int) -> list[int]:
    # As in AutoQA, an explicit stage overrides the suite and "all" runs
    # canonical views 1–34 only. Extended suites are individually selected.
    requested = {s.strip().lower() for s in suite.split(",")}
    expected = {i for name, cases in ARRIVAL_PROBES.items() for i in cases
                if (stage == i if stage > 0 else name in requested)}
    return sorted(expected - {v.get("id") for v in views})


def evaluate_view(v: dict[str, Any]) -> tuple[str, list[str]]:
    """Returns (status in {'PASS','WARN','FAIL','SKIP'}, list_of_violations)."""
    if v.get("skipped"):
        return "SKIP", [f"skipped ({v.get('note', '')})"]

    fails: list[str] = []
    warns: list[str] = []

    fps = float(v.get("fps", 0.0))
    p99 = float(v.get("p99_frame_ms", 0.0))
    action = v.get("interaction", {})
    for cases in ARRIVAL_PROBES.values():
        receipt = cases.get(v.get("id"))
        if receipt and (not action.get("probed") or receipt not in v.get("note", "")):
            fails.append(f"Missing result {receipt}")
    if action.get("probed"):
        if not action.get("passed"):
            fails.append("Interaction failed")
        if v.get("id") in (42, 43, 45, 46, 85) and action.get("peak_jaw", 0.0) < 0.04:
            fails.append("No jaw motion")
    flight = v.get("flight", {})
    if flight.get("probed"):
        if flight["altitude_m"] < 5 or flight["speed_mps"] < 10:
            fails.append("Failed to depart")
        if v.get("id") == 41 and (flight["bank_deg"] < 8 or flight["course_change_deg"] <= 0):
            fails.append("No starboard turn")

    if fps < 30.0:
        fails.append(f"FPS {fps:.1f} < 30")
    elif fps < 45.0:
        warns.append(f"FPS {fps:.1f} < 45")
    if p99 > 65.0:
        fails.append(f"P99 {p99:.1f}ms > 65ms")
    elif p99 > 45.0:
        warns.append(f"P99 {p99:.1f}ms > 45ms")

    terrain = v.get("terrain", {})
    if terrain.get("probed") and not terrain.get("visible"):
        fails.append("No visible terrain below camera")
    g = v.get("grounding") or {}
    if g.get("probed"):
        foot = float(g.get("foot_err_cm", 0.0))
        sc = float(g.get("max_simple_vs_complex_cm", 0.0))
        if foot <= -900.0:
            fails.append("NO_FLOOR_HIT")
        elif abs(foot) > 15.0:
            fails.append(f"FootErr {foot:+.1f}cm")
        elif abs(foot) > 6.0:
            warns.append(f"FootErr {foot:+.1f}cm")
        if sc > 15.0:
            fails.append(f"SimpleVsComplex {sc:.1f}cm")
        if g.get("pad_board_checked"):
            if not g.get("ramp_open_ok"):
                fails.append("RampOpen=FAIL")
            if not g.get("ship_board_ok"):
                fails.append("ShipBoard=FAIL")

    m = v.get("motion") or {}
    if m.get("recorded"):
        jmax = float(m.get("cam_jerk_max_cm", 0.0))
        jmean = float(m.get("cam_jerk_mean_cm", 0.0))
        brev_s = float(m.get("boom_reversals_per_sec", 0.0))
        stut = int(m.get("stutter_frames", 0))
        if stut > 2:
            fails.append(f"StutterFrames={stut}")
        elif stut > 0:
            warns.append(f"StutterFrames={stut}")
        if jmax > 10.0:
            fails.append(f"CamJerkMax {jmax:.1f}cm")
        elif jmax > 5.0:
            warns.append(f"CamJerkMax {jmax:.1f}cm")
        if brev_s > 1.5:
            fails.append(f"BoomPump {brev_s:.1f}/s")
        elif brev_s > 0.6:
            warns.append(f"BoomPump {brev_s:.1f}/s")
        if jmean > 2.5:
            warns.append(f"CamJerkMean {jmean:.2f}cm")

    gr = v.get("grass_probe") or {}
    if gr.get("recorded"):
        pmin = float(gr.get("pad_edge_min_m", -1.0))
        pmed = float(gr.get("pad_edge_median_m", -1.0))
        vis = int(gr.get("visible_instances", 0))
        if vis == 0 or pmin < 0.0:
            fails.append("NoGrassDetectedNearPad")
        elif pmin > 3.0 or pmed > 4.0:
            fails.append(f"GrassCutoff padMin={pmin:.1f}m med={pmed:.1f}m")
        elif pmin > 1.5:
            warns.append(f"GrassGap padMin={pmin:.1f}m")

    person = v.get("character") or {}
    if person.get("probed"):
        if not person.get("face") or not person.get("body_anim"):
            fails.append("Missing face or body animation")
        if v.get("id") == 36 and person.get("stride_range_cm", 0) < 25:
            fails.append("Foot motion < 25cm")
        if v.get("id", 0) >= 37 and not person.get("nearby"):
            fails.append("No nearby residents")

    h = v.get("hygiene") or {}
    if int(h.get("vsm_warnings", 0)) > 0:
        fails.append(f"VSM={h['vsm_warnings']}")
    if int(h.get("invalid_nanite_materials", 0)) > 0:
        fails.append(f"BadNaniteMat={h['invalid_nanite_materials']}")
    if int(h.get("missing_blocks", 0)) > 0:
        fails.append(f"MissingBlk={h['missing_blocks']}")
    if int(h.get("legacy_surfaces", 0)) > 0:
        warns.append(f"LegacySurf={h['legacy_surfaces']}")
    if int(h.get("ensure_errors", 0)) > 0:
        fails.append(f"Ensures={h['ensure_errors']}")
    if int(h.get("log_errors", 0)) > 0:
        fails.append(f"Errors={h['log_errors']}")

    if int(h.get("tick_cycles", 0)) > 0:
        fails.append(f"TickCycles={h['tick_cycles']}")
    if int(h.get("missing_packages", 0)) > 0:
        fails.append(f"MissingPkgs={h['missing_packages']}")
    if v.get("capture_error"):
        fails.append(v["capture_error"])
    if fails:
        return "FAIL", fails + warns
    if warns:
        return "WARN", warns
    return "PASS", []


# ---------------------------------------------------------------------------
# Contact Sheet Generator (< 850 KB crisp labeled JPEGs)
# ---------------------------------------------------------------------------

def load_font(size: int) -> Any:
    candidates = [
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/SFNSMono.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    ]
    for c in candidates:
        if Path(c).is_file():
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                pass
    return ImageFont.load_default()


def save_jpeg_under_limit(img: Image.Image, out_path: Path, max_bytes: int = 830_000) -> int:
    rgb = img.convert("RGB")
    for q in (88, 84, 80, 76, 72, 68, 62, 56):
        buf = io.BytesIO()
        rgb.save(buf, format="JPEG", quality=q, optimize=True, progressive=True)
        if buf.tell() <= max_bytes:
            out_path.write_bytes(buf.getvalue())
            return buf.tell()
    # Final fallback: gentle resize + q=72
    scaled = rgb.resize((int(rgb.width * 0.85), int(rgb.height * 0.85)), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    scaled.save(buf, format="JPEG", quality=72, optimize=True)
    out_path.write_bytes(buf.getvalue())
    return buf.tell()


def build_contact_sheets(metrics: dict[str, Any], raw_dir: Path, out_dir: Path, wave: str) -> list[Path]:
    views = metrics.get("views") or []
    by_suite: dict[str, list[dict[str, Any]]] = {}
    for v in views:
        by_suite.setdefault(str(v.get("suite", "")), []).append(v)

    font_title = load_font(22)
    font_head = load_font(15)
    font_foot = load_font(13)

    created: list[Path] = []
    for suite_key, sheet_name, sheet_title, (cols, rows) in SUITE_SHEETS:
        suite_views = by_suite.get(suite_key, [])
        if not suite_views:
            continue

        # Adaptive tile size: crisp 720x405 per panel for <= 3 cols, 620x349 for 4 cols
        tile_w = 620 if cols >= 4 else 720
        tile_h = int(tile_w * 9 / 16)
        pad = 10
        banner_h = 44
        canvas_w = cols * tile_w + (cols + 1) * pad
        canvas_h = banner_h + rows * tile_h + (rows + 1) * pad

        sheet = Image.new("RGB", (canvas_w, canvas_h), (14, 17, 22))
        draw = ImageDraw.Draw(sheet)

        # Top banner
        draw.rectangle([0, 0, canvas_w, banner_h], fill=(22, 27, 36))
        draw.text((pad, 10), f"SpaceGame AutoQA [{wave}] — {sheet_title}", fill=(235, 242, 255), font=font_title)

        for idx, v in enumerate(suite_views[: cols * rows]):
            r = idx // cols
            c = idx % cols
            x0 = pad + c * (tile_w + pad)
            y0 = banner_h + pad + r * (tile_h + pad)

            png_path = sheet_frame(raw_dir, v)
            if png_path.is_file():
                try:
                    with Image.open(png_path) as im:
                        tile = im.convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
                except Exception:
                    tile = Image.new("RGB", (tile_w, tile_h), (38, 22, 22))
            else:
                tile = Image.new("RGB", (tile_w, tile_h), (35, 24, 24))
                td = ImageDraw.Draw(tile)
                td.text((20, tile_h // 2 - 10), f"MISSING PNG: {v.get('file')}", fill=(255, 110, 110), font=font_head)

            sheet.paste(tile, (x0, y0))

            status, violations = evaluate_view(v)
            badge_bg = {
                "PASS": (28, 128, 68),
                "WARN": (196, 132, 22),
                "FAIL": (188, 36, 42),
                "SKIP": (90, 96, 110),
            }.get(status, (90, 96, 110))

            # Header strip
            hdr_h = 26
            draw.rectangle([x0, y0, x0 + tile_w, y0 + hdr_h], fill=(10, 12, 16))
            draw.rectangle([x0 + tile_w - 64, y0 + 2, x0 + tile_w - 4, y0 + hdr_h - 2], fill=badge_bg)
            draw.text((x0 + 6, y0 + 5), f"#{int(v.get('id', 0)):02d} {v.get('name', '')}", fill=(242, 246, 255), font=font_head)
            draw.text((x0 + tile_w - 54, y0 + 5), status, fill=(255, 255, 255), font=font_head)

            # Footer strip (2 lines of telemetry!)
            ftr_h = 40
            draw.rectangle([x0, y0 + tile_h - ftr_h, x0 + tile_w, y0 + tile_h], fill=(10, 12, 16))
            h = v.get("hygiene") or {}
            g = v.get("grounding") or {}
            m = v.get("motion") or {}
            gr = v.get("grass_probe") or {}

            line1 = (
                f"FPS:{v.get('fps', 0):.1f} P99:{v.get('p99_frame_ms', 0):.0f}ms "
                f"GPU:{v.get('gpu_ms', 0):.1f}ms Drw:{v.get('draws', 0):.0f} "
                f"VSM:{h.get('vsm_warnings', 0)} Blk:{h.get('missing_blocks', 0)} Leg:{h.get('legacy_surfaces', 0)}"
            )
            extras: list[str] = []
            if g.get("probed"):
                extras.append(f"Foot:{g.get('foot_err_cm', 0):+.1f}cm SC:{g.get('max_simple_vs_complex_cm', 0):.1f}cm")
            if m.get("recorded"):
                extras.append(
                    f"Jerk:{m.get('cam_jerk_mean_cm', 0):.1f}/{m.get('cam_jerk_max_cm', 0):.1f}cm "
                    f"Rev:{m.get('boom_reversals', 0)}({m.get('boom_reversals_per_sec', 0):.1f}/s) Stut:{m.get('stutter_frames', 0)}"
                )
            if gr.get("recorded"):
                extras.append(
                    f"GrassPadMin:{gr.get('pad_edge_min_m', -1):.1f}m Med:{gr.get('pad_edge_median_m', -1):.1f}m "
                    f"TownMin:{gr.get('town_edge_min_m', -1):.1f}m N:{gr.get('visible_instances', 0)}"
                )
            if violations:
                extras.append(" | ".join(violations[:2]))
            line2 = "  ".join(extras) if extras else str(v.get("note", ""))[:88]

            draw.text((x0 + 6, y0 + tile_h - ftr_h + 4), line1[:92], fill=(195, 225, 255), font=font_foot)
            l2_col = (255, 130, 120) if status == "FAIL" else ((255, 210, 115) if status == "WARN" else (180, 235, 190))
            draw.text((x0 + 6, y0 + tile_h - ftr_h + 21), line2[:94], fill=l2_col, font=font_foot)

            # Thin status border
            draw.rectangle([x0, y0, x0 + tile_w - 1, y0 + tile_h - 1], outline=badge_bg, width=2)

        out_path = out_dir / sheet_name
        sz = save_jpeg_under_limit(sheet, out_path, max_bytes=830_000)
        print(f"[auto-qa] Wrote contact sheet {out_path} ({sz / 1024:.1f} KB)", flush=True)
        created.append(out_path)

    return created


# ---------------------------------------------------------------------------
# Markdown Scorecard
# ---------------------------------------------------------------------------

def print_scorecard(metrics: dict[str, Any], out_dir: Path, wave: str) -> str:
    views = metrics.get("views") or []
    startup = metrics.get("startup_hygiene") or {}
    totals = metrics.get("total_hygiene") or {}
    samples = metrics.get("sample_violations") or []

    counts = {"PASS": 0, "WARN": 0, "FAIL": 0, "SKIP": 0}
    lines: list[str] = []
    lines.append(f"# SpaceGame AutoQA Scorecard — {wave}")
    lines.append("")
    lines.append(
        f"- **Suite:** `{metrics.get('suite', 'all')}` | **Elapsed:** `{metrics.get('elapsed_sec', 0):.1f}s` | "
        f"**Views:** `{len(views)}`"
    )
    lines.append(
        f"- **Startup Hygiene:** VSM=`{startup.get('vsm_warnings', 0)}` "
        f"InvalidNanite=`{startup.get('invalid_nanite_materials', 0)}` "
        f"MissingBlocks=`{startup.get('missing_blocks', 0)}` "
        f"LegacySurfaces=`{startup.get('legacy_surfaces', 0)}` "
        f"MissingPkgs=`{startup.get('missing_packages', 0)}` "
        f"Ensures=`{startup.get('ensure_errors', 0)}` "
        f"Errors=`{startup.get('log_errors', 0)}`"
    )
    lines.append(
        f"- **Total Hygiene:** VSM=`{totals.get('vsm_warnings', 0)}` "
        f"InvalidNanite=`{totals.get('invalid_nanite_materials', 0)}` "
        f"MissingBlocks=`{totals.get('missing_blocks', 0)}` "
        f"LegacySurfaces=`{totals.get('legacy_surfaces', 0)}` "
        f"MissingPkgs=`{totals.get('missing_packages', 0)}` "
        f"Ensures=`{totals.get('ensure_errors', 0)}` "
        f"Errors=`{totals.get('log_errors', 0)}` TickCycles=`{totals.get('tick_cycles', 'unmeasured')}`"
    )
    lines.append("")
    lines.append("| # | Suite | View | Status | FPS | P99 ms | GPU ms | Draws | Foot / SC (cm) | Special Telemetry / Violations |")
    lines.append("|---:|---|---|---|---:|---:|---:|---:|---|---|")

    for v in views:
        status, viols = evaluate_view(v)
        counts[status] = counts.get(status, 0) + 1
        g = v.get("grounding") or {}
        m = v.get("motion") or {}
        gr = v.get("grass_probe") or {}
        foot_str = f"{g.get('foot_err_cm', 0):+.1f} / {g.get('max_simple_vs_complex_cm', 0):.1f}" if g.get("probed") else "—"
        specials: list[str] = []
        action = v.get("interaction", {})
        if action.get("probed"):
            specials.append(f"{v['note']} · interaction {action['passed']} · peak jaw {action['peak_jaw']:.2f}")
        flight = v.get("flight", {})
        if flight.get("probed"):
            specials.append(f"{flight['speed_mps']:.0f} m/s at {flight['altitude_m']:.0f} m · bank {flight['bank_deg']:+.1f}° heading Δ {flight['course_change_deg']:+.1f}° wing {flight['wing']:.2f}")
        person = v.get("character") or {}
        if person.get("probed"):
            specials.append(f"{v.get('note', '')} · {person['nearby']} within 25 m · foot motion {person['stride_range_cm']:.1f} cm")
        if m.get("recorded"):
            specials.append(
                f"jerk={m.get('cam_jerk_mean_cm', 0):.2f}/{m.get('cam_jerk_max_cm', 0):.2f}cm "
                f"zJit={m.get('cam_z_jitter_cm', 0):.2f}cm "
                f"boomD={m.get('boom_delta_max_cm', 0):.1f}cm rev={m.get('boom_reversals', 0)}({m.get('boom_reversals_per_sec', 0):.2f}/s) "
                f"stut={m.get('stutter_frames', 0)}"
            )
        if gr.get("recorded"):
            specials.append(
                f"padMin={gr.get('pad_edge_min_m', -1):.2f}m padMed={gr.get('pad_edge_median_m', -1):.2f}m "
                f"townMin={gr.get('town_edge_min_m', -1):.2f}m inst={gr.get('visible_instances', 0)}"
            )
        if viols:
            specials.append("**" + "; ".join(viols) + "**")
        lines.append(
            f"| {int(v.get('id', 0)):02d} | `{v.get('suite', '')}` | `{v.get('name', '')}` | **{status}** | "
            f"{v.get('fps', 0):.1f} | {v.get('p99_frame_ms', 0):.1f} | {v.get('gpu_ms', 0):.1f} | "
            f"{v.get('draws', 0):.0f} | {foot_str} | {' ; '.join(specials) if specials else 'OK'} |"
        )

    lines.append("")
    lines.append(
        f"**Totals:** PASS=`{counts['PASS']}` | WARN=`{counts['WARN']}` | FAIL=`{counts['FAIL']}` | SKIP=`{counts['SKIP']}`"
    )
    if samples:
        lines.append("")
        lines.append("### Sample Log Hygiene Violations (first 25)")
        for s in samples[:25]:
            lines.append(f"- `{s}`")

    md = "\n".join(lines) + "\n"
    (out_dir / "scorecard.md").write_text(md, encoding="utf-8")
    print("\n" + md, flush=True)
    return md


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SpaceGame Automated QA Harness Runner (-AutoQA)")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--user", default=DEFAULT_USER)
    parser.add_argument("--key", default=DEFAULT_KEY)
    parser.add_argument("--remote-work", default=DEFAULT_REMOTE_WORK)
    parser.add_argument("--remote-ue-root", default=DEFAULT_REMOTE_UE_ROOT)
    parser.add_argument("--archive-dir", default=DEFAULT_ARCHIVE_DIR)
    parser.add_argument("--suite", default="all", help="all or comma-separated suite names")
    select = parser.add_mutually_exclusive_group()
    select.add_argument("--stage", type=int, default=0, help="Optional single 1-based stage")
    select.add_argument("--stages", type=stage_plan, default=(),
                        help="Run the given IDs in order in one game, e.g. 266-267,210. Overrides --suite")
    parser.add_argument("--with-sound", action="store_true", help="Enable normal audio playback for voice and sound tests")
    parser.add_argument("--display", action="store_true", help="Use the idle GPU1 fullscreen X11 display and a fresh profile")
    parser.add_argument("--with-npcs", action="store_true", help="Leave the living world enabled")
    parser.add_argument("--extra-arg", action="append", default=[], help="Additional UE flag, e.g. --extra-arg=-MeridianNext")
    parser.add_argument("--remote-ffmpeg", default="", help="Optional remote ffmpeg executable for -AutoQAClips and --jpeg-review")
    parser.add_argument("--jpeg-review", action="store_true", help="Download full-resolution JPEGs for review. Retain the original PNGs on the host.")
    parser.add_argument("--review-width", type=int, choices=(0, 960, 1280), default=0,
                        help="Downsample JPEG previews only. Original game captures and recordings stay at full resolution.")
    parser.add_argument("--download-only", action="store_true", help="Recover a remote run without building or launching")
    parser.add_argument("--leave-remote", action="store_true",
                        help="Run through game exit. Use --download-only with this wave for the captures and scorecard.")
    parser.add_argument("--wave", default="wave1", help="Wave label (default: wave1)")
    parser.add_argument("--out-dir", default="", help="Override output dir for sheets & metrics")
    parser.add_argument("--timeout", type=int, default=900, help="Hard UE wall-clock timeout in seconds")
    parser.add_argument("--skip-sync", action="store_true")
    parser.add_argument("--skip-build", action="store_true")
    parser.add_argument("--skip-run", action="store_true")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", args.wave):
        parser.error("Use letters, digits, underscores or hyphens for the wave name")
    if args.download_only and args.skip_run:
        parser.error("--download-only and --skip-run are mutually exclusive")
    if args.leave_remote and (args.download_only or args.skip_run):
        parser.error("--leave-remote requires a live run")
    if args.stages:
        args.extra_arg.append("-AutoQAPlan=" + "+".join(map(str, args.stages)))
    launch = not (args.skip_run or args.download_only)

    out_dir = Path(args.out_dir) if args.out_dir else (DEFAULT_COORDINATOR_SHOTS / f"qa_{args.wave}")
    out_dir.mkdir(parents=True, exist_ok=True)

    if not args.skip_sync and launch:
        sync_cpp_source(args.host, args.user, args.key, args.remote_work)

    if not args.skip_build and launch:
        build_and_install_binary(
            args.host, args.user, args.key, args.remote_work, args.remote_ue_root, args.archive_dir
        )

    if launch:
        remote_shot_dir, remote_log = run_remote_auto_qa(
            args.host, args.user, args.key, args.remote_work, args.archive_dir,
            args.suite, args.stage, args.wave, args.timeout, args.with_npcs, tuple(args.extra_arg), args.with_sound,
            display=args.display,
        )
        if args.leave_remote:
            print(f"[auto-qa] Remote run saved. Download and score with --download-only --wave {args.wave}")
            return 0
    elif args.download_only:
        remote_shot_dir = f"{args.remote_work.rstrip('/')}/Saved/AutoQA_{args.wave}"
        remote_log = f"{args.remote_work.rstrip('/')}/Saved/Logs/auto_qa_{args.wave}.log"
    if not args.skip_run:
        raw_dir, metrics_path, _ = download_results(
            args.host, args.user, args.key, remote_shot_dir, remote_log, out_dir, args.jpeg_review, args.remote_ffmpeg, args.review_width
        )
    else:
        raw_dir = out_dir / "raw"
        metrics_path = out_dir / "auto_qa_metrics.json"

    if not metrics_path.is_file():
        print(f"[auto-qa] ERROR: {metrics_path} not found!", file=sys.stderr)
        return 2

    raw_bytes = metrics_path.read_bytes()
    if raw_bytes.startswith((b"\xff\xfe", b"\xfe\xff")):
        metrics_text = raw_bytes.decode("utf-16")
        metrics_path.write_text(metrics_text, encoding="utf-8")
    else:
        metrics_text = raw_bytes.decode("utf-8-sig", errors="replace")
    metrics = json.loads(metrics_text)
    manifest = raw_dir / "preview" / "source-sizes.json"
    sizes = json.loads(manifest.read_text()) if args.review_width and manifest.is_file() else {}
    for v in metrics.get("views", []):
        if v.get("skipped"):
            continue
        try:
            error = verify_capture(raw_dir, v["file"], args.review_width, sizes)
            if error:
                v["capture_error"] = error
        except (OSError, SyntaxError, KeyError):
            v["capture_error"] = "Missing or corrupt capture"
    build_contact_sheets(metrics, raw_dir, out_dir, args.wave)
    print_scorecard(metrics, out_dir, args.wave)
    views = metrics.get("views", [])
    if args.stages and tuple(v.get("id") for v in views) != args.stages:
        print(f"[auto-qa] ERROR received {[v.get('id') for v in views]}, requested {list(args.stages)}",
              file=sys.stderr)
        return 1
    missing = [] if args.stages else missing_arrival_probes(views, args.suite, args.stage)
    if missing:
        print(f"[auto-qa] ERROR missing arrival results {missing}", file=sys.stderr)
        return 1
    if not metrics.get("views") or any(evaluate_view(v)[0] in ("FAIL", "SKIP") for v in metrics["views"]):
        return 1
    if any(metrics.get("total_hygiene", {}).values()):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

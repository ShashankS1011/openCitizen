#!/usr/bin/env python3
"""NVIDIA Kimodo (`Kimodo-SOMA-RP`) 5-Clip Proof-of-Concept Motion Generator for SpaceGame.

`Tools/kimodo/generate_kimodo_poc.py`

Generates 5 high-value SOMA-77 30 FPS `.bvh` proof-of-concept animations aligned with
`Content/Animation/SmartObjects/ergonomic_standards.json` on an AWS Tesla T4 GPU
(`g4dn.xlarge`, 15.4 GB VRAM) using `TEXT_ENCODER_DEVICE=cpu` so LLM2Vec (Llama-3-8B)
offloads cleanly to host RAM and the motion diffusion model runs in < 3 GB VRAM.

The 5 canonical PoC clips:
  1. `kimodo_rifle_patrol_lowready`   — Relaxed muzzle-down tactical rifle patrol walk (loopable, 3.0 s)
  2. `kimodo_division_cover_peek`     — Crouched behind 1.05 m low cover, peeking up to aim, ducking down (4.0 s)
  3. `kimodo_diner_seated_drink`      — Seated at 0.48 m diner booth / 0.76 m table, picking up mug & sipping (4.0 s)
  4. `kimodo_workbench_wrench_repair` — Standing at 0.95 m industrial workbench tightening bolts (loopable, 4.0 s)
  5. `kimodo_bunk_lie_sleep`          — Climbing onto 0.52 m crew bunk mattress and lying down to sleep (4.0 s)

Usage Offline (macOS / CI, zero GPU / kimodo dependency):
    python3 Tools/kimodo/generate_kimodo_poc.py --dry-run

Usage Live on AWS Tesla T4 (`g4dn.xlarge`):
    export HF_TOKEN=hf_...
    export TEXT_ENCODER_DEVICE=cpu
    python3 Tools/kimodo/generate_kimodo_poc.py
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence


REPO_ROOT = Path(__file__).resolve().parents[2]
CONTENT_DIR = REPO_ROOT / "Content"
ERGONOMIC_STANDARDS_PATH = CONTENT_DIR / "Animation" / "SmartObjects" / "ergonomic_standards.json"
COMBAT_STANCES_PATH = CONTENT_DIR / "Animation" / "SmartObjects" / "combat_cover_and_weapon_stances.json"
DEFAULT_OUTPUT_BVH_DIR = REPO_ROOT / "SourceAssets" / "generated" / "kimodo_poc" / "bvh"
DEFAULT_MANIFEST_PATH = REPO_ROOT / "SourceAssets" / "generated" / "kimodo_poc" / "kimodo_poc_manifest.json"

KIMODO_POC_SCHEMA = "spacegame_kimodo_poc_manifest_v1"
DEFAULT_KIMODO_MODEL = "Kimodo-SOMA-RP-v1"
DEFAULT_FPS = 30
DEFAULT_DENOISING_STEPS = 50
DEFAULT_TEXT_ENCODER_DEVICE = "cpu"
DEFAULT_SEED = 42


@dataclass(frozen=True)
class KimodoClipSpec:
    """Declarative specification for one NVIDIA Kimodo SOMA-77 PoC animation clip."""

    clip_id: str
    title: str
    prompt: str
    duration_sec: float
    fps: int
    loopable: bool
    root_motion: bool
    category: str
    stance: str
    ergonomic_profile: str
    ergonomic_archetype: str
    animgym_camera: str
    ergonomic_constraints: dict[str, Any]
    notes: str = ""

    @property
    def num_frames(self) -> int:
        return int(round(self.duration_sec * self.fps))

    @property
    def bvh_filename(self) -> str:
        return f"{self.clip_id}.bvh"

    @property
    def fbx_filename(self) -> str:
        return f"{self.clip_id}.fbx"

    @property
    def target_mh_name(self) -> str:
        return f"MH_{self.clip_id}"


KIMODO_POC_CLIPS: tuple[KimodoClipSpec, ...] = (
    KimodoClipSpec(
        clip_id="kimodo_rifle_patrol_lowready",
        title="Rifle Patrol Low-Ready Walk",
        prompt=(
            "A 1.78 meter tall tactical security operator walks forward steadily at a relaxed patrol pace "
            "of 1.5 meters per second, holding a two-handed rifle in a safe muzzle-down low-ready stance "
            "angled 28 degrees downward across the chest, right hand on the pistol grip and left hand "
            "supporting the foregrip, eyes scanning smoothly ahead with a steady repeatable walking gait."
        ),
        duration_sec=3.0,
        fps=DEFAULT_FPS,
        loopable=True,
        root_motion=True,
        category="patrol",
        stance="rifle_low_ready",
        ergonomic_profile="weapon_rifle",
        ergonomic_archetype="weapons_rifle_and_pistol",
        animgym_camera="combat_3q_full",
        ergonomic_constraints={
            "reference_standing_height_m": 1.78,
            "reference_standing_eye_z_m": 1.66,
            "rifle_foregrip_offset_cm": [25.8, 0.0, 6.2],
            "rifle_buttpad_x_cm": -19.6,
            "rifle_physical_max_dim_m": 0.709,
            "low_ready_pitch_deg": -28.0,
            "patrol_walk_speed_mps": 1.5,
        },
        notes="Relaxed muzzle-down tactical rifle patrol walk (loopable, 3.0 s @ 30 FPS).",
    ),
    KimodoClipSpec(
        clip_id="kimodo_division_cover_peek",
        title="Division-Style Low-Cover Peek & Duck",
        prompt=(
            "A tactical operator starts crouched low behind a 1.05 meter waist-high barricade holding a rifle "
            "in both hands with head tucked safely below 1.05 meters, then smoothly rises up over the 1.05 "
            "meter cover wall to shoulder the rifle and aim down sights steadily forward for one second, "
            "before ducking smoothly back down into tight crouched cover behind the barricade."
        ),
        duration_sec=4.0,
        fps=DEFAULT_FPS,
        loopable=False,
        root_motion=False,
        category="cover",
        stance="cover_low",
        ergonomic_profile="weapon_rifle",
        ergonomic_archetype="weapons_rifle_and_pistol",
        animgym_camera="cover_corner_3q",
        ergonomic_constraints={
            "low_cover_barrier_height_m": 1.05,
            "crouched_head_max_z_m": 1.02,
            "peek_ads_eye_z_m": 1.37,
            "rifle_foregrip_offset_cm": [25.8, 0.0, 6.2],
            "rifle_physical_max_dim_m": 0.709,
        },
        notes="Crouched behind 1.05 m low cover, peeking up to aim over barricade, then ducking back down (4.0 s).",
    ),
    KimodoClipSpec(
        clip_id="kimodo_diner_seated_drink",
        title="Diner Booth Seated Mug Drink",
        prompt=(
            "A person sits relaxed on a 0.48 meter high diner booth seat with a gentle 10 degree backrest "
            "recline facing a 0.76 meter high dining table, casually reaches forward with the right hand "
            "to pick up a mug resting on the 0.76 meter tabletop, lifts the mug smoothly to the mouth "
            "to take a slow sip, and sets the mug back down onto the 0.76 meter table surface."
        ),
        duration_sec=4.0,
        fps=DEFAULT_FPS,
        loopable=False,
        root_motion=False,
        category="living",
        stance="seated_social",
        ergonomic_profile="sit_diner_booth",
        ergonomic_archetype="seated_dining_office_booth",
        animgym_camera="smart_object_3q",
        ergonomic_constraints={
            "seat_pan_z_m": 0.48,
            "table_or_desk_top_z_m": 0.76,
            "hip_to_table_vertical_clearance_m": 0.28,
            "hip_to_hand_forward_reach_m": 0.42,
            "backrest_rake_deg": 10.0,
        },
        notes="Seated at 0.48 m diner booth / 0.76 m table, picking up mug, taking a sip, setting it down (4.0 s).",
    ),
    KimodoClipSpec(
        clip_id="kimodo_workbench_wrench_repair",
        title="Industrial Workbench Wrench Repair",
        prompt=(
            "An engineer stands 0.58 meters in front of a 0.95 meter high industrial metal workbench, "
            "leaning slightly forward with the left hand steadying a mechanical part on the 0.95 meter "
            "work surface while the right hand grips a heavy wrench and rhythmically tightens bolts "
            "with deliberate wrist and elbow torque in a smooth repeatable working cycle."
        ),
        duration_sec=4.0,
        fps=DEFAULT_FPS,
        loopable=True,
        root_motion=False,
        category="living",
        stance="standing_interact",
        ergonomic_profile="stand_workbench_repair",
        ergonomic_archetype="standing_console_intercom_workbench",
        animgym_camera="smart_object_3q",
        ergonomic_constraints={
            "workbench_top_z_m": 0.95,
            "operator_stand_distance_from_front_edge_m": 0.58,
        },
        notes="Standing at 0.95 m industrial workbench (within canonical 0.94 +/- 0.02 m), tightening bolts (loopable, 4.0 s).",
    ),
    KimodoClipSpec(
        clip_id="kimodo_bunk_lie_sleep",
        title="Crew Bunk Climb-In & Lie Down to Sleep",
        prompt=(
            "A crew member stands beside a 0.52 meter high crew bunk mattress, sits smoothly down onto "
            "the 0.52 meter mattress edge, swings both legs up onto the bunk, and lies down relaxed "
            "onto their back and slightly onto one side with their head resting comfortably on the "
            "0.62 meter high pillow to fall asleep."
        ),
        duration_sec=4.0,
        fps=DEFAULT_FPS,
        loopable=False,
        root_motion=True,
        category="living",
        stance="supine_bunk",
        ergonomic_profile="lie_bunk_sleep",
        ergonomic_archetype="bed_and_crew_bunk",
        animgym_camera="smart_object_3q",
        ergonomic_constraints={
            "mattress_surface_z_m": 0.52,
            "supine_hip_z_m": 0.52,
            "pillow_head_offset_along_bed_m": 0.72,
            "pillow_top_z_m": 0.62,
            "entry_clearance_side_m": 0.60,
        },
        notes="Climbing onto 0.52 m crew bunk mattress and lying down relaxed on back/side to sleep (4.0 s).",
    ),
)

KIMODO_POC_CLIPS_BY_ID: dict[str, KimodoClipSpec] = {c.clip_id: c for c in KIMODO_POC_CLIPS}


# =============================================================================
# 1. Ergonomic Alignment Validation Against ergonomic_standards.json
# =============================================================================


def load_ergonomic_standards(path: Path = ERGONOMIC_STANDARDS_PATH) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Ergonomic standards file not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def load_combat_stances(path: Path = COMBAT_STANCES_PATH) -> dict[str, Any]:
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _check_metric_within_tolerance(
    actual: float,
    canonical: float,
    tolerance: float,
    label: str,
    errors: list[str],
    checks: list[dict[str, Any]],
) -> None:
    delta = abs(float(actual) - float(canonical))
    passed = delta <= float(tolerance) + 1e-9
    checks.append(
        {
            "metric": label,
            "actual": float(actual),
            "canonical": float(canonical),
            "tolerance": float(tolerance),
            "delta": round(delta, 6),
            "passed": passed,
        }
    )
    if not passed:
        errors.append(
            f"{label}: actual={actual} deviates from canonical={canonical} by {delta:.4f} (> tol {tolerance})"
        )


def validate_kimodo_poc_specs(
    clips: Sequence[KimodoClipSpec] = KIMODO_POC_CLIPS,
    *,
    ergonomic_standards_path: Path = ERGONOMIC_STANDARDS_PATH,
    combat_stances_path: Path = COMBAT_STANCES_PATH,
) -> dict[str, Any]:
    """Validates all 5 Kimodo PoC prompts, durations, and exact ergonomic heights against SpaceGame contracts."""
    standards = load_ergonomic_standards(ergonomic_standards_path)
    stances_doc = load_combat_stances(combat_stances_path)

    archetypes = standards.get("archetypes", {})
    ref_char = standards.get("architectural_law", {}).get("reference_character", {})
    low_cover_range = (
        stances_doc.get("tactical_cover_prop_classifier", {})
        .get("classification_rules", {})
        .get("low_cover_effective_height_range_m", [0.85, 1.35])
    )

    errors: list[str] = []
    checks: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    if not clips:
        errors.append("No Kimodo PoC clip specs provided.")

    for spec in clips:
        if spec.clip_id in seen_ids:
            errors.append(f"Duplicate clip_id: {spec.clip_id}")
        seen_ids.add(spec.clip_id)

        if not spec.prompt.strip():
            errors.append(f"{spec.clip_id}: prompt is empty")
        if spec.duration_sec <= 0.0:
            errors.append(f"{spec.clip_id}: duration_sec must be > 0 (got {spec.duration_sec})")
        if spec.fps != DEFAULT_FPS:
            errors.append(f"{spec.clip_id}: expected 30 FPS SOMA-77 output (got {spec.fps})")

        arch = archetypes.get(spec.ergonomic_archetype)
        if not isinstance(arch, Mapping):
            errors.append(
                f"{spec.clip_id}: ergonomic_archetype {spec.ergonomic_archetype!r} missing from ergonomic_standards.json"
            )
            continue

        valid_slots = set(arch.get("applies_to_slot_kinds") or [])
        if spec.ergonomic_profile != spec.ergonomic_archetype and spec.ergonomic_profile not in valid_slots:
            errors.append(
                f"{spec.clip_id}: ergonomic_profile {spec.ergonomic_profile!r} not in {sorted(valid_slots)}"
            )

        metrics = arch.get("canonical_metrics") or {}
        tols = arch.get("tolerances") or {}
        c = spec.ergonomic_constraints

        if spec.ergonomic_archetype == "seated_dining_office_booth":
            _check_metric_within_tolerance(
                c["seat_pan_z_m"],
                metrics["seat_pan_z_m"],
                tols["seat_pan_z_m"],
                f"{spec.clip_id}.seat_pan_z_m",
                errors,
                checks,
            )
            _check_metric_within_tolerance(
                c["table_or_desk_top_z_m"],
                metrics["table_or_desk_top_z_m"],
                tols["table_or_desk_top_z_m"],
                f"{spec.clip_id}.table_or_desk_top_z_m",
                errors,
                checks,
            )
            _check_metric_within_tolerance(
                c["hip_to_table_vertical_clearance_m"],
                metrics["hip_to_table_vertical_clearance_m"],
                tols["hip_to_table_vertical_clearance_m"],
                f"{spec.clip_id}.hip_to_table_vertical_clearance_m",
                errors,
                checks,
            )

        elif spec.ergonomic_archetype == "standing_console_intercom_workbench":
            _check_metric_within_tolerance(
                c["workbench_top_z_m"],
                metrics["standing_workbench_top_z_m"],
                tols["standing_workbench_top_z_m"],
                f"{spec.clip_id}.workbench_top_z_m",
                errors,
                checks,
            )
            _check_metric_within_tolerance(
                c["operator_stand_distance_from_front_edge_m"],
                metrics["operator_stand_distance_from_front_edge_m"],
                tols["operator_stand_distance_from_front_edge_m"],
                f"{spec.clip_id}.operator_stand_distance_from_front_edge_m",
                errors,
                checks,
            )

        elif spec.ergonomic_archetype == "bed_and_crew_bunk":
            _check_metric_within_tolerance(
                c["mattress_surface_z_m"],
                metrics["mattress_surface_z_m"],
                tols["mattress_surface_z_m"],
                f"{spec.clip_id}.mattress_surface_z_m",
                errors,
                checks,
            )
            _check_metric_within_tolerance(
                c["pillow_top_z_m"],
                metrics["pillow_top_z_m"],
                tols["pillow_top_z_m"],
                f"{spec.clip_id}.pillow_top_z_m",
                errors,
                checks,
            )
            _check_metric_within_tolerance(
                c["pillow_head_offset_along_bed_m"],
                metrics["pillow_head_offset_along_bed_m"],
                tols["pillow_head_offset_along_bed_m"],
                f"{spec.clip_id}.pillow_head_offset_along_bed_m",
                errors,
                checks,
            )

        elif spec.ergonomic_archetype == "weapons_rifle_and_pistol":
            rifle_cfg = arch.get("rifle") or {}
            if "rifle_foregrip_offset_cm" in c and "angled_foregrip_center_local_cm" in rifle_cfg:
                for axis_idx, axis_name in enumerate(("x", "y", "z")):
                    _check_metric_within_tolerance(
                        c["rifle_foregrip_offset_cm"][axis_idx],
                        rifle_cfg["angled_foregrip_center_local_cm"][axis_idx],
                        tols.get("foregrip_axis_cm", 0.5),
                        f"{spec.clip_id}.rifle_foregrip_{axis_name}_cm",
                        errors,
                        checks,
                    )
            if "reference_standing_height_m" in c and "standing_height_m" in ref_char:
                _check_metric_within_tolerance(
                    c["reference_standing_height_m"],
                    ref_char["standing_height_m"],
                    0.02,
                    f"{spec.clip_id}.reference_standing_height_m",
                    errors,
                    checks,
                )
            if "low_cover_barrier_height_m" in c:
                lo, hi = float(low_cover_range[0]), float(low_cover_range[1])
                h = float(c["low_cover_barrier_height_m"])
                in_range = lo <= h <= hi
                checks.append(
                    {
                        "metric": f"{spec.clip_id}.low_cover_barrier_height_m",
                        "actual": h,
                        "canonical_range": [lo, hi],
                        "passed": in_range,
                    }
                )
                if not in_range:
                    errors.append(
                        f"{spec.clip_id}.low_cover_barrier_height_m={h} outside canonical low cover range [{lo}, {hi}]"
                    )

    return {
        "valid": len(errors) == 0,
        "clip_count": len(clips),
        "loopable_clips": [c.clip_id for c in clips if c.loopable],
        "ergonomic_checks_passed": sum(1 for ck in checks if ck["passed"]),
        "ergonomic_checks_total": len(checks),
        "ergonomic_checks": checks,
        "errors": errors,
    }


# =============================================================================
# 2. Environment, HF_TOKEN & Tesla T4 VRAM Readiness Diagnostics
# =============================================================================


def _detect_hf_token() -> tuple[bool, str]:
    for env_key in ("HF_TOKEN", "HUGGING_FACE_HUB_TOKEN", "HUGGINGFACE_HUB_TOKEN"):
        if os.environ.get(env_key, "").strip():
            return True, f"env:{env_key}"
    token_file = Path.home() / ".cache" / "huggingface" / "token"
    if token_file.is_file() and token_file.read_text(encoding="utf-8").strip():
        return True, str(token_file)
    return False, ""


def check_kimodo_environment(text_encoder_device: str = DEFAULT_TEXT_ENCODER_DEVICE) -> dict[str, Any]:
    """Inspects local/AWS runtime readiness for NVIDIA Kimodo (`nv-tlabs/kimodo`) on Tesla T4."""
    has_kimodo_pkg = importlib.util.find_spec("kimodo") is not None
    kimodo_gen_bin = shutil.which("kimodo_gen") or ""
    kimodo_convert_bin = shutil.which("kimodo_convert") or ""
    has_torch = importlib.util.find_spec("torch") is not None
    has_hf_token, hf_token_source = _detect_hf_token()

    cuda_available = False
    gpu_name = ""
    gpu_vram_gb = 0.0
    if has_torch:
        try:
            import torch  # type: ignore[import-not-found]

            cuda_available = bool(torch.cuda.is_available())
            if cuda_available:
                props = torch.cuda.get_device_properties(0)
                gpu_name = str(props.name)
                gpu_vram_gb = round(float(props.total_memory) / (1024.0**3), 2)
        except Exception:
            cuda_available = False

    missing: list[str] = []
    if not has_kimodo_pkg and not kimodo_gen_bin:
        missing.append("kimodo (nv-tlabs/kimodo package or kimodo_gen CLI)")
    if not has_hf_token:
        missing.append("HF_TOKEN (Hugging Face access token for Llama-3-8B / Kimodo-SOMA-RP)")

    setup_commands = [
        "# 1. Clone and install NVIDIA Kimodo (on AWS g4dn.xlarge Tesla T4)",
        "git clone https://github.com/nv-tlabs/kimodo.git ~/kimodo",
        "cd ~/kimodo && pip install -e .",
        "# 2. Authenticate with Hugging Face (accept nvidia/Kimodo-SOMA-RP-v1 & meta-llama/Meta-Llama-3-8B-Instruct)",
        "export HF_TOKEN=hf_YOUR_TOKEN_HERE",
        "# 3. Offload LLM2Vec text encoder to CPU so denoiser fits in 15.4 GB Tesla T4 VRAM (< 3 GB VRAM used)",
        f"export TEXT_ENCODER_DEVICE={text_encoder_device}",
        "# 4. Run 5-clip SpaceGame Kimodo PoC generator",
        "python3 Tools/kimodo/generate_kimodo_poc.py",
    ]

    return {
        "ready_for_live_generation": len(missing) == 0,
        "has_kimodo_pkg": has_kimodo_pkg,
        "kimodo_gen_bin": kimodo_gen_bin,
        "kimodo_convert_bin": kimodo_convert_bin,
        "has_torch": has_torch,
        "cuda_available": cuda_available,
        "gpu_name": gpu_name,
        "gpu_vram_gb": gpu_vram_gb,
        "has_hf_token": has_hf_token,
        "hf_token_source": hf_token_source,
        "text_encoder_device": text_encoder_device,
        "missing_requirements": missing,
        "setup_commands": setup_commands,
    }


def format_setup_instructions(env_info: Mapping[str, Any]) -> str:
    lines = [
        "[KimodoPoC] Live generation prerequisites missing:",
        *[f"  - {item}" for item in env_info.get("missing_requirements", [])],
        "",
        "Run these exact setup commands on your AWS Tesla T4 (g4dn.xlarge) host:",
        *[f"  {cmd}" for cmd in env_info.get("setup_commands", [])],
    ]
    return "\n".join(lines)


# =============================================================================
# 3. Live Kimodo SOMA-77 Generation (Python API + CLI Fallback)
# =============================================================================


def _generate_clip_via_cli(
    spec: KimodoClipSpec,
    *,
    bvh_out_path: Path,
    model_name: str,
    denoising_steps: int,
    seed: int,
    env: dict[str, str],
) -> tuple[bool, str]:
    """Invokes `kimodo_gen` + `kimodo_convert --bvh_standard_tpose` to emit a 30 FPS SOMA-77 `.bvh`."""
    kimodo_gen_bin = shutil.which("kimodo_gen")
    if not kimodo_gen_bin:
        return False, "kimodo_gen CLI not found on PATH"

    npz_stem = bvh_out_path.with_suffix("")
    npz_path = bvh_out_path.with_suffix(".npz")
    gen_cmd = [
        kimodo_gen_bin,
        spec.prompt,
        "--model",
        model_name,
        "--duration",
        f"{spec.duration_sec:.2f}",
        "--output",
        str(npz_stem),
    ]
    # Include optional steps/seed flags only if supported by installed kimodo_gen --help
    help_proc = subprocess.run(
        [kimodo_gen_bin, "--help"], capture_output=True, text=True, env=env, check=False
    )
    help_text = (help_proc.stdout or "") + (help_proc.stderr or "")
    if "--diffusion_steps" in help_text:
        gen_cmd.extend(["--diffusion_steps", str(denoising_steps)])
    elif "--num_denoising_steps" in help_text:
        gen_cmd.extend(["--num_denoising_steps", str(denoising_steps)])
    elif "--steps" in help_text:
        gen_cmd.extend(["--steps", str(denoising_steps)])
    if "--seed" in help_text:
        gen_cmd.extend(["--seed", str(seed)])
    if "--bvh" in help_text:
        gen_cmd.append("--bvh")
    if "--bvh_standard_tpose" in help_text:
        gen_cmd.append("--bvh_standard_tpose")

    proc = subprocess.run(gen_cmd, env=env, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        return False, f"kimodo_gen exited {proc.returncode}: {(proc.stderr or proc.stdout).strip()[-400:]}"

    if bvh_out_path.is_file():
        return True, f"cli:kimodo_gen -> {bvh_out_path}"

    # Convert generated .npz -> SOMA-77 standard T-pose .bvh via kimodo_convert
    candidate_npzs = [npz_path, *sorted(bvh_out_path.parent.glob(f"{spec.clip_id}*.npz"))]
    found_npz = next((p for p in candidate_npzs if p.is_file()), None)
    if found_npz is None:
        return False, f"kimodo_gen produced neither {bvh_out_path.name} nor {npz_path.name}"

    kimodo_convert_bin = shutil.which("kimodo_convert")
    if not kimodo_convert_bin:
        return False, f"Generated {found_npz}, but kimodo_convert CLI not found on PATH"

    conv_cmd = [kimodo_convert_bin, str(found_npz), str(bvh_out_path), "--bvh_standard_tpose"]
    conv_proc = subprocess.run(conv_cmd, env=env, capture_output=True, text=True, check=False)
    if conv_proc.returncode != 0 or not bvh_out_path.is_file():
        return (
            False,
            f"kimodo_convert failed (rc={conv_proc.returncode}): {(conv_proc.stderr or conv_proc.stdout).strip()[-400:]}",
        )
    return True, f"cli:kimodo_gen+kimodo_convert -> {bvh_out_path}"


def _generate_clip_via_python_api(
    spec: KimodoClipSpec,
    *,
    model: Any,
    bvh_out_path: Path,
    denoising_steps: int,
    seed: int,
) -> tuple[bool, str]:
    """Generates one clip using NVIDIA Kimodo's `load_model` + `save_motion_bvh(..., standard_tpose=True)` API."""
    import torch  # type: ignore[import-not-found]
    from kimodo.exports.bvh import save_motion_bvh  # type: ignore[import-not-found]
    from kimodo.exports.motion_io import save_kimodo_npz  # type: ignore[import-not-found]
    from kimodo.skeleton import SOMASkeleton30, global_rots_to_local_rots  # type: ignore[import-not-found]
    from kimodo.tools import seed_everything  # type: ignore[import-not-found]

    seed_everything(seed)
    device = "cuda:0" if torch.cuda.is_available() else "cpu"

    outputs = model(
        [spec.prompt],
        [spec.num_frames],
        constraint_lst=[],
        num_denoising_steps=denoising_steps,
        num_samples=1,
        multi_prompt=False,
        post_processing=True,
        return_numpy=True,
    )

    # Save companion .npz alongside the .bvh for reproducibility/re-export
    npz_path = bvh_out_path.with_suffix(".npz")
    single = {
        k: (v[0] if hasattr(v, "shape") and len(v.shape) > 0 and v.shape[0] == 1 else v)
        for k, v in outputs.items()
    }
    save_kimodo_npz(str(npz_path), single)

    skeleton = model.skeleton
    if isinstance(skeleton, SOMASkeleton30):
        skeleton = skeleton.somaskel77.to(device)
    joints_pos = torch.from_numpy(outputs["posed_joints"][0]).to(device)
    joints_rot = torch.from_numpy(outputs["global_rot_mats"][0]).to(device)
    local_rot_mats = global_rots_to_local_rots(joints_rot, skeleton)
    root_positions = joints_pos[:, skeleton.root_idx, :]
    save_motion_bvh(
        str(bvh_out_path),
        local_rot_mats,
        root_positions,
        skeleton=skeleton,
        fps=model.fps,
        standard_tpose=True,
    )
    if bvh_out_path.is_file():
        return True, f"python_api:save_motion_bvh(standard_tpose=True) -> {bvh_out_path}"
    return False, "python_api_bvh_not_written"


def build_poc_manifest_doc(
    clips: Sequence[KimodoClipSpec],
    *,
    model_name: str,
    bvh_dir: Path,
    text_encoder_device: str,
    denoising_steps: int,
    seed: int,
    validation: Mapping[str, Any],
    env_info: Mapping[str, Any],
    generation_results: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    return {
        "schema": KIMODO_POC_SCHEMA,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "model": model_name,
        "skeleton": "SOMA-77",
        "fps": DEFAULT_FPS,
        "text_encoder_device": text_encoder_device,
        "denoising_steps": denoising_steps,
        "seed": seed,
        "bvh_output_dir": str(bvh_dir),
        "validation": dict(validation),
        "environment": dict(env_info),
        "clips": [
            {
                **asdict(c),
                "num_frames": c.num_frames,
                "bvh_path": str(bvh_dir / c.bvh_filename),
                "target_mh_name": c.target_mh_name,
            }
            for c in clips
        ],
        "generation_results": list(generation_results),
    }


def run_kimodo_poc(
    *,
    clip_ids: Sequence[str] | None = None,
    model_name: str = DEFAULT_KIMODO_MODEL,
    output_dir: Path = DEFAULT_OUTPUT_BVH_DIR,
    text_encoder_device: str = DEFAULT_TEXT_ENCODER_DEVICE,
    denoising_steps: int = DEFAULT_DENOISING_STEPS,
    seed: int = DEFAULT_SEED,
    dry_run: bool = False,
    overwrite: bool = False,
    manifest_out: Path | None = None,
    ergonomic_standards_path: Path = ERGONOMIC_STANDARDS_PATH,
    combat_stances_path: Path = COMBAT_STANCES_PATH,
) -> tuple[int, dict[str, Any]]:
    """Validates and (when not `--dry-run`) generates all 5 SOMA-77 BVH PoC animations."""
    # Must be set before importing kimodo so LLM2Vec loads onto CPU RAM rather than T4 VRAM.
    os.environ["TEXT_ENCODER_DEVICE"] = text_encoder_device

    if clip_ids:
        selected: list[KimodoClipSpec] = []
        for cid in clip_ids:
            if cid not in KIMODO_POC_CLIPS_BY_ID:
                raise ValueError(
                    f"Unknown clip_id {cid!r}; valid: {sorted(KIMODO_POC_CLIPS_BY_ID)}"
                )
            selected.append(KIMODO_POC_CLIPS_BY_ID[cid])
    else:
        selected = list(KIMODO_POC_CLIPS)

    validation = validate_kimodo_poc_specs(
        selected,
        ergonomic_standards_path=ergonomic_standards_path,
        combat_stances_path=combat_stances_path,
    )
    env_info = check_kimodo_environment(text_encoder_device=text_encoder_device)

    if not validation["valid"]:
        doc = build_poc_manifest_doc(
            selected,
            model_name=model_name,
            bvh_dir=output_dir,
            text_encoder_device=text_encoder_device,
            denoising_steps=denoising_steps,
            seed=seed,
            validation=validation,
            env_info=env_info,
        )
        for err in validation["errors"]:
            print(f"[KimodoPoC][ERROR] {err}", file=sys.stderr)
        return 1, doc

    if dry_run:
        print(
            f"[KimodoPoC][Dry-Run] PASS | model={model_name} | TEXT_ENCODER_DEVICE={text_encoder_device} | "
            f"clips={len(selected)} | ergonomic_checks={validation['ergonomic_checks_passed']}/"
            f"{validation['ergonomic_checks_total']}"
        )
        for spec in selected:
            loop_tag = "LOOP" if spec.loopable else "ONESHOT"
            print(
                f"  - {spec.clip_id:32s} | {spec.duration_sec:3.1f}s ({spec.num_frames:3d}f @ {spec.fps}fps) | "
                f"{loop_tag:7s} | ergo={spec.ergonomic_profile} -> {output_dir / spec.bvh_filename}"
            )
        if not env_info["ready_for_live_generation"]:
            print(
                f"[KimodoPoC][Dry-Run] Live env note (non-fatal in dry-run): missing "
                f"{', '.join(env_info['missing_requirements'])}"
            )
        doc = build_poc_manifest_doc(
            selected,
            model_name=model_name,
            bvh_dir=output_dir,
            text_encoder_device=text_encoder_device,
            denoising_steps=denoising_steps,
            seed=seed,
            validation=validation,
            env_info=env_info,
        )
        if manifest_out is not None:
            manifest_out.parent.mkdir(parents=True, exist_ok=True)
            manifest_out.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
        return 0, doc

    if not env_info["ready_for_live_generation"]:
        print(format_setup_instructions(env_info), file=sys.stderr)
        doc = build_poc_manifest_doc(
            selected,
            model_name=model_name,
            bvh_dir=output_dir,
            text_encoder_device=text_encoder_device,
            denoising_steps=denoising_steps,
            seed=seed,
            validation=validation,
            env_info=env_info,
        )
        return 2, doc

    output_dir.mkdir(parents=True, exist_ok=True)
    run_env = dict(os.environ)
    run_env["TEXT_ENCODER_DEVICE"] = text_encoder_device

    # Prefer direct Python model reuse across all 5 clips when available; fall back cleanly to CLI.
    loaded_model = None
    if env_info["has_kimodo_pkg"]:
        try:
            import torch  # type: ignore[import-not-found]
            from kimodo import load_model  # type: ignore[import-not-found]

            device = "cuda:0" if torch.cuda.is_available() else "cpu"
            print(f"[KimodoPoC] Loading {model_name} on {device} (TEXT_ENCODER_DEVICE={text_encoder_device})...")
            loaded_model, resolved_name = load_model(
                model_name,
                device=device,
                default_family="Kimodo",
                return_resolved_name=True,
            )
            print(f"[KimodoPoC] Loaded model: {resolved_name}")
        except Exception as exc:
            print(
                f"[KimodoPoC] Direct Python model load fallback ({exc}); will use kimodo_gen CLI.",
                file=sys.stderr,
            )
            loaded_model = None

    results: list[dict[str, Any]] = []
    any_failed = False
    for idx, spec in enumerate(selected):
        bvh_path = output_dir / spec.bvh_filename
        if bvh_path.is_file() and not overwrite:
            print(f"[KimodoPoC] Skipping existing {bvh_path}")
            results.append({"clip_id": spec.clip_id, "status": "skipped_existing", "bvh_path": str(bvh_path)})
            continue

        clip_seed = seed + idx
        ok = False
        detail = ""
        if loaded_model is not None:
            ok, detail = _generate_clip_via_python_api(
                spec,
                model=loaded_model,
                bvh_out_path=bvh_path,
                denoising_steps=denoising_steps,
                seed=clip_seed,
            )
        if not ok:
            ok, detail = _generate_clip_via_cli(
                spec,
                bvh_out_path=bvh_path,
                model_name=model_name,
                denoising_steps=denoising_steps,
                seed=clip_seed,
                env=run_env,
            )

        status = "generated" if ok else "failed"
        if not ok:
            any_failed = True
            print(f"[KimodoPoC][FAIL] {spec.clip_id}: {detail}", file=sys.stderr)
        else:
            print(f"[KimodoPoC][OK] {spec.clip_id}: {detail}")
        results.append({"clip_id": spec.clip_id, "status": status, "bvh_path": str(bvh_path), "detail": detail})

    doc = build_poc_manifest_doc(
        selected,
        model_name=model_name,
        bvh_dir=output_dir,
        text_encoder_device=text_encoder_device,
        denoising_steps=denoising_steps,
        seed=seed,
        validation=validation,
        env_info=env_info,
        generation_results=results,
    )
    out_manifest = manifest_out or DEFAULT_MANIFEST_PATH
    out_manifest.parent.mkdir(parents=True, exist_ok=True)
    out_manifest.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    print(f"[KimodoPoC] Manifest written to {out_manifest}")
    return (1 if any_failed else 0), doc


# =============================================================================
# 4. CLI Entrypoint
# =============================================================================


def _parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Generate 5 ergonomically calibrated NVIDIA Kimodo (Kimodo-SOMA-RP) SOMA-77 30 FPS .bvh "
            "proof-of-concept animations on AWS Tesla T4 (TEXT_ENCODER_DEVICE=cpu)."
        )
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate all 5 prompts, ergonomic constraints, and runtime/HF_TOKEN environment offline.",
    )
    parser.add_argument(
        "--clips",
        default="",
        help="Optional comma-separated subset of clip IDs to generate (default: all 5).",
    )
    parser.add_argument(
        "--model",
        default=os.environ.get("KIMODO_MODEL", DEFAULT_KIMODO_MODEL),
        help=f"Kimodo model ID (default: {DEFAULT_KIMODO_MODEL}).",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUTPUT_BVH_DIR,
        help=f"Output directory for 30 FPS SOMA-77 .bvh files (default: {DEFAULT_OUTPUT_BVH_DIR}).",
    )
    parser.add_argument(
        "--text-encoder-device",
        default=os.environ.get("TEXT_ENCODER_DEVICE", DEFAULT_TEXT_ENCODER_DEVICE),
        help=f"Device for LLM2Vec text encoder (default: {DEFAULT_TEXT_ENCODER_DEVICE} for 15.4 GB T4 VRAM).",
    )
    parser.add_argument(
        "--denoising-steps",
        type=int,
        default=DEFAULT_DENOISING_STEPS,
        help=f"Kimodo diffusion denoising steps (default: {DEFAULT_DENOISING_STEPS}).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_SEED,
        help=f"Base RNG seed for deterministic motion generation (default: {DEFAULT_SEED}).",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing .bvh outputs.",
    )
    parser.add_argument(
        "--manifest-out",
        type=Path,
        default=None,
        help="Optional JSON manifest output path.",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)
    clip_ids = [s.strip() for s in args.clips.split(",") if s.strip()] if args.clips else None
    rc, _doc = run_kimodo_poc(
        clip_ids=clip_ids,
        model_name=args.model,
        output_dir=args.out_dir,
        text_encoder_device=args.text_encoder_device,
        denoising_steps=args.denoising_steps,
        seed=args.seed,
        dry_run=args.dry_run,
        overwrite=args.overwrite,
        manifest_out=args.manifest_out,
    )
    return rc


if __name__ == "__main__":
    raise SystemExit(main())

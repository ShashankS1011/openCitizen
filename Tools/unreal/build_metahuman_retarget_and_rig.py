#!/usr/bin/env python3
"""Idempotent UE 5.8 Editor Python Automation Pipeline for Phase B MetaHuman IK Rig,
GASP Offline Batch Retargeting, PoseSearch Database Placeholders, and Planet-Up Control Rig.

Usage inside UE 5.8 Editor (Linux/macOS/Win64):
    UnrealEditor-Cmd SpaceGame.uproject -run=pythonscript \
        -script=Tools/unreal/build_metahuman_retarget_and_rig.py

Usage offline (pure Python 3 validation without Unreal Engine):
    python3 Tools/unreal/build_metahuman_retarget_and_rig.py --offline-validate

Capabilities (100% idempotent, non-destructive):
  1. IK Rig & Retargeter Contract (`IK_UEFN_Mannequin` -> `IK_MetaHuman_Body` via
     `RTG_GASP_To_MetaHuman` & `RTG_Mannequin_To_MetaHuman`):
       - Exact 18-chain anatomy (Spine, Head, Left/RightClavicle, Left/RightArm, Left/RightLeg,
         plus all 10 left/right finger chains) with `pelvis` RetargetRoot and IK Goal Foot Lock.
       - Height-safe bone translation policy (`pelvis=AnimationScaled`, `root/ik_*=Animation`,
         all other body bones=`Skeleton`) eliminating shoulder crunch & foot slide across
         SpaceGame's 162-191 cm MetaHuman cast (`Content/MetaHumans/cast.json`).
  2. Batch Offline GASP Clip Retargeting (`retarget_gasp_library()`):
       - Scans `/Game/Animation/GASP/` against `Content/Animation/SmartObjects/metahuman_anim_manifest.json`.
       - Retargets every discovered clip onto `/Game/Animation/MetaHuman/Retargeted/` via
         `unreal.IKRetargetBatchOperation`, preserving root motion & AnimCurves.
       - Scaffolds / updates the 11 `PoseSearchDatabase` asset placeholders referenced by the
         16 locomotion, prop-carry, seated, and combat overlays in `metahuman_anim_manifest.json`.
  3. Planet-Up Control Rig & Hand-IK Contract (`CR_SpaceMetaHuman_FBIK`):
       - Specifies & scaffolds the exact Control Rig public variables (`bEnableFootLock`,
         `PlanetUpWorld`, `LeftHandIKWorld`, `RightHandIKWorld`, `HandIKAlpha`, `LookAtWorld`,
         `SeatHipTargetWorld`, plus routing pins) so `USpaceAnimInstance` drives curved-planet
         `-PlanetUpWorld` foot-locking and `< 5 mm` hand contact IK on bar drinks, diner food,
         V7 ship HOTAS sticks, engineering panels, elevator buttons, and cargo crates.
"""

from __future__ import annotations

import argparse
import json
import os
import re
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
CONTENT_DIR = REPO_ROOT / "Content"
MANIFEST_PATH = CONTENT_DIR / "Animation" / "SmartObjects" / "metahuman_anim_manifest.json"
CAST_PATH = CONTENT_DIR / "MetaHumans" / "cast.json"
DEFAULT_REPORT_PATH = REPO_ROOT / "Saved" / "Reports" / "phase_b_retarget_rig_report.json"

GASP_SCAN_ROOT = "/Game/Animation/GASP"
GASP_RAW_CLIPS_ROOT = "/Game/Animation/GASP/RawClips"
RETARGETED_OUTPUT_ROOT = "/Game/Animation/MetaHuman/Retargeted"
IK_RIG_FOLDER = "/Game/Animation/Retargeting"
CONTROL_RIG_FOLDER = "/Game/Animation/ControlRig"
BLUEPRINTS_FOLDER = "/Game/Animation/Blueprints"
POSE_SEARCH_DB_FOLDER = "/Game/Animation/GASP/Databases"
POSE_SEARCH_SCHEMA_FOLDER = "/Game/Animation/GASP/MotionMatching"
CHOOSER_FOLDER = "/Game/Animation/GASP/Choosers"

FALLBACK_CLIP_SCAN_ROOTS: tuple[str, ...] = (
    "/Game/Characters/Mannequins/Anims",
    "/Game/Characters/Mannequins/Animations",
    "/Game/MetaHumans",
)

SOURCE_IK_RIG_NAME = "IK_UEFN_Mannequin"
TARGET_IK_RIG_NAME = "IK_MetaHuman_Body"
RETARGETER_NAME = "RTG_GASP_To_MetaHuman"
CONTROL_RIG_NAME = "CR_SpaceMetaHuman_FBIK"
CHOOSER_PRIMARY_PATH = f"{CHOOSER_FOLDER}/CHT_SpaceMetaHuman_PoseSearch"
CHOOSER_LOCOMOTION_ALIAS_PATH = f"{CHOOSER_FOLDER}/CHT_SpaceLocomotion"
BODY_ANIM_BP_PATH = f"{BLUEPRINTS_FOLDER}/ABP_SpaceMetaHuman_Body"
FACE_ANIM_BP_PATH = f"{BLUEPRINTS_FOLDER}/ABP_SpaceMetaHuman_Face"
DEFAULT_RETARGET_BATCH_SIZE = 100

# Canonical multi-skeleton source profiles (GASP UEFN, Lyra Heroes Mannequin, UE5 Mannequins, SpaceGame fallback).
# `IK_UEFN_Mannequin` + `RTG_GASP_To_MetaHuman` remain the primary canonical assets.
SOURCE_SKELETON_PROFILES: tuple[dict[str, Any], ...] = (
    {
        "key": "uefn_mannequin",
        "ik_rig_name": SOURCE_IK_RIG_NAME,
        "retargeter_name": RETARGETER_NAME,
        "skeleton_match_tokens": ("/uefn_mannequin/", "sk_uefn_mannequin"),
        "mesh_candidates": (
            "/Game/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin",
            "/Game/Animation/GASP/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin",
        ),
    },
    {
        "key": "lyra_mannequin",
        "ik_rig_name": "IK_Lyra_Mannequin",
        "retargeter_name": "RTG_Lyra_To_MetaHuman",
        "skeleton_match_tokens": ("/heroes/mannequin/", "/lyra/"),
        "mesh_candidates": (
            "/Game/Characters/Heroes/Mannequin/Meshes/SKM_Manny",
            "/Game/Characters/Heroes/Mannequin/Meshes/SKM_Quinn",
        ),
    },
    {
        "key": "ue5_mannequin",
        "ik_rig_name": "IK_UE5_Mannequin",
        "retargeter_name": "RTG_UE5_Mannequin_To_MetaHuman",
        "skeleton_match_tokens": ("/ue5_mannequins/",),
        "mesh_candidates": (
            "/Game/Characters/UE5_Mannequins/Meshes/SKM_Manny",
            "/Game/Characters/UE5_Mannequins/Meshes/SKM_Manny_Simple",
        ),
    },
    {
        "key": "space_mannequin",
        "ik_rig_name": "IK_Space_Mannequin",
        "retargeter_name": "RTG_Mannequin_To_MetaHuman",
        "skeleton_match_tokens": ("/characters/mannequins/",),
        "mesh_candidates": (
            "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple",
            "/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple",
            "/Game/Characters/Mannequins/Meshes/SKM_Manny",
        ),
    },
)

SEAM_B_REQUIRED_CONTROL_RIG_PINS: tuple[str, ...] = (
    "bEnableFootLock",
    "PlanetUpWorld",
    "LeftHandIKWorld",
    "RightHandIKWorld",
    "HandIKAlpha",
    "LookAtWorld",
    "SeatHipTargetWorld",
)

# =============================================================================
# 1. Canonical UE 5.8 UEFN Mannequin & MetaHuman Body Bone Set
# =============================================================================
IK_AUX_BONES: tuple[str, ...] = (
    "ik_foot_root",
    "ik_foot_l",
    "ik_foot_r",
    "ik_hand_root",
    "ik_hand_gun",
    "ik_hand_l",
    "ik_hand_r",
)

CANONICAL_UE5_BODY_BONES: frozenset[str] = frozenset(
    {
        "root",
        "pelvis",
        "spine_01",
        "spine_02",
        "spine_03",
        "spine_04",
        "spine_05",
        "neck_01",
        "neck_02",
        "head",
        "clavicle_l",
        "upperarm_l",
        "lowerarm_l",
        "hand_l",
        "clavicle_r",
        "upperarm_r",
        "lowerarm_r",
        "hand_r",
        "thigh_l",
        "calf_l",
        "foot_l",
        "ball_l",
        "thigh_r",
        "calf_r",
        "foot_r",
        "ball_r",
        # Left hand fingers
        "thumb_01_l",
        "thumb_02_l",
        "thumb_03_l",
        "index_metacarpal_l",
        "index_01_l",
        "index_02_l",
        "index_03_l",
        "middle_metacarpal_l",
        "middle_01_l",
        "middle_02_l",
        "middle_03_l",
        "ring_metacarpal_l",
        "ring_01_l",
        "ring_02_l",
        "ring_03_l",
        "pinky_metacarpal_l",
        "pinky_01_l",
        "pinky_02_l",
        "pinky_03_l",
        # Right hand fingers
        "thumb_01_r",
        "thumb_02_r",
        "thumb_03_r",
        "index_metacarpal_r",
        "index_01_r",
        "index_02_r",
        "index_03_r",
        "middle_metacarpal_r",
        "middle_01_r",
        "middle_02_r",
        "middle_03_r",
        "ring_metacarpal_r",
        "ring_01_r",
        "ring_02_r",
        "ring_03_r",
        "pinky_metacarpal_r",
        "pinky_01_r",
        "pinky_02_r",
        "pinky_03_r",
        *IK_AUX_BONES,
    }
)

RETARGET_ROOT_BONE = "pelvis"

# Separate Left/RightClavicle chains prevent shoulder crunch when retargeting GASP clips
# across varied MetaHuman body proportions (162 cm to 191 cm). Leg chains bind IK foot goals
# with blend_to_source=1.0 for zero foot sliding.
IK_RIG_CHAINS: tuple[dict[str, Any], ...] = (
    {
        "chain_name": "Spine",
        "start_bone": "spine_01",
        "end_bone": "spine_05",
        "ik_goal": None,
        "goal_bone": None,
        "solver_mode": "FK",
        "translation_mode": "None",
        "blend_to_source": 0.0,
    },
    {
        "chain_name": "Head",
        "start_bone": "neck_01",
        "end_bone": "head",
        "ik_goal": None,
        "goal_bone": None,
        "solver_mode": "FK",
        "translation_mode": "None",
        "blend_to_source": 0.0,
    },
    {
        "chain_name": "LeftClavicle",
        "start_bone": "clavicle_l",
        "end_bone": "clavicle_l",
        "ik_goal": None,
        "goal_bone": None,
        "solver_mode": "FK",
        "translation_mode": "None",
        "blend_to_source": 0.0,
    },
    {
        "chain_name": "RightClavicle",
        "start_bone": "clavicle_r",
        "end_bone": "clavicle_r",
        "ik_goal": None,
        "goal_bone": None,
        "solver_mode": "FK",
        "translation_mode": "None",
        "blend_to_source": 0.0,
    },
    {
        "chain_name": "LeftArm",
        "start_bone": "upperarm_l",
        "end_bone": "hand_l",
        "ik_goal": "hand_l_goal",
        "goal_bone": "hand_l",
        "solver_mode": "IK_And_FK",
        "translation_mode": "None",
        "blend_to_source": 0.0,
    },
    {
        "chain_name": "RightArm",
        "start_bone": "upperarm_r",
        "end_bone": "hand_r",
        "ik_goal": "hand_r_goal",
        "goal_bone": "hand_r",
        "solver_mode": "IK_And_FK",
        "translation_mode": "None",
        "blend_to_source": 0.0,
    },
    {
        "chain_name": "LeftLeg",
        "start_bone": "thigh_l",
        "end_bone": "ball_l",
        "ik_goal": "foot_l_goal",
        "goal_bone": "foot_l",
        "solver_mode": "IK_FootLock",
        "translation_mode": "None",
        "blend_to_source": 1.0,
    },
    {
        "chain_name": "RightLeg",
        "start_bone": "thigh_r",
        "end_bone": "ball_r",
        "ik_goal": "foot_r_goal",
        "goal_bone": "foot_r",
        "solver_mode": "IK_FootLock",
        "translation_mode": "None",
        "blend_to_source": 1.0,
    },
    # 10 finger chains preserve drink glass, dining utensil, HOTAS grip, and rifle finger poses.
    {"chain_name": "LeftThumb",   "start_bone": "thumb_01_l",  "end_bone": "thumb_03_l",  "ik_goal": None, "goal_bone": None, "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
    {"chain_name": "LeftIndex",   "start_bone": "index_01_l",  "end_bone": "index_03_l",  "ik_goal": None, "goal_bone": None, "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
    {"chain_name": "LeftMiddle",  "start_bone": "middle_01_l", "end_bone": "middle_03_l", "ik_goal": None, "goal_bone": None, "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
    {"chain_name": "LeftRing",    "start_bone": "ring_01_l",   "end_bone": "ring_03_l",   "ik_goal": None, "goal_bone": None, "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
    {"chain_name": "LeftPinky",   "start_bone": "pinky_01_l",  "end_bone": "pinky_03_l",  "ik_goal": None, "goal_bone": None, "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
    {"chain_name": "RightThumb",  "start_bone": "thumb_01_r",  "end_bone": "thumb_03_r",  "ik_goal": None, "goal_bone": None, "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
    {"chain_name": "RightIndex",  "start_bone": "index_01_r",  "end_bone": "index_03_r",  "ik_goal": None, "goal_bone": None, "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
    {"chain_name": "RightMiddle", "start_bone": "middle_01_r", "end_bone": "middle_03_r", "ik_goal": None, "goal_bone": None, "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
    {"chain_name": "RightRing",   "start_bone": "ring_01_r",   "end_bone": "ring_03_r",   "ik_goal": None, "goal_bone": None, "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
    {"chain_name": "RightPinky",  "start_bone": "pinky_01_r",  "end_bone": "pinky_03_r",  "ik_goal": None, "goal_bone": None, "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
)

# Height-safe translation retargeting policy for metahuman_base_skel:
#   - pelvis: AnimationScaled (scales vertical hip motion to each MetaHuman's leg length)
#   - root & ik_*: Animation (preserves root motion & IK effector contact transforms verbatim)
#   - all other body bones: Skeleton (uses MetaHuman's own bone lengths, zero shoulder/limb distortion)
BONE_TRANSLATION_RETARGET_POLICY: dict[str, str] = {
    "root": "Animation",
    "pelvis": "AnimationScaled",
    **{ik_bone: "Animation" for ik_bone in IK_AUX_BONES},
    "default_other_bones": "Skeleton",
}

PRESERVED_ANIM_CURVES: tuple[str, ...] = (
    "Speed",
    "FootLock_L",
    "FootLock_R",
    "FootPlant_L",
    "FootPlant_R",
    "DistanceToStop",
    "YawDelta",
    "HandIK_L_Alpha",
    "HandIK_R_Alpha",
)


def resolve_bone_translation_mode(bone_name: str) -> str:
    """Returns exact UE BoneTranslationRetargetingMode string for a given body skeleton bone."""
    low = bone_name.strip().lower()
    if low == "pelvis":
        return "AnimationScaled"
    if low == "root" or low.startswith("ik_"):
        return "Animation"
    return "Skeleton"


# =============================================================================
# 2. Planet-Up Control Rig & Hand-IK Pin Contract (`CR_SpaceMetaHuman_FBIK`)
# =============================================================================
CONTROL_RIG_PUBLIC_PINS: tuple[dict[str, Any], ...] = (
    {
        "name": "bEnableFootLock",
        "cpp_type": "bool",
        "ue_type": "bool",
        "default": True,
        "required": True,
        "driven_by": "USpaceAnimInstance::bEnableFootLock",
        "purpose": "Enables planet-up Full-Body Foot-Lock IK & stair/catwalk step adaptation.",
    },
    {
        "name": "PlanetUpWorld",
        "cpp_type": "FVector",
        "ue_type": "FVector",
        "default": [0.0, 0.0, 1.0],
        "required": True,
        "driven_by": "AActor::GetActorUpVector()",
        "purpose": "Local spherical-planet or banking V7 ship Up unit vector; foot traces fire strictly along -PlanetUpWorld (+45 cm to -60 cm).",
    },
    {
        "name": "LeftHandIKWorld",
        "cpp_type": "FVector",
        "ue_type": "FVector",
        "default": [0.0, 0.0, 0.0],
        "required": True,
        "driven_by": "USpaceAnimInstance::LeftHandIKTargetWorldCm",
        "purpose": "World-space cm effector pin for hand_l (< 5 mm precision on cargo crates, workbenches, HOTAS throttle, rifle forend).",
    },
    {
        "name": "RightHandIKWorld",
        "cpp_type": "FVector",
        "ue_type": "FVector",
        "default": [0.0, 0.0, 0.0],
        "required": True,
        "driven_by": "FSpaceSmartObjectClaim::HandIKTargetWorldCm",
        "purpose": "World-space cm effector pin for hand_r (< 5 mm precision on elevator/door buttons, keypads, bar drinks, diner utensils, HOTAS stick).",
    },
    {
        "name": "HandIKAlpha",
        "cpp_type": "float",
        "ue_type": "float",
        "default": 0.0,
        "range": [0.0, 1.0],
        "required": True,
        "driven_by": "USpaceAnimInstance::HandIKAlpha",
        "purpose": "Normalized [0..1] blend weight activating Left/Right Hand-IK effectors during Smart-Object and carry interactions.",
    },
    {
        "name": "LookAtWorld",
        "cpp_type": "FVector",
        "ue_type": "FVector",
        "default": [0.0, 0.0, 0.0],
        "required": True,
        "driven_by": "USpaceAnimInstance::LookAtTargetWorldCm",
        "purpose": "World-space cm gaze target distributed across spine_04 (15%), neck_01 (25%), head (35%), and MetaHuman eyes (25%) within +-70 deg cone.",
    },
    {
        "name": "SeatHipTargetWorld",
        "cpp_type": "FVector",
        "ue_type": "FVector",
        "default": [0.0, 0.0, 0.0],
        "required": True,
        "driven_by": "FSpaceSmartObjectClaim::SeatHipWorldCm",
        "purpose": "World-space cm pelvis anchor compensating across 162-191 cm MetaHuman heights on bar stools, diner booths, benches, floor cushions, and V7 pilot helms.",
    },
    {
        "name": "HandIKMode",
        "cpp_type": "FName",
        "ue_type": "FName",
        "default": "None",
        "required": False,
        "driven_by": "USpaceAnimInstance::HandIKMode",
        "purpose": "Selects active effector routing among the 8 manifest hand_ik_modes (Left/Right/TwoHand/DrinkGlass/EatUtensil/KeypadPress/HotasStick/None).",
    },
    {
        "name": "SeatHipAlpha",
        "cpp_type": "float",
        "ue_type": "float",
        "default": 0.0,
        "range": [0.0, 1.0],
        "required": False,
        "driven_by": "USpaceAnimInstance::SeatHipAlpha",
        "purpose": "Normalized [0..1] pelvis blend weight toward SeatHipTargetWorld while seated.",
    },
    {
        "name": "LookAtAlpha",
        "cpp_type": "float",
        "ue_type": "float",
        "default": 0.0,
        "range": [0.0, 1.0],
        "required": False,
        "driven_by": "USpaceAnimInstance::LookAtAlpha",
        "purpose": "Normalized [0..1] damped head/spine look-at engagement weight.",
    },
    {
        "name": "FootTraceUpCm",
        "cpp_type": "float",
        "ue_type": "float",
        "default": 45.0,
        "range": [10.0, 100.0],
        "required": False,
        "driven_by": "metahuman_anim_manifest.planet_up_coordinate_policy.foot_ik_trace_up_cm",
        "purpose": "Start offset along +PlanetUpWorld for foot ground/stair raycasts.",
    },
    {
        "name": "FootTraceDownCm",
        "cpp_type": "float",
        "ue_type": "float",
        "default": 60.0,
        "range": [10.0, 120.0],
        "required": False,
        "driven_by": "metahuman_anim_manifest.planet_up_coordinate_policy.foot_ik_trace_down_cm",
        "purpose": "End offset along -PlanetUpWorld for foot ground/stair raycasts.",
    },
)

CONTROL_RIG_FBIK_SOLVER_SPEC: dict[str, Any] = {
    "control_rig_name": CONTROL_RIG_NAME,
    "asset_path": f"{CONTROL_RIG_FOLDER}/{CONTROL_RIG_NAME}",
    "root_bone": "pelvis",
    "foot_effectors": [
        {"bone": "foot_l", "pole_bone": "calf_l", "lock_curve": "FootLock_L"},
        {"bone": "foot_r", "pole_bone": "calf_r", "lock_curve": "FootLock_R"},
    ],
    "hand_effectors": [
        {"bone": "hand_l", "pole_bone": "lowerarm_l", "target_pin": "LeftHandIKWorld", "max_contact_error_mm": 5.0},
        {"bone": "hand_r", "pole_bone": "lowerarm_r", "target_pin": "RightHandIKWorld", "max_contact_error_mm": 5.0},
    ],
    "look_at_distribution": {
        "spine_04": 0.15,
        "neck_01": 0.25,
        "head": 0.35,
        "metahuman_eyes": 0.25,
        "max_cone_deg": 70.0,
    },
    "foot_trace_axis": "-PlanetUpWorld",
    "foot_trace_up_cm": 45.0,
    "foot_trace_down_cm": 60.0,
}

# Maps every manifest `allowed_hand_ik_modes` entry to its Control Rig effector pins & tolerance.
HAND_IK_MODE_ROUTING: dict[str, dict[str, Any]] = {
    "Left":        {"effectors": ["hand_l"],           "pins": ["LeftHandIKWorld"],                     "max_error_mm": 5.0},
    "Right":       {"effectors": ["hand_r"],           "pins": ["RightHandIKWorld"],                    "max_error_mm": 5.0},
    "TwoHand":     {"effectors": ["hand_l", "hand_r"], "pins": ["LeftHandIKWorld", "RightHandIKWorld"], "max_error_mm": 5.0},
    "DrinkGlass":  {"effectors": ["hand_r"],           "pins": ["RightHandIKWorld"],                    "max_error_mm": 4.0},
    "EatUtensil":  {"effectors": ["hand_l", "hand_r"], "pins": ["LeftHandIKWorld", "RightHandIKWorld"], "max_error_mm": 4.0},
    "KeypadPress": {"effectors": ["hand_l", "hand_r"], "pins": ["LeftHandIKWorld", "RightHandIKWorld"], "max_error_mm": 4.5},
    "HotasStick":  {"effectors": ["hand_l", "hand_r"], "pins": ["LeftHandIKWorld", "RightHandIKWorld"], "max_error_mm": 4.0},
    "None":        {"effectors": [],                   "pins": [],                                      "max_error_mm": 0.0},
}


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name, "").strip().lower()
    if not raw:
        return default
    return raw in ("1", "true", "yes", "on")


def _env_int(name: str, default: int = 0) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def normalize_ue_package_path(asset_or_pkg_path: str) -> str:
    """Normalizes `/Game/Foo/Bar.Bar` -> `/Game/Foo/Bar` without trailing slashes."""
    return str(asset_or_pkg_path or "").strip().split(".", 1)[0].rstrip("/")


def resolve_source_skeleton_profile(skeleton_path: str) -> dict[str, Any]:
    """Maps a source USkeleton package path to its matching IK Rig, Retargeter, and preview USkeletalMesh candidates."""
    norm = normalize_ue_package_path(skeleton_path)
    low = norm.lower()
    for prof in SOURCE_SKELETON_PROFILES:
        if any(tok in low for tok in prof["skeleton_match_tokens"]):
            return {
                "key": prof["key"],
                "skeleton_path": norm,
                "ik_rig_name": prof["ik_rig_name"],
                "retargeter_name": prof["retargeter_name"],
                "mesh_candidates": list(prof["mesh_candidates"]),
            }

    stem = norm.rsplit("/", 1)[-1] if "/" in norm else (norm or "Custom")
    slug = re.sub(r"[^A-Za-z0-9]+", "_", stem).strip("_") or "Custom"
    if slug.lower().startswith("sk_"):
        slug = slug[3:] or slug
    return {
        "key": f"custom_{slug.lower()}",
        "skeleton_path": norm,
        "ik_rig_name": f"IK_{slug}",
        "retargeter_name": f"RTG_{slug}_To_MetaHuman",
        "mesh_candidates": [],
    }


def compute_retargeted_output_path(
    src_package_path: str,
    asset_name: str,
    *,
    source_root: str = GASP_SCAN_ROOT,
    output_root: str = RETARGETED_OUTPUT_ROOT,
    prefix: str = "MH_",
) -> str:
    """Computes deterministic `/Game/Animation/MetaHuman/Retargeted/<bucket>/MH_<Clip>` path.

    Preserves canonical RawClips bucket subpaths (e.g. `Locomotion/Walk`, `Combat/Rifle`) while
    keeping flat fallback clips cleanly directly under `output_root`.
    """
    norm_src = normalize_ue_package_path(src_package_path)
    src_folder = norm_src.rsplit("/", 1)[0] if "/" in norm_src else ""
    out_base = normalize_ue_package_path(output_root)
    clean_name = asset_name if asset_name.startswith(prefix) else f"{prefix}{asset_name}"

    sub_rel = ""
    for root_cand in (GASP_RAW_CLIPS_ROOT, source_root):
        r_norm = normalize_ue_package_path(root_cand)
        if not r_norm:
            continue
        if src_folder == r_norm:
            sub_rel = ""
            break
        if src_folder.startswith(r_norm + "/"):
            sub_rel = src_folder[len(r_norm) + 1 :].strip("/")
            break

    if sub_rel:
        return f"{out_base}/{sub_rel}/{clean_name}"
    return f"{out_base}/{clean_name}"


def plan_skeleton_retarget_batches(
    grouped_clips: dict[str, list[Any]],
    *,
    max_clips: int = 0,
    batch_size: int = DEFAULT_RETARGET_BATCH_SIZE,
) -> tuple[list[dict[str, Any]], int]:
    """Deterministically chunks per-skeleton clip lists into bounded batches respecting `max_clips` (0 = unlimited)."""
    safe_batch = max(1, int(batch_size or DEFAULT_RETARGET_BATCH_SIZE))
    cap = int(max_clips or 0)
    remaining = cap if cap > 0 else None
    planned: list[dict[str, Any]] = []
    total_selected = 0

    for skel_path in sorted(grouped_clips.keys()):
        items = list(grouped_clips[skel_path])
        if not items:
            continue
        if remaining is not None:
            if remaining <= 0:
                break
            items = items[:remaining]
            remaining -= len(items)
        total_selected += len(items)
        chunks = [items[i : i + safe_batch] for i in range(0, len(items), safe_batch)]
        planned.append(
            {
                "skeleton_path": skel_path,
                "profile": resolve_source_skeleton_profile(skel_path),
                "total_clips": len(items),
                "chunks": chunks,
            }
        )
    return planned, total_selected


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


def load_manifest(manifest_path: Path = MANIFEST_PATH) -> dict[str, Any]:
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def _game_path_to_disk_uasset(game_path: str, content_dir: Path = CONTENT_DIR) -> Path:
    pkg = game_path.split(".", 1)[0].strip()
    rel = pkg[len("/Game/"):] if pkg.startswith("/Game/") else pkg.lstrip("/")
    return content_dir / f"{rel}.uasset"


def count_missing_fab_gasp_dropins(
    manifest: dict[str, Any],
    content_dir: Path = CONTENT_DIR,
) -> tuple[int, list[str]]:
    """Counts expected Epic Fab GASP raw clips under /Game/Animation/GASP/RawClips not yet present."""
    expected: set[str] = set()
    for ov in manifest.get("locomotion_and_combat_overlays", []):
        for p in ov.get("expected_gasp_import_paths", []):
            ps = str(p).split(".", 1)[0]
            if ps.startswith(GASP_RAW_CLIPS_ROOT):
                expected.add(ps)
    missing: list[str] = []
    for gpath in sorted(expected):
        present = False
        if HAS_UNREAL and hasattr(unreal, "EditorAssetLibrary"):
            try:
                present = bool(unreal.EditorAssetLibrary.does_asset_exist(gpath))
            except Exception:
                present = False
        if not present:
            present = _game_path_to_disk_uasset(gpath, content_dir=content_dir).is_file()
        if not present:
            missing.append(gpath)
    return len(missing), missing


# =============================================================================
# 3. Offline & Pre-Flight Validation Engine
# =============================================================================
def validate_pipeline_spec(manifest_path: Path = MANIFEST_PATH) -> dict[str, Any]:
    """Validates every IK Rig chain, bone name, translation retarget mode, Control Rig pin,
    and 100% alignment with `metahuman_anim_manifest.json` (`18` recipes, `16` overlays, `4` moods).
    """
    manifest = load_manifest(manifest_path)
    errors: list[str] = []

    # A. Validate RetargetRoot and all 18 IK Rig chains against CANONICAL_UE5_BODY_BONES.
    if RETARGET_ROOT_BONE not in CANONICAL_UE5_BODY_BONES:
        errors.append(f"Invalid RETARGET_ROOT_BONE: {RETARGET_ROOT_BONE}")

    seen_chains: set[str] = set()
    seen_goals: set[str] = set()
    for ch in IK_RIG_CHAINS:
        cname = str(ch["chain_name"])
        sb = str(ch["start_bone"])
        eb = str(ch["end_bone"])
        gb = ch.get("goal_bone")
        goal = ch.get("ik_goal")
        if cname in seen_chains:
            errors.append(f"Duplicate IK Rig chain: {cname}")
        seen_chains.add(cname)
        if sb not in CANONICAL_UE5_BODY_BONES:
            errors.append(f"Chain {cname} invalid start_bone: {sb}")
        if eb not in CANONICAL_UE5_BODY_BONES:
            errors.append(f"Chain {cname} invalid end_bone: {eb}")
        if gb is not None and gb not in CANONICAL_UE5_BODY_BONES:
            errors.append(f"Chain {cname} invalid goal_bone: {gb}")
        if goal is not None:
            if goal in seen_goals:
                errors.append(f"Duplicate IK goal: {goal}")
            seen_goals.add(str(goal))
            if gb is None:
                errors.append(f"Chain {cname} specifies ik_goal '{goal}' without goal_bone")

    # B. Validate height-safe bone translation retargeting policy against manifest.
    manifest_policy = manifest.get("skeleton_and_retarget_pipeline", {}).get("translation_retargeting_policy", {})
    if resolve_bone_translation_mode("pelvis") != "AnimationScaled":
        errors.append("pelvis must use AnimationScaled translation retargeting")
    if resolve_bone_translation_mode("root") != "Animation":
        errors.append("root must use Animation translation retargeting")
    for ikb in IK_AUX_BONES:
        if resolve_bone_translation_mode(ikb) != "Animation":
            errors.append(f"{ikb} must use Animation translation retargeting")
    for sample_bone in ("spine_01", "spine_02", "clavicle_l", "upperarm_r", "thigh_l", "foot_r", "head"):
        if resolve_bone_translation_mode(sample_bone) != "Skeleton":
            errors.append(f"{sample_bone} must use Skeleton translation retargeting")
    if manifest_policy.get("pelvis") != "AnimationScaled" or manifest_policy.get("root") != "Animation":
        errors.append(f"Manifest translation_retargeting_policy drift: {manifest_policy}")

    # C. Validate Control Rig pins & planet-up policy alignment with manifest.
    pin_names = {str(p["name"]) for p in CONTROL_RIG_PUBLIC_PINS}
    required_pins = {
        "bEnableFootLock",
        "PlanetUpWorld",
        "LeftHandIKWorld",
        "RightHandIKWorld",
        "HandIKAlpha",
        "LookAtWorld",
        "SeatHipTargetWorld",
    }
    missing_pins = sorted(required_pins - pin_names)
    if missing_pins:
        errors.append(f"Missing required Control Rig pins: {missing_pins}")

    # Verify Control Rig bone references exist in CANONICAL_UE5_BODY_BONES.
    if CONTROL_RIG_FBIK_SOLVER_SPEC["root_bone"] not in CANONICAL_UE5_BODY_BONES:
        errors.append(f"Invalid Control Rig root_bone: {CONTROL_RIG_FBIK_SOLVER_SPEC['root_bone']}")
    for eff in CONTROL_RIG_FBIK_SOLVER_SPEC["foot_effectors"] + CONTROL_RIG_FBIK_SOLVER_SPEC["hand_effectors"]:
        if eff["bone"] not in CANONICAL_UE5_BODY_BONES:
            errors.append(f"Control Rig invalid effector bone: {eff['bone']}")
        if eff["pole_bone"] not in CANONICAL_UE5_BODY_BONES:
            errors.append(f"Control Rig invalid pole_bone: {eff['pole_bone']}")

    look_weights = CONTROL_RIG_FBIK_SOLVER_SPEC["look_at_distribution"]
    w_sum = look_weights["spine_04"] + look_weights["neck_01"] + look_weights["head"] + look_weights["metahuman_eyes"]
    if abs(w_sum - 1.0) > 1e-6:
        errors.append(f"Look-at weight distribution must sum to 1.0 (got {w_sum})")

    planet_policy = manifest.get("planet_up_coordinate_policy", {})
    if float(planet_policy.get("foot_ik_trace_up_cm", 0.0)) != CONTROL_RIG_FBIK_SOLVER_SPEC["foot_trace_up_cm"]:
        errors.append("Control Rig foot_trace_up_cm drifted from manifest planet_up_coordinate_policy")
    if float(planet_policy.get("foot_ik_trace_down_cm", 0.0)) != CONTROL_RIG_FBIK_SOLVER_SPEC["foot_trace_down_cm"]:
        errors.append("Control Rig foot_trace_down_cm drifted from manifest planet_up_coordinate_policy")

    # D. Verify 100% alignment with metahuman_anim_manifest.json (18 recipes, 16 overlays, 4 moods, 8 HandIK modes).
    recipes = manifest.get("slot_kind_recipes", {})
    overlays = manifest.get("locomotion_and_combat_overlays", [])
    moods = manifest.get("conversation_mood_presets", {})
    allowed_ik = set(manifest.get("allowed_hand_ik_modes", []))

    if len(recipes) < 18:
        errors.append(f"Expected >= 18 slot_kind_recipes in manifest (got {len(recipes)})")
    if len(overlays) != 16:
        errors.append(f"Expected 16 locomotion_and_combat_overlays in manifest (got {len(overlays)})")
    if len(moods) != 4:
        errors.append(f"Expected 4 conversation_mood_presets in manifest (got {len(moods)})")

    if set(HAND_IK_MODE_ROUTING.keys()) != allowed_ik:
        errors.append(f"HAND_IK_MODE_ROUTING mismatch vs manifest allowed_hand_ik_modes: {allowed_ik}")
    for mode_name, cfg in HAND_IK_MODE_ROUTING.items():
        if cfg["max_error_mm"] > 5.0:
            errors.append(f"HandIKMode '{mode_name}' exceeds 5 mm tolerance ({cfg['max_error_mm']} mm)")
        for bone in cfg["effectors"]:
            if bone not in CANONICAL_UE5_BODY_BONES:
                errors.append(f"HandIKMode '{mode_name}' invalid effector bone: {bone}")
        for pin in cfg["pins"]:
            if pin not in pin_names:
                errors.append(f"HandIKMode '{mode_name}' references unknown pin: {pin}")

    for rk, rec in recipes.items():
        if rec.get("hand_ik_mode") not in HAND_IK_MODE_ROUTING:
            errors.append(f"Recipe '{rk}' uses unrouted hand_ik_mode '{rec.get('hand_ik_mode')}'")

    layered_bone = manifest.get("skeleton_and_retarget_pipeline", {}).get("layered_blend_upper_body_bone", "")
    if layered_bone not in CANONICAL_UE5_BODY_BONES:
        errors.append(f"Manifest layered_blend_upper_body_bone invalid: {layered_bone}")

    pose_search_dbs = sorted({str(ov["pose_search_database"]) for ov in overlays if ov.get("pose_search_database")})
    pose_search_schemas = sorted({str(ov["pose_search_schema"]) for ov in overlays if ov.get("pose_search_schema")})
    chooser_tables = sorted(
        {
            CHOOSER_LOCOMOTION_ALIAS_PATH,
            *(str(ov["chooser_table"]) for ov in overlays if ov.get("chooser_table")),
        }
    )

    return {
        "schema": "spacegame_metahuman_retarget_validation_v1",
        "passed": len(errors) == 0,
        "errors": errors,
        "source_ik_rig": f"{IK_RIG_FOLDER}/{SOURCE_IK_RIG_NAME}",
        "target_ik_rig": f"{IK_RIG_FOLDER}/{TARGET_IK_RIG_NAME}",
        "retargeter_asset": f"{IK_RIG_FOLDER}/{RETARGETER_NAME}",
        "control_rig_asset": f"{CONTROL_RIG_FOLDER}/{CONTROL_RIG_NAME}",
        "body_anim_bp": BODY_ANIM_BP_PATH,
        "face_anim_bp": FACE_ANIM_BP_PATH,
        "chooser_tables": chooser_tables,
        "retarget_root_bone": RETARGET_ROOT_BONE,
        "chain_count": len(IK_RIG_CHAINS),
        "ik_goal_count": len(seen_goals),
        "canonical_bone_count": len(CANONICAL_UE5_BODY_BONES),
        "control_rig_pin_count": len(CONTROL_RIG_PUBLIC_PINS),
        "required_control_rig_pins": sorted(required_pins),
        "manifest_alignment": {
            "slot_kind_recipes": len(recipes),
            "overlays": len(overlays),
            "moods": len(moods),
            "hand_ik_modes": len(HAND_IK_MODE_ROUTING),
            "pose_search_databases": len(pose_search_dbs),
            "pose_search_schemas": len(pose_search_schemas),
            "chooser_tables": len(chooser_tables),
        },
        "pose_search_databases": pose_search_dbs,
        "pose_search_schemas": pose_search_schemas,
    }


# =============================================================================
# 4. Live UE 5.8 Editor Execution Functions (Idempotent & Defensively Guarded)
# =============================================================================
def _ensure_ue_directory(game_dir: str) -> None:
    if not HAS_UNREAL:
        return
    eal = getattr(unreal, "EditorAssetLibrary", None)
    if eal is None:
        return
    try:
        if not eal.does_directory_exist(game_dir):
            eal.make_directory(game_dir)
    except Exception as exc:
        _warn(f"Could not ensure UE directory {game_dir}: {exc}")


def _ue_asset_exists(game_path: str) -> bool:
    if not HAS_UNREAL or not game_path:
        return False
    eal = getattr(unreal, "EditorAssetLibrary", None)
    if eal is None:
        return False
    try:
        return bool(eal.does_asset_exist(game_path.split(".", 1)[0]))
    except Exception:
        return False


def _ue_load_asset(game_path: str) -> Any:
    if not _ue_asset_exists(game_path):
        return None
    try:
        return unreal.EditorAssetLibrary.load_asset(game_path.split(".", 1)[0])
    except Exception as exc:
        _warn(f"Failed loading UE asset {game_path}: {exc}")
        return None


def _ue_save_asset(asset: Any, asset_path: str = "") -> bool:
    if not HAS_UNREAL or asset is None:
        return False
    eal = getattr(unreal, "EditorAssetLibrary", None)
    if eal is None:
        return False
    try:
        if hasattr(eal, "save_loaded_asset"):
            return bool(eal.save_loaded_asset(asset, False))
    except TypeError:
        try:
            return bool(eal.save_loaded_asset(asset))
        except Exception as exc:
            _warn(f"save_loaded_asset warning ({asset_path}): {exc}")
    except Exception as exc:
        _warn(f"save_loaded_asset warning ({asset_path}): {exc}")
    if asset_path and hasattr(eal, "save_asset"):
        try:
            return bool(eal.save_asset(asset_path.split(".", 1)[0], False))
        except Exception:
            pass
    return False


def _create_or_load_asset_ue(
    name: str,
    folder: str,
    asset_cls_names: tuple[str, ...],
    factory_cls_names: tuple[str, ...] = (),
) -> tuple[Any, bool, str]:
    """Defensively creates or loads a UE 5.8 asset across minor Python binding variations.

    Returns `(asset_or_None, was_created, status_note)`.
    """
    asset_path = f"{folder.rstrip('/')}/{name}"
    if not HAS_UNREAL:
        return None, False, "offline"

    _ensure_ue_directory(folder)
    if _ue_asset_exists(asset_path):
        loaded = _ue_load_asset(asset_path)
        if loaded is not None:
            return loaded, False, "existing"

    asset_cls = None
    for cname in asset_cls_names:
        candidate = getattr(unreal, cname, None)
        if candidate is not None:
            asset_cls = candidate
            break
    if asset_cls is None:
        return None, False, f"missing_class:{','.join(asset_cls_names)}"

    factory = None
    for fname in factory_cls_names:
        fcls = getattr(unreal, fname, None)
        if fcls is not None:
            try:
                factory = fcls()
                break
            except Exception:
                factory = None

    try:
        asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    except Exception as exc:
        return None, False, f"no_asset_tools:{exc}"

    created = None
    for fac_try in ([factory, None] if factory is not None else [None]):
        try:
            created = asset_tools.create_asset(name, folder, asset_cls, fac_try)
            if created is not None:
                break
        except Exception as exc:
            _warn(f"create_asset attempt ({asset_path}, factory={type(fac_try).__name__}): {exc}")

    if created is not None:
        _ue_save_asset(created, asset_path)
        return created, True, "created"
    return None, False, "create_returned_none"


def _asset_class_name_from_data(adata: Any) -> str:
    try:
        if hasattr(adata, "asset_class_path"):
            return str(adata.asset_class_path.asset_name)
    except Exception:
        pass
    try:
        return str(getattr(adata, "asset_class", ""))
    except Exception:
        return ""


def _discover_character_assets_ue(manifest: dict[str, Any]) -> dict[str, Any]:
    """Resolves real USkeletalMesh and USkeleton assets for GASP/Mannequin source and MetaHuman Body/Face targets."""
    pipe = manifest.get("skeleton_and_retarget_pipeline", {})
    found: dict[str, Any] = {
        "source_mesh": None,
        "source_mesh_path": "",
        "target_body_mesh": None,
        "target_body_mesh_path": "",
        "target_body_skeleton": None,
        "target_body_skeleton_path": "",
        "target_face_skeleton": None,
        "target_face_skeleton_path": "",
    }
    if not HAS_UNREAL:
        return found

    skm_cls = getattr(unreal, "SkeletalMesh", None)
    skel_cls = getattr(unreal, "Skeleton", None)

    def _try_load_typed(path: str, expected_cls: Any) -> Any:
        obj = _ue_load_asset(path)
        if obj is not None and expected_cls is not None and isinstance(obj, expected_cls):
            return obj
        return None

    # 1. Source GASP / UEFN / Lyra / Mannequin primary preview USkeletalMesh (prefer staged UEFN Mannequin first!)
    src_candidates = [
        "/Game/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin",
        "/Game/Animation/GASP/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin",
        "/Game/Characters/UE5_Mannequins/Meshes/SKM_Manny",
        "/Game/Characters/Heroes/Mannequin/Meshes/SKM_Manny",
        "/Game/Animation/GASP/Characters/UEFN_Mannequin/Meshes/SKM_Manny",
        "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple",
        "/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple",
        str(pipe.get("source_gasp_skeleton", "")),
        str(pipe.get("legacy_mannequin_skeleton", "")),
    ]
    for cand in src_candidates:
        if not cand:
            continue
        m = _try_load_typed(cand, skm_cls)
        if m is not None:
            found["source_mesh"] = m
            found["source_mesh_path"] = cand.split(".", 1)[0]
            break

    # 2. Target MetaHuman Body USkeletalMesh & Face USkeleton from cast.json + /Game/MetaHumans
    cast_body_candidates: list[str] = []
    cast_face_candidates: list[str] = []
    if CAST_PATH.is_file():
        try:
            cast_doc = json.loads(CAST_PATH.read_text(encoding="utf-8"))
            for role_rec in cast_doc.get("roles", {}).values():
                if isinstance(role_rec, dict) and role_rec.get("built"):
                    if role_rec.get("body"):
                        cast_body_candidates.append(str(role_rec["body"]))
                    if role_rec.get("face"):
                        cast_face_candidates.append(str(role_rec["face"]))
        except Exception:
            pass

    for cand in cast_body_candidates:
        m = _try_load_typed(cand, skm_cls)
        if m is not None:
            found["target_body_mesh"] = m
            found["target_body_mesh_path"] = cand.split(".", 1)[0]
            break

    if found["target_body_mesh"] is None:
        try:
            reg = unreal.AssetRegistryHelpers.get_asset_registry()
            for adata in reg.get_assets_by_path("/Game/MetaHumans", recursive=True) or []:
                if _asset_class_name_from_data(adata) == "SkeletalMesh" and "body" in str(adata.asset_name).lower():
                    pkg = str(adata.package_name)
                    m = _try_load_typed(pkg, skm_cls)
                    if m is not None:
                        found["target_body_mesh"] = m
                        found["target_body_mesh_path"] = pkg
                        break
        except Exception:
            pass

    # Fallback preview body mesh so IK_MetaHuman_Body still builds cleanly on clean checkouts.
    if found["target_body_mesh"] is None:
        for fb in ("/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple", "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"):
            m = _try_load_typed(fb, skm_cls)
            if m is not None:
                found["target_body_mesh"] = m
                found["target_body_mesh_path"] = fb
                break

    # Target Body USkeleton
    for cand_sk in (str(pipe.get("target_metahuman_body_skeleton", "")), str(pipe.get("legacy_mannequin_skeleton", ""))):
        sk = _try_load_typed(cand_sk, skel_cls)
        if sk is not None:
            found["target_body_skeleton"] = sk
            found["target_body_skeleton_path"] = cand_sk.split(".", 1)[0]
            break
    if found["target_body_skeleton"] is None and found["target_body_mesh"] is not None:
        try:
            sk = found["target_body_mesh"].get_editor_property("skeleton")
            if sk is not None:
                found["target_body_skeleton"] = sk
                found["target_body_skeleton_path"] = sk.get_path_name().split(".", 1)[0]
        except Exception:
            pass

    # Target Face USkeleton
    face_skel_manifest = str(pipe.get("target_metahuman_face_skeleton", ""))
    sk_f = _try_load_typed(face_skel_manifest, skel_cls)
    if sk_f is not None:
        found["target_face_skeleton"] = sk_f
        found["target_face_skeleton_path"] = face_skel_manifest.split(".", 1)[0]
    else:
        for cand_fm in cast_face_candidates:
            fm = _try_load_typed(cand_fm, skm_cls)
            if fm is not None:
                try:
                    sk_f = fm.get_editor_property("skeleton")
                    if sk_f is not None:
                        found["target_face_skeleton"] = sk_f
                        found["target_face_skeleton_path"] = sk_f.get_path_name().split(".", 1)[0]
                        break
                except Exception:
                    pass
    if found["target_face_skeleton"] is None:
        try:
            reg = unreal.AssetRegistryHelpers.get_asset_registry()
            for adata in reg.get_assets_by_path("/Game/MetaHumans", recursive=True) or []:
                if _asset_class_name_from_data(adata) == "SkeletalMesh" and "face" in str(adata.asset_name).lower():
                    fm = _try_load_typed(str(adata.package_name), skm_cls)
                    if fm is not None:
                        sk_f = fm.get_editor_property("skeleton")
                        if sk_f is not None:
                            found["target_face_skeleton"] = sk_f
                            found["target_face_skeleton_path"] = sk_f.get_path_name().split(".", 1)[0]
                            break
        except Exception:
            pass

    return found


def _apply_skeleton_translation_policy_ue(skeleton_asset: Any) -> int:
    """Applies height-safe translation retargeting modes to every bone on metahuman_base_skel."""
    if not HAS_UNREAL or skeleton_asset is None:
        return 0
    enum_cls = getattr(unreal, "BoneTranslationRetargetingMode", None)
    if enum_cls is None:
        _warn("unreal.BoneTranslationRetargetingMode unavailable in this UE build; skipping bone translation pass.")
        return 0
    mode_map = {
        "Animation": getattr(enum_cls, "ANIMATION", None),
        "AnimationScaled": getattr(enum_cls, "ANIMATION_SCALED", None),
        "Skeleton": getattr(enum_cls, "SKELETON", None),
    }
    if any(v is None for v in mode_map.values()):
        return 0
    if not hasattr(skeleton_asset, "set_bone_translation_retargeting_mode"):
        _warn("USkeleton.set_bone_translation_retargeting_mode not exposed to Python in this UE 5.8 build; verify in Skeleton Editor.")
        return 0

    updated = 0
    try:
        bone_names: list[str] = []
        if hasattr(skeleton_asset, "get_bone_name"):
            ref_skel = skeleton_asset.get_editor_property("bone_tree") if hasattr(skeleton_asset, "get_editor_property") else None
            bone_count = len(ref_skel) if ref_skel is not None else 0
            for bone_idx in range(bone_count):
                bone_names.append(str(skeleton_asset.get_bone_name(bone_idx)))
        if not bone_names:
            _warn("USkeleton bone list not directly enumerable via Python; skipping automated bone translation pass.")
            return 0
        for bone_idx, bone_name in enumerate(bone_names):
            target_mode = mode_map[resolve_bone_translation_mode(bone_name)]
            skeleton_asset.set_bone_translation_retargeting_mode(bone_idx, target_mode, False)
            updated += 1
        _ue_save_asset(skeleton_asset)
    except Exception as exc:
        _warn(f"Could not update skeleton translation retargeting via Editor API ({exc}); apply manually if needed.")
    return updated


def build_ik_rig_ue(rig_name: str, skeletal_mesh_or_path: Any) -> Any:
    """Idempotently creates or loads a UE 5.8 IKRigDefinition and populates all 18 retarget chains."""
    if not HAS_UNREAL:
        return None
    asset_path = f"{IK_RIG_FOLDER}/{rig_name}"
    rig_asset, _created, status = _create_or_load_asset_ue(
        rig_name,
        IK_RIG_FOLDER,
        ("IKRigDefinition",),
        ("IKRigDefinitionFactory", "IKRigAssetFactory"),
    )
    if rig_asset is None:
        _warn(f"Failed to create/load IKRigDefinition at {asset_path} ({status})")
        return None

    ctrl_cls = getattr(unreal, "IKRigController", None)
    if ctrl_cls is None or not hasattr(ctrl_cls, "get_controller"):
        _warn(f"unreal.IKRigController.get_controller unavailable; saved bare IKRigDefinition at {asset_path}")
        _ue_save_asset(rig_asset, asset_path)
        return rig_asset

    controller = ctrl_cls.get_controller(rig_asset)
    if controller is None:
        _warn(f"IKRigController returned None for {asset_path}")
        return rig_asset

    # Resolve USkeletalMesh strictly (never pass USkeleton to set_skeletal_mesh!).
    skm_cls = getattr(unreal, "SkeletalMesh", None)
    mesh_asset = None
    if isinstance(skeletal_mesh_or_path, str) and skeletal_mesh_or_path:
        loaded = _ue_load_asset(skeletal_mesh_or_path)
        if loaded is not None and (skm_cls is None or isinstance(loaded, skm_cls)):
            mesh_asset = loaded
    elif skeletal_mesh_or_path is not None and (skm_cls is None or isinstance(skeletal_mesh_or_path, skm_cls)):
        mesh_asset = skeletal_mesh_or_path

    if mesh_asset is not None and hasattr(controller, "set_skeletal_mesh"):
        try:
            controller.set_skeletal_mesh(mesh_asset)
        except Exception as exc:
            _warn(f"set_skeletal_mesh warning on {rig_name}: {exc}")

    if hasattr(controller, "set_retarget_root"):
        try:
            controller.set_retarget_root(RETARGET_ROOT_BONE)
        except Exception as exc:
            _warn(f"set_retarget_root warning on {rig_name}: {exc}")

    # Ensure Full-Body IK solver is present for leg foot-lock & hand contact goals.
    num_solvers = 0
    if hasattr(controller, "get_num_solvers"):
        try:
            num_solvers = int(controller.get_num_solvers())
        except Exception:
            num_solvers = 0
    if num_solvers == 0 and hasattr(controller, "add_solver"):
        fbik_cls = getattr(unreal, "IKRigFBIKSolver", None) or getattr(unreal, "IKRigFullBodyIKSolver", None)
        if fbik_cls is not None:
            added = False
            for arg in (fbik_cls, fbik_cls.static_class() if hasattr(fbik_cls, "static_class") else None):
                if arg is None:
                    continue
                try:
                    controller.add_solver(arg)
                    added = True
                    break
                except Exception:
                    continue
            if not added:
                _warn(f"Could not attach FBIK solver to {rig_name}; continuing with retarget chains.")

    existing_chains: set[str] = set()
    if hasattr(controller, "get_retarget_chains"):
        try:
            existing_chains = {str(c.chain_name) for c in (controller.get_retarget_chains() or [])}
        except Exception:
            existing_chains = set()

    existing_goals: set[str] = set()
    if hasattr(controller, "get_all_goals"):
        try:
            existing_goals = {str(g.goal_name) for g in (controller.get_all_goals() or [])}
        except Exception:
            existing_goals = set()

    for ch in IK_RIG_CHAINS:
        cname = str(ch["chain_name"])
        goal_name = ch.get("ik_goal")
        goal_bone = ch.get("goal_bone")
        if goal_name and goal_bone:
            try:
                has_goal = str(goal_name) in existing_goals
                if not has_goal and hasattr(controller, "get_goal"):
                    has_goal = controller.get_goal(goal_name) is not None
                if not has_goal and hasattr(controller, "add_new_goal"):
                    controller.add_new_goal(goal_name, goal_bone)
                    existing_goals.add(str(goal_name))
                if hasattr(controller, "get_num_solvers") and int(controller.get_num_solvers()) > 0:
                    if hasattr(controller, "connect_goal_to_solver"):
                        controller.connect_goal_to_solver(goal_name, 0)
            except Exception as exc:
                _warn(f"IK goal setup warning on {rig_name}.{goal_name}: {exc}")

        if cname not in existing_chains and hasattr(controller, "add_retarget_chain"):
            try:
                controller.add_retarget_chain(cname, str(ch["start_bone"]), str(ch["end_bone"]), str(goal_name or ""))
                existing_chains.add(cname)
            except Exception as exc:
                _warn(f"Retarget chain setup warning on {rig_name}.{cname}: {exc}")

    _ue_save_asset(rig_asset, asset_path)
    return rig_asset


def _skeleton_matches_mesh_ue(mesh_obj: Any, target_skel_obj: Any, target_skel_path: str) -> bool:
    """Returns True if `mesh_obj`'s USkeleton matches `target_skel_obj` / `target_skel_path`."""
    if mesh_obj is None:
        return False
    mesh_skel = None
    try:
        if hasattr(mesh_obj, "get_skeleton"):
            mesh_skel = mesh_obj.get_skeleton()
    except Exception:
        mesh_skel = None
    if mesh_skel is None and hasattr(mesh_obj, "get_editor_property"):
        try:
            mesh_skel = mesh_obj.get_editor_property("skeleton")
        except Exception:
            mesh_skel = None
    if mesh_skel is None:
        return False
    if target_skel_obj is not None and mesh_skel == target_skel_obj:
        return True
    try:
        mesh_skel_path = normalize_ue_package_path(mesh_skel.get_path_name())
        if target_skel_path and mesh_skel_path == normalize_ue_package_path(target_skel_path):
            return True
    except Exception:
        pass
    return False


def _resolve_preview_mesh_for_skeleton_ue(
    skel_obj: Any,
    skel_path: str,
    profile: dict[str, Any],
) -> tuple[Any, str]:
    """Finds a real USkeletalMesh bound to `skel_obj` for multi-skeleton IK Rig & batch retargeting."""
    if not HAS_UNREAL:
        return None, ""
    skm_cls = getattr(unreal, "SkeletalMesh", None)

    # 1. Explicit staged preview meshes in the matched skeleton profile (verifying skeleton equality!).
    for cand in profile.get("mesh_candidates", []):
        if not cand:
            continue
        m = _ue_load_asset(cand)
        if m is not None and (skm_cls is None or isinstance(m, skm_cls)):
            if _skeleton_matches_mesh_ue(m, skel_obj, skel_path):
                return m, normalize_ue_package_path(cand)

    # 2. USkeleton's own authored preview mesh (UE 5.x get_preview_mesh).
    if skel_obj is not None and hasattr(skel_obj, "get_preview_mesh"):
        try:
            pm = skel_obj.get_preview_mesh(True)
        except TypeError:
            try:
                pm = skel_obj.get_preview_mesh()
            except Exception:
                pm = None
        except Exception:
            pm = None
        if pm is not None and (skm_cls is None or isinstance(pm, skm_cls)):
            if _skeleton_matches_mesh_ue(pm, skel_obj, skel_path):
                return pm, normalize_ue_package_path(pm.get_path_name())

    # 3. Sibling USkeletalMesh in the same folder as the skeleton (e.g. `.../Meshes/SKM_*`).
    norm_skel = normalize_ue_package_path(skel_path)
    skel_folder = norm_skel.rsplit("/", 1)[0] if "/" in norm_skel else ""
    if skel_folder:
        try:
            reg = unreal.AssetRegistryHelpers.get_asset_registry()
            for adata in reg.get_assets_by_path(skel_folder, recursive=True) or []:
                if _asset_class_name_from_data(adata) != "SkeletalMesh":
                    continue
                pkg = normalize_ue_package_path(str(adata.package_name))
                m = _ue_load_asset(pkg)
                if m is not None and (skm_cls is None or isinstance(m, skm_cls)):
                    if _skeleton_matches_mesh_ue(m, skel_obj, skel_path):
                        return m, pkg
        except Exception:
            pass

    return None, ""


def build_ik_retargeter_ue(
    source_rig: Any,
    target_rig: Any,
    retargeter_name: str = RETARGETER_NAME,
    source_mesh: Any = None,
    target_mesh: Any = None,
) -> Any:
    """Idempotently creates or updates an IKRetargeter (default `RTG_GASP_To_MetaHuman`) linking source -> `IK_MetaHuman_Body`."""
    if not HAS_UNREAL:
        return None
    asset_path = f"{IK_RIG_FOLDER}/{retargeter_name}"
    rtg_asset, _created, status = _create_or_load_asset_ue(
        retargeter_name,
        IK_RIG_FOLDER,
        ("IKRetargeter",),
        ("IKRetargetFactory", "IKRetargeterFactory"),
    )
    if rtg_asset is None:
        _warn(f"Failed to create/load IKRetargeter at {asset_path} ({status})")
        return None

    ctrl_cls = getattr(unreal, "IKRetargeterController", None)
    if ctrl_cls is None or not hasattr(ctrl_cls, "get_controller"):
        _warn(f"IKRetargeterController unavailable; saved bare IKRetargeter at {asset_path}")
        _ue_save_asset(rtg_asset, asset_path)
        return rtg_asset

    controller = ctrl_cls.get_controller(rtg_asset)
    if controller is None:
        return rtg_asset

    sot_enum = getattr(unreal, "RetargetSourceOrTarget", None)
    if sot_enum is not None and hasattr(controller, "set_ik_rig"):
        try:
            if source_rig is not None:
                controller.set_ik_rig(sot_enum.SOURCE, source_rig)
            if target_rig is not None:
                controller.set_ik_rig(sot_enum.TARGET, target_rig)
        except Exception as exc:
            _warn(f"set_ik_rig warning on {retargeter_name}: {exc}")
    if sot_enum is not None and hasattr(controller, "set_preview_mesh"):
        try:
            if source_mesh is not None:
                controller.set_preview_mesh(sot_enum.SOURCE, source_mesh)
            if target_mesh is not None:
                controller.set_preview_mesh(sot_enum.TARGET, target_mesh)
        except Exception as exc:
            _warn(f"set_preview_mesh warning on {retargeter_name}: {exc}")

    # UE 5.6-5.8 op-stack retargeter: ensure default ops exist before chain mapping.
    if hasattr(controller, "add_default_ops"):
        try:
            num_ops = int(controller.get_num_retarget_ops()) if hasattr(controller, "get_num_retarget_ops") else 0
            if num_ops == 0:
                controller.add_default_ops()
        except Exception as exc:
            _warn(f"add_default_ops notice on {retargeter_name}: {exc}")

    am_enum = getattr(unreal, "AutoMapChainType", None)
    if am_enum is not None and hasattr(controller, "auto_map_chains"):
        try:
            controller.auto_map_chains(am_enum.EXACT, True)
        except Exception as exc:
            _warn(f"auto_map_chains warning on {retargeter_name}: {exc}")

    # Enforce Foot-Lock (blend_to_source = 1.0) on LeftLeg / RightLeg chains.
    if hasattr(controller, "get_retarget_chain_settings") and hasattr(controller, "set_retarget_chain_settings"):
        for ch in IK_RIG_CHAINS:
            if ch["solver_mode"] == "IK_FootLock":
                try:
                    chain_settings = controller.get_retarget_chain_settings(ch["chain_name"])
                    if hasattr(chain_settings, "ik") and hasattr(chain_settings.ik, "blend_to_source"):
                        chain_settings.ik.blend_to_source = float(ch["blend_to_source"])
                        controller.set_retarget_chain_settings(ch["chain_name"], chain_settings)
                except Exception:
                    pass

    _ue_save_asset(rtg_asset, asset_path)
    return rtg_asset


def scaffold_control_rig_ue(preview_mesh: Any = None) -> dict[str, Any]:
    """Idempotently creates `CR_SpaceMetaHuman_FBIK` Control Rig Blueprint and registers all 7 Seam B public pins."""
    asset_path = f"{CONTROL_RIG_FOLDER}/{CONTROL_RIG_NAME}"
    result: dict[str, Any] = {
        "asset_path": asset_path,
        "created_or_loaded": False,
        "pins_declared": [p["name"] for p in CONTROL_RIG_PUBLIC_PINS],
        "required_seam_b_pins": list(SEAM_B_REQUIRED_CONTROL_RIG_PINS),
        "pins_registered_ue": [],
        "status": "offline" if not HAS_UNREAL else "pending",
    }
    if not HAS_UNREAL:
        return result

    _ensure_ue_directory(CONTROL_RIG_FOLDER)
    cr_bp = _ue_load_asset(asset_path)
    if cr_bp is None:
        factory_cls = getattr(unreal, "ControlRigBlueprintFactory", None)
        if factory_cls is not None and hasattr(factory_cls, "create_new_control_rig_asset"):
            try:
                cr_bp = factory_cls.create_new_control_rig_asset(asset_path)
            except Exception as exc:
                _warn(f"ControlRigBlueprintFactory.create_new_control_rig_asset notice ({exc}); trying create_asset.")
        if cr_bp is None:
            cr_bp, _created, st = _create_or_load_asset_ue(
                CONTROL_RIG_NAME,
                CONTROL_RIG_FOLDER,
                ("ControlRigBlueprint",),
                ("ControlRigBlueprintFactory",),
            )
            result["status"] = st

    if cr_bp is not None:
        result["created_or_loaded"] = True
        result["status"] = "ready"
        if preview_mesh is not None and hasattr(cr_bp, "set_preview_mesh"):
            try:
                cr_bp.set_preview_mesh(preview_mesh)
            except Exception:
                pass

        existing_vars: set[str] = set()
        if hasattr(cr_bp, "get_member_variables"):
            try:
                existing_vars = {str(v.name) for v in (cr_bp.get_member_variables() or [])}
            except Exception:
                existing_vars = set()

        for pin in CONTROL_RIG_PUBLIC_PINS:
            pname = str(pin["name"])
            if pname in existing_vars:
                result["pins_registered_ue"].append(pname)
                continue
            if not hasattr(cr_bp, "add_member_variable"):
                continue
            cpp_type = str(pin["ue_type"])
            # UE 5.8 URigVMEditorAsset::AddMemberVariable(Name, InCPPType, bIsPublic, bIsReadOnly, InDefaultValue)
            # parses struct types via ExternalVariableFromCPPTypePath(InCPPType), requiring the full
            # "/Script/CoreUObject.Vector" path for FVector (passing bare "FVector" fails check(CPPTypeObject)!).
            rigvm_cpp_type = "/Script/CoreUObject.Vector" if cpp_type == "FVector" else cpp_type
            default_val = ""
            added = False
            for args_try in (
                (pname, rigvm_cpp_type, True, False, default_val),
                (pname, rigvm_cpp_type, True, False),
            ):
                try:
                    cr_bp.add_member_variable(*args_try)
                    added = True
                    break
                except TypeError:
                    continue
                except Exception as exc:
                    _warn(f"Control Rig variable '{pname}' notice on {CONTROL_RIG_NAME}: {exc}")
                    break
            if added:
                result["pins_registered_ue"].append(pname)

        # Persist Seam B pin contract metadata tag on the asset for offline/editor auditing.
        try:
            unreal.EditorAssetLibrary.set_metadata_tag(
                cr_bp, "SpaceGameControlRigPins", ",".join(SEAM_B_REQUIRED_CONTROL_RIG_PINS)
            )
        except Exception:
            pass
        _ue_save_asset(cr_bp, asset_path)
    return result


def scaffold_pose_search_databases_ue(
    manifest: dict[str, Any],
    *,
    target_skeleton: Any = None,
    anim_sequences: list[Any] | None = None,
) -> dict[str, Any]:
    """Idempotently creates the 4 PoseSearchSchema, 11 PoseSearchDatabase, and ChooserTable assets."""
    overlays = manifest.get("locomotion_and_combat_overlays", [])
    schema_paths = sorted({str(ov["pose_search_schema"]) for ov in overlays if ov.get("pose_search_schema")})
    db_paths = sorted({str(ov["pose_search_database"]) for ov in overlays if ov.get("pose_search_database")})
    chooser_paths = sorted(
        {
            CHOOSER_LOCOMOTION_ALIAS_PATH,
            *(str(ov["chooser_table"]) for ov in overlays if ov.get("chooser_table")),
        }
    )
    db_to_schema = {
        str(ov["pose_search_database"]): str(ov["pose_search_schema"])
        for ov in overlays
        if ov.get("pose_search_database") and ov.get("pose_search_schema")
    }

    summary: dict[str, Any] = {
        "schemas_expected": len(schema_paths),
        "databases_expected": len(db_paths),
        "choosers_expected": len(chooser_paths),
        "schemas_created": [],
        "schemas_existing": [],
        "databases_created": [],
        "databases_existing": [],
        "choosers_created": [],
        "choosers_existing": [],
        "databases_populated_count": 0,
        "skipped_missing_plugin": False,
        "chooser_plugin_available": bool(HAS_UNREAL and hasattr(unreal, "ChooserTable")),
    }
    if not HAS_UNREAL:
        return summary

    if not hasattr(unreal, "PoseSearchDatabase"):
        _warn("PoseSearch plugin not enabled yet; skipping PoseSearchDatabase creation.")
        summary["skipped_missing_plugin"] = True
        return summary

    _ensure_ue_directory(POSE_SEARCH_SCHEMA_FOLDER)
    _ensure_ue_directory(POSE_SEARCH_DB_FOLDER)
    _ensure_ue_directory(CHOOSER_FOLDER)

    loaded_schemas: dict[str, Any] = {}
    for sp in schema_paths:
        folder, name = sp.rsplit("/", 1)
        asset, created, _st = _create_or_load_asset_ue(
            name, folder, ("PoseSearchSchema",), ("PoseSearchSchemaFactory",)
        )
        if asset is not None:
            loaded_schemas[sp] = asset
            if target_skeleton is not None:
                try:
                    if asset.get_editor_property("skeleton") is None:
                        asset.set_editor_property("skeleton", target_skeleton)
                        _ue_save_asset(asset, sp)
                except Exception:
                    pass
            if created:
                summary["schemas_created"].append(sp)
            else:
                summary["schemas_existing"].append(sp)

    for dp in db_paths:
        folder, name = dp.rsplit("/", 1)
        asset, created, _st = _create_or_load_asset_ue(
            name, folder, ("PoseSearchDatabase",), ("PoseSearchDatabaseFactory",)
        )
        if asset is not None:
            dirty = False
            schema_obj = loaded_schemas.get(db_to_schema.get(dp, ""))
            if schema_obj is not None:
                try:
                    if asset.get_editor_property("schema") is None:
                        asset.set_editor_property("schema", schema_obj)
                        dirty = True
                except Exception:
                    pass
            # Opportunistically attach discovered/retargeted AnimSequences when UE 5.8 Python API allows.
            if anim_sequences and hasattr(asset, "add_animation"):
                added_any = False
                for seq in anim_sequences[:16]:
                    try:
                        asset.add_animation(seq)
                        added_any = True
                    except Exception:
                        break
                if added_any:
                    summary["databases_populated_count"] += 1
                    dirty = True
            if dirty:
                _ue_save_asset(asset, dp)
            if created:
                summary["databases_created"].append(dp)
            else:
                summary["databases_existing"].append(dp)

    if hasattr(unreal, "ChooserTable"):
        for cp in chooser_paths:
            folder, name = cp.rsplit("/", 1)
            asset, created, _st = _create_or_load_asset_ue(
                name, folder, ("ChooserTable",), ("ChooserTableFactory",)
            )
            if asset is not None:
                if created:
                    summary["choosers_created"].append(cp)
                else:
                    summary["choosers_existing"].append(cp)
    else:
        _warn("Chooser plugin (unreal.ChooserTable) unavailable; skipping UChooserTable scaffold.")

    return summary


def scaffold_anim_blueprints_ue(
    *,
    body_skeleton: Any = None,
    face_skeleton: Any = None,
) -> dict[str, Any]:
    """Idempotently scaffolds `ABP_SpaceMetaHuman_Body` and `ABP_SpaceMetaHuman_Face` without overwriting existing BPs."""
    summary: dict[str, Any] = {
        "body_anim_bp": {"path": BODY_ANIM_BP_PATH, "status": "offline" if not HAS_UNREAL else "skipped"},
        "face_anim_bp": {"path": FACE_ANIM_BP_PATH, "status": "offline" if not HAS_UNREAL else "skipped"},
    }
    if not HAS_UNREAL:
        return summary

    _ensure_ue_directory(BLUEPRINTS_FOLDER)
    abp_factory_cls = getattr(unreal, "AnimBlueprintFactory", None)
    abp_cls = getattr(unreal, "AnimBlueprint", None)
    if abp_factory_cls is None or abp_cls is None:
        _warn("AnimBlueprintFactory unavailable in this UE build; skipping ABP scaffolds.")
        summary["body_anim_bp"]["status"] = "factory_unavailable"
        summary["face_anim_bp"]["status"] = "factory_unavailable"
        return summary

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    body_parent = getattr(unreal, "SpaceAnimInstance", None) or getattr(unreal, "AnimInstance", None)
    face_parent = getattr(unreal, "AnimInstance", None)

    for key, abp_path, skel_obj, parent_cls in (
        ("body_anim_bp", BODY_ANIM_BP_PATH, body_skeleton, body_parent),
        ("face_anim_bp", FACE_ANIM_BP_PATH, face_skeleton, face_parent),
    ):
        if _ue_asset_exists(abp_path):
            summary[key]["status"] = "existing_preserved"
            continue
        if skel_obj is None:
            summary[key]["status"] = "skipped_missing_skeleton"
            _warn(f"Skipping {abp_path} scaffold because target USkeleton is not present yet.")
            continue
        folder, name = abp_path.rsplit("/", 1)
        try:
            factory = abp_factory_cls()
            if hasattr(factory, "set_editor_property"):
                factory.set_editor_property("target_skeleton", skel_obj)
                if parent_cls is not None:
                    try:
                        factory.set_editor_property("parent_class", parent_cls)
                    except Exception:
                        pass
            created = asset_tools.create_asset(name, folder, abp_cls, factory)
            if created is not None:
                _ue_save_asset(created, abp_path)
                summary[key]["status"] = "created"
            else:
                summary[key]["status"] = "create_returned_none"
        except Exception as exc:
            _warn(f"AnimBlueprint scaffold notice for {abp_path}: {exc}")
            summary[key]["status"] = f"skipped_error:{exc}"

    return summary


def _get_anim_sequence_skeleton_ue(anim_seq: Any) -> tuple[Any, str]:
    """Returns `(USkeleton_obj, normalized_package_path)` for an AnimSequence, or `(None, '')`."""
    if anim_seq is None:
        return None, ""
    skel = None
    try:
        if hasattr(anim_seq, "get_skeleton"):
            skel = anim_seq.get_skeleton()
    except Exception:
        skel = None
    if skel is None and hasattr(anim_seq, "get_editor_property"):
        try:
            skel = anim_seq.get_editor_property("skeleton")
        except Exception:
            skel = None
    if skel is None:
        return None, ""
    try:
        return skel, normalize_ue_package_path(skel.get_path_name())
    except Exception:
        return skel, ""


def _relocate_retargeted_asset_ue(loaded_asset: Any, cur_pkg: str, dst_pkg: str) -> Any:
    """Moves a freshly retargeted AnimSequence cleanly into `dst_pkg` under `output_root` with zero redirectors."""
    if not HAS_UNREAL or loaded_asset is None:
        return loaded_asset
    norm_cur = normalize_ue_package_path(cur_pkg)
    norm_dst = normalize_ue_package_path(dst_pkg)
    if not norm_dst or norm_cur == norm_dst:
        _ue_save_asset(loaded_asset, norm_cur)
        return loaded_asset

    eal = getattr(unreal, "EditorAssetLibrary", None)
    if eal is None:
        _ue_save_asset(loaded_asset, norm_cur)
        return loaded_asset

    dst_folder = norm_dst.rsplit("/", 1)[0] if "/" in norm_dst else ""
    if dst_folder:
        _ensure_ue_directory(dst_folder)

    if _ue_asset_exists(norm_dst):
        existing = _ue_load_asset(norm_dst)
        try:
            if hasattr(eal, "delete_asset"):
                eal.delete_asset(norm_cur)
        except Exception:
            pass
        return existing or loaded_asset

    # Save first so duplicate_asset copies the finalized root-motion & curve state cleanly.
    _ue_save_asset(loaded_asset, norm_cur)
    try:
        if hasattr(eal, "duplicate_asset"):
            dup = eal.duplicate_asset(norm_cur, norm_dst)
            if dup is not None:
                _ue_save_asset(dup, norm_dst)
                try:
                    if hasattr(eal, "delete_asset"):
                        eal.delete_asset(norm_cur)
                except Exception:
                    pass
                return dup
    except Exception as exc:
        _warn(f"duplicate_asset relocation warning ({norm_cur} -> {norm_dst}): {exc}")

    try:
        if hasattr(eal, "rename_asset") and eal.rename_asset(norm_cur, norm_dst):
            moved = _ue_load_asset(norm_dst)
            if moved is not None:
                _ue_save_asset(moved, norm_dst)
                return moved
    except Exception as exc:
        _warn(f"rename_asset relocation warning ({norm_cur} -> {norm_dst}): {exc}")

    return loaded_asset


def retarget_gasp_library(
    *,
    manifest_path: Path = MANIFEST_PATH,
    source_root: str = GASP_SCAN_ROOT,
    output_root: str = RETARGETED_OUTPUT_ROOT,
    dry_run: bool = False,
    max_clips: int = 0,
    batch_size: int = DEFAULT_RETARGET_BATCH_SIZE,
) -> dict[str, Any]:
    """Scans `/Game/Animation/GASP/` (falling back to `/Game/Characters/Mannequins/Anims` &
    `/Game/MetaHumans` if Fab GASP/Lyra clips are not yet dropped in), filters strictly to
    `AnimSequence`s, groups clips by their real `USkeleton`, builds matching `IK_*` + `RTG_*_To_MetaHuman`
    pairs (keeping `IK_UEFN_Mannequin` + `RTG_GASP_To_MetaHuman` as primary canonical assets), runs
    idempotent chunked `IKRetargetBatchOperation.duplicate_and_retarget` per skeleton group into
    `/Game/Animation/MetaHuman/Retargeted/`, and scaffolds `CR_SpaceMetaHuman_FBIK`, `11` PoseSearchDatabases,
    `UChooserTable`, and `ABP_SpaceMetaHuman_{Body,Face}`.
    """
    manifest = load_manifest(manifest_path)
    missing_fab_count, missing_fab_sample = count_missing_fab_gasp_dropins(manifest)
    effective_batch_size = max(1, int(batch_size or DEFAULT_RETARGET_BATCH_SIZE))
    effective_max_clips = max(0, int(max_clips or 0))

    report: dict[str, Any] = {
        "mode": "ue5_editor_python" if HAS_UNREAL else "offline_dry_run",
        "source_root": source_root,
        "output_root": output_root,
        "max_retarget_clips": effective_max_clips,
        "batch_size": effective_batch_size,
        "discovered_gasp_clips": 0,
        "discovered_anim_sequences": 0,
        "skipped_non_anim_sequence": {},
        "skipped_missing_skeleton": 0,
        "already_target_skeleton": 0,
        "missing_fab_gasp_dropin_count": missing_fab_count,
        "missing_fab_gasp_sample": missing_fab_sample[:10],
        "fallback_clip_source_used": False,
        "fallback_clip_roots_scanned": list(FALLBACK_CLIP_SCAN_ROOTS),
        "fallback_clips_discovered": 0,
        "retargeted_clips": 0,
        "skipped_existing": 0,
        "retarget_errors": [],
        "preserved_root_motion": True,
        "preserved_curves": list(PRESERVED_ANIM_CURVES),
        "ik_rigs": {},
        "skeleton_groups": {},
        "pose_search": {},
        "control_rig": {},
        "anim_blueprints": {},
    }

    if not HAS_UNREAL:
        # Offline dry-run: inspect filesystem .uasset clips under Content/Animation/GASP, then fallback roots.
        rel_src = source_root[len("/Game/"):] if source_root.startswith("/Game/") else source_root.lstrip("/")
        src_disk = CONTENT_DIR / rel_src
        _scaffold_dirs = {"Databases", "Choosers", "MotionMatching"}
        clips = (
            [
                p
                for p in sorted(src_disk.rglob("*.uasset"))
                if not any(part in _scaffold_dirs for part in p.relative_to(src_disk).parts)
            ]
            if src_disk.is_dir()
            else []
        )
        report["discovered_gasp_clips"] = len(clips)
        if len(clips) == 0:
            fb_total = 0
            for fb_root in FALLBACK_CLIP_SCAN_ROOTS:
                fb_rel = fb_root[len("/Game/"):] if fb_root.startswith("/Game/") else fb_root.lstrip("/")
                fb_disk = CONTENT_DIR / fb_rel
                if fb_disk.is_dir():
                    fb_total += sum(1 for _ in fb_disk.rglob("*.uasset"))
            report["fallback_clip_source_used"] = fb_total > 0
            report["fallback_clips_discovered"] = fb_total
        report["pose_search"] = scaffold_pose_search_databases_ue(manifest)
        report["control_rig"] = scaffold_control_rig_ue()
        report["anim_blueprints"] = scaffold_anim_blueprints_ue()
        return report

    _ensure_ue_directory(output_root)

    # Ensure AssetRegistry indexes freshly rsynced RawClips & staged source skeleton/mesh folders immediately.
    asset_registry = unreal.AssetRegistryHelpers.get_asset_registry()
    if hasattr(asset_registry, "scan_paths_synchronous"):
        try:
            asset_registry.scan_paths_synchronous(
                [
                    source_root,
                    output_root,
                    "/Game/Characters/UEFN_Mannequin",
                    "/Game/Characters/UE5_Mannequins",
                    "/Game/Characters/Heroes/Mannequin",
                    "/Game/Characters/Mannequins",
                    "/Game/MetaHumans",
                ],
                True,
            )
        except Exception as exc:
            _warn(f"AssetRegistry scan_paths_synchronous notice: {exc}")

    char_assets = _discover_character_assets_ue(manifest)
    report["resolved_character_assets"] = {
        "source_mesh_path": char_assets["source_mesh_path"],
        "target_body_mesh_path": char_assets["target_body_mesh_path"],
        "target_body_skeleton_path": char_assets["target_body_skeleton_path"],
        "target_face_skeleton_path": char_assets["target_face_skeleton_path"],
    }

    # 1. Ensure height-safe translation retargeting on target body skeleton.
    if char_assets["target_body_skeleton"] is not None:
        report["skeleton_bones_configured"] = _apply_skeleton_translation_policy_ue(
            char_assets["target_body_skeleton"]
        )

    # 2. Always build/load primary canonical IK Rigs (`IK_UEFN_Mannequin` -> `IK_MetaHuman_Body`) & `RTG_GASP_To_MetaHuman`.
    src_rig_primary = build_ik_rig_ue(SOURCE_IK_RIG_NAME, char_assets["source_mesh"])
    tgt_rig = build_ik_rig_ue(TARGET_IK_RIG_NAME, char_assets["target_body_mesh"])
    rtg_primary = build_ik_retargeter_ue(
        src_rig_primary,
        tgt_rig,
        retargeter_name=RETARGETER_NAME,
        source_mesh=char_assets["source_mesh"],
        target_mesh=char_assets["target_body_mesh"],
    )
    report["ik_rigs"] = {
        "source_rig_ready": src_rig_primary is not None,
        "target_rig_ready": tgt_rig is not None,
        "retargeter_ready": rtg_primary is not None,
        "built_source_rigs": {SOURCE_IK_RIG_NAME: src_rig_primary is not None},
        "built_retargeters": {RETARGETER_NAME: rtg_primary is not None},
    }

    # 3. Scan /Game/Animation/GASP/ strictly for `AnimSequence`s and group by real `asset.get_skeleton()` path!
    raw_assets = asset_registry.get_assets_by_path(source_root, recursive=True) or []
    anim_seq_cls = getattr(unreal, "AnimSequence", None)
    norm_output_root = normalize_ue_package_path(output_root)
    target_skel_path = normalize_ue_package_path(char_assets["target_body_skeleton_path"])

    grouped_clips: dict[str, list[dict[str, Any]]] = {}
    skel_obj_by_path: dict[str, Any] = {}
    discovered_sequences: list[Any] = []
    skipped_non_seq: dict[str, int] = {}

    def _collect_clips(asset_list: list[Any], *, is_fallback: bool) -> None:
        for adata in asset_list:
            cls_name = _asset_class_name_from_data(adata)
            if cls_name != "AnimSequence":
                if not is_fallback:
                    skipped_non_seq[cls_name or "Unknown"] = skipped_non_seq.get(cls_name or "Unknown", 0) + 1
                continue

            src_pkg = normalize_ue_package_path(str(adata.package_name))
            asset_name = str(adata.asset_name)
            # Never re-retarget outputs or MH_-prefixed duplicates.
            if src_pkg.startswith(norm_output_root + "/") or asset_name.startswith("MH_"):
                continue

            if is_fallback:
                report["fallback_clips_discovered"] += 1
            else:
                report["discovered_gasp_clips"] += 1

            dst_pkg = compute_retargeted_output_path(
                src_pkg,
                asset_name,
                source_root=source_root,
                output_root=output_root,
                prefix="MH_",
            )
            flat_dst_pkg = f"{norm_output_root}/MH_{asset_name}"
            existing_pkg = dst_pkg if _ue_asset_exists(dst_pkg) else (flat_dst_pkg if _ue_asset_exists(flat_dst_pkg) else "")
            if existing_pkg:
                report["skipped_existing"] += 1
                report["discovered_anim_sequences"] += 1
                existing_seq = _ue_load_asset(existing_pkg)
                if existing_seq is not None and (anim_seq_cls is None or isinstance(existing_seq, anim_seq_cls)):
                    discovered_sequences.append(existing_seq)
                continue

            if asset_name.lower().startswith(("weap_", "wep_", "wpn_", "gun_", "rifle_mesh_", "pistol_mesh_")):
                skipped_non_seq["NonHumanoidWeaponAnim"] = skipped_non_seq.get("NonHumanoidWeaponAnim", 0) + 1
                continue

            try:
                loaded_seq = adata.get_asset() if hasattr(adata, "get_asset") else _ue_load_asset(src_pkg)
            except Exception as load_exc:
                skipped_non_seq["LoadErrorOrMissingSkeleton"] = skipped_non_seq.get("LoadErrorOrMissingSkeleton", 0) + 1
                report["skipped_missing_skeleton"] += 1
                if len(report.get("retarget_errors", [])) < 25:
                    report.setdefault("retarget_errors", []).append(
                        f"skip_load:{src_pkg}:{type(load_exc).__name__}"
                    )
                continue
            if loaded_seq is None or (anim_seq_cls is not None and not isinstance(loaded_seq, anim_seq_cls)):
                skipped_non_seq["LoadOrTypeMismatch"] = skipped_non_seq.get("LoadOrTypeMismatch", 0) + 1
                continue

            skel_obj, skel_path = _get_anim_sequence_skeleton_ue(loaded_seq)
            if not skel_path:
                report["skipped_missing_skeleton"] += 1
                continue

            report["discovered_anim_sequences"] += 1
            if target_skel_path and skel_path == target_skel_path:
                report["already_target_skeleton"] += 1
                discovered_sequences.append(loaded_seq)
                continue

            src_root_motion = False
            try:
                src_root_motion = bool(loaded_seq.get_editor_property("enable_root_motion"))
            except Exception:
                src_root_motion = False

            skel_obj_by_path[skel_path] = skel_obj
            grouped_clips.setdefault(skel_path, []).append(
                {
                    "asset_data": adata,
                    "src_pkg": src_pkg,
                    "src_folder": src_pkg.rsplit("/", 1)[0] if "/" in src_pkg else "",
                    "asset_name": asset_name,
                    "expected_out_name": f"MH_{asset_name}",
                    "dst_pkg": dst_pkg,
                    "enable_root_motion": src_root_motion,
                }
            )

    _collect_clips(list(raw_assets), is_fallback=False)
    report["skipped_non_anim_sequence"] = skipped_non_seq

    if report["discovered_gasp_clips"] == 0:
        _log(
            f"[GASP Drop-In Status] 0 AnimSequence clips found in {source_root} "
            f"({missing_fab_count} expected Epic Fab GASP clips still pending drop-in); "
            f"scanning fallback roots {', '.join(FALLBACK_CLIP_SCAN_ROOTS)}."
        )
        for fb_root in FALLBACK_CLIP_SCAN_ROOTS:
            try:
                fb_assets = asset_registry.get_assets_by_path(fb_root, recursive=True) or []
            except Exception:
                fb_assets = []
            _collect_clips(list(fb_assets), is_fallback=True)
        if report["fallback_clips_discovered"] > 0:
            report["fallback_clip_source_used"] = True

    # 4. Run chunked multi-skeleton offline retargeting via UE 5.8 IKRetargetBatchOperation.
    #    - Default `max_clips == 0` processes ALL discovered GASP/Lyra clips (fallback-only stays capped at 32).
    effective_cap = effective_max_clips
    if effective_cap <= 0 and report["fallback_clip_source_used"]:
        effective_cap = 32

    planned_groups, total_selected = plan_skeleton_retarget_batches(
        grouped_clips,
        max_clips=effective_cap,
        batch_size=effective_batch_size,
    )
    _log(
        f"[Multi-Skeleton Plan] anim_sequences_to_retarget={total_selected} across "
        f"{len(planned_groups)} skeleton group(s) (skipped_existing={report['skipped_existing']}, "
        f"non_anim_seq={sum(skipped_non_seq.values())}, batch_size={effective_batch_size})"
    )

    batch_cls = getattr(unreal, "IKRetargetBatchOperation", None)
    can_run_batch = (
        not dry_run
        and tgt_rig is not None
        and batch_cls is not None
        and hasattr(batch_cls, "duplicate_and_retarget")
        and char_assets["target_body_mesh"] is not None
    )

    def _call_duplicate_and_retarget(
        chunk_entries: list[dict[str, Any]],
        src_mesh_obj: Any,
        group_rtg_obj: Any,
        target_dir: str,
    ) -> list[Any]:
        """Calls UE 5.8 12-arg `DuplicateAndRetarget(..., TargetPath, bUseSourcePath, bIncludeReferenced, bOverwrite)`
        with clean fallback to legacy 10-arg signatures used by mocks/older UE versions."""
        asset_datas = [e["asset_data"] for e in chunk_entries]
        try:
            # UE 5.8.4 exact C++ signature (IKRetargetBatchOperation.h:206):
            # (Assets, SourceMesh, TargetMesh, Retargeter, Search, Replace, Prefix, Suffix,
            #  TargetPath, bUseSourcePath, bIncludeReferencedAssets, bOverwriteExistingFiles)
            return list(
                batch_cls.duplicate_and_retarget(
                    asset_datas,
                    src_mesh_obj,
                    char_assets["target_body_mesh"],
                    group_rtg_obj,
                    "",
                    "",
                    "MH_",
                    "",
                    target_dir,
                    False,
                    False,
                    True,
                )
                or []
            )
        except TypeError:
            return list(
                batch_cls.duplicate_and_retarget(
                    asset_datas,
                    src_mesh_obj,
                    char_assets["target_body_mesh"],
                    group_rtg_obj,
                    "",
                    "",
                    "MH_",
                    "",
                    False,
                    False,
                )
                or []
            )

    def _run_chunk_with_isolation(
        chunk_entries: list[dict[str, Any]],
        src_mesh_obj: Any,
        group_rtg_obj: Any,
        target_dir: str = "",
    ) -> list[Any]:
        """Runs `duplicate_and_retarget` on `chunk_entries`, bisecting on errors so 1 bad clip never aborts the batch."""
        if not chunk_entries:
            return []
        # If chunk spans multiple destination sub-buckets, split cleanly by destination folder
        # so UE 5.8 writes each clip directly into its final `/Game/Animation/MetaHuman/Retargeted/<bucket>/`!
        if not target_dir:
            by_dst_dir: dict[str, list[dict[str, Any]]] = {}
            for entry in chunk_entries:
                d_dir = entry["dst_pkg"].rsplit("/", 1)[0] if "/" in entry["dst_pkg"] else norm_output_root
                by_dst_dir.setdefault(d_dir, []).append(entry)
            if len(by_dst_dir) > 1:
                combined: list[Any] = []
                for d_dir, sub_entries in by_dst_dir.items():
                    combined.extend(_run_chunk_with_isolation(sub_entries, src_mesh_obj, group_rtg_obj, d_dir))
                return combined
            target_dir = next(iter(by_dst_dir.keys()), norm_output_root)

        try:
            return _call_duplicate_and_retarget(chunk_entries, src_mesh_obj, group_rtg_obj, target_dir)
        except Exception as exc:
            if len(chunk_entries) == 1:
                bad_pkg = chunk_entries[0]["src_pkg"]
                _warn(f"Retarget failed for single clip {bad_pkg}: {exc}")
                report["retarget_errors"].append({"clip": bad_pkg, "error": str(exc)})
                return []
            mid = len(chunk_entries) // 2
            _warn(f"Retarget chunk ({len(chunk_entries)} clips) threw '{exc}'; isolating sub-batches ({mid} + {len(chunk_entries) - mid}).")
            return _run_chunk_with_isolation(chunk_entries[:mid], src_mesh_obj, group_rtg_obj, target_dir) + _run_chunk_with_isolation(
                chunk_entries[mid:], src_mesh_obj, group_rtg_obj, target_dir
            )

    for grp in planned_groups:
        skel_path = grp["skeleton_path"]
        prof = grp["profile"]
        skel_obj = skel_obj_by_path.get(skel_path)
        group_mesh, group_mesh_path = _resolve_preview_mesh_for_skeleton_ue(skel_obj, skel_path, prof)
        if group_mesh is None and _skeleton_matches_mesh_ue(char_assets["source_mesh"], skel_obj, skel_path):
            group_mesh = char_assets["source_mesh"]
            group_mesh_path = char_assets["source_mesh_path"]

        ik_name = prof["ik_rig_name"]
        rtg_name = prof["retargeter_name"]
        group_summary: dict[str, Any] = {
            "profile_key": prof["key"],
            "skeleton_path": skel_path,
            "preview_mesh_path": group_mesh_path,
            "ik_rig_name": ik_name,
            "retargeter_name": rtg_name,
            "clips_queued": grp["total_clips"],
            "batches": len(grp["chunks"]),
            "retargeted": 0,
            "status": "dry_run" if dry_run else "pending",
        }

        if group_mesh is None:
            _warn(f"Skipping skeleton group '{skel_path}' ({grp['total_clips']} clips): no matching preview USkeletalMesh found.")
            group_summary["status"] = "skipped_missing_preview_mesh"
            report["skeleton_groups"][skel_path] = group_summary
            continue

        if ik_name == SOURCE_IK_RIG_NAME and src_rig_primary is not None and _skeleton_matches_mesh_ue(char_assets["source_mesh"], skel_obj, skel_path):
            group_src_rig = src_rig_primary
        else:
            group_src_rig = build_ik_rig_ue(ik_name, group_mesh)

        if rtg_name == RETARGETER_NAME and group_src_rig is src_rig_primary and rtg_primary is not None:
            group_rtg = rtg_primary
        else:
            group_rtg = build_ik_retargeter_ue(
                group_src_rig,
                tgt_rig,
                retargeter_name=rtg_name,
                source_mesh=group_mesh,
                target_mesh=char_assets["target_body_mesh"],
            )

        report["ik_rigs"]["built_source_rigs"][ik_name] = group_src_rig is not None
        report["ik_rigs"]["built_retargeters"][rtg_name] = group_rtg is not None

        if not can_run_batch or group_rtg is None:
            group_summary["status"] = "dry_run" if dry_run else "skipped_retargeter_unavailable"
            report["skeleton_groups"][skel_path] = group_summary
            continue

        total_batches = len(grp["chunks"])
        for b_idx, chunk in enumerate(grp["chunks"], 1):
            _log(
                f"[Retarget Batch {b_idx}/{total_batches}] profile={prof['key']} "
                f"rtg={rtg_name} mesh={group_mesh_path.rsplit('/', 1)[-1]} clips={len(chunk)}"
            )
            meta_by_folder_name = {(e["src_folder"], e["expected_out_name"]): e for e in chunk}
            meta_by_name = {e["expected_out_name"]: e for e in chunk}
            created_list = _run_chunk_with_isolation(chunk, group_mesh, group_rtg)

            for new_adata in created_list:
                loaded = new_adata.get_asset() if hasattr(new_adata, "get_asset") else None
                cur_pkg = normalize_ue_package_path(str(getattr(new_adata, "package_name", "")))
                cur_name = str(getattr(new_adata, "asset_name", ""))
                if not cur_pkg and loaded is not None and hasattr(loaded, "get_path_name"):
                    cur_pkg = normalize_ue_package_path(loaded.get_path_name())
                if not cur_name and cur_pkg:
                    cur_name = cur_pkg.rsplit("/", 1)[-1]
                cur_folder = cur_pkg.rsplit("/", 1)[0] if "/" in cur_pkg else ""

                entry = meta_by_folder_name.get((cur_folder, cur_name)) or meta_by_name.get(cur_name)
                if entry is not None:
                    dst_pkg = entry["dst_pkg"]
                    want_root_motion = bool(entry["enable_root_motion"])
                else:
                    dst_pkg = compute_retargeted_output_path(
                        cur_pkg,
                        cur_name,
                        source_root=source_root,
                        output_root=output_root,
                        prefix="MH_",
                    )
                    want_root_motion = False

                if loaded is not None and (anim_seq_cls is None or isinstance(loaded, anim_seq_cls)):
                    try:
                        loaded.set_editor_property("enable_root_motion", want_root_motion)
                        if want_root_motion:
                            loaded.set_editor_property("force_root_lock", False)
                    except Exception:
                        pass
                    final_asset = _relocate_retargeted_asset_ue(loaded, cur_pkg, dst_pkg)
                    if final_asset is not None:
                        discovered_sequences.append(final_asset)
                group_summary["retargeted"] += 1
                report["retargeted_clips"] += 1

        group_summary["status"] = "completed"
        report["skeleton_groups"][skel_path] = group_summary

    # 5. Scaffold PoseSearchSchemas (4), PoseSearchDatabases (11), ChooserTables, Control Rig, and AnimBPs.
    report["pose_search"] = scaffold_pose_search_databases_ue(
        manifest,
        target_skeleton=char_assets["target_body_skeleton"],
        anim_sequences=discovered_sequences,
    )
    report["control_rig"] = scaffold_control_rig_ue(preview_mesh=char_assets["target_body_mesh"])
    report["anim_blueprints"] = scaffold_anim_blueprints_ue(
        body_skeleton=char_assets["target_body_skeleton"],
        face_skeleton=char_assets["target_face_skeleton"],
    )
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Phase B UE 5.8 MetaHuman IK Rig, GASP Retargeter & Planet-Up Control Rig Builder."
    )
    parser.add_argument(
        "--offline-validate",
        action="store_true",
        help="Validate all IK Rig chains, bone names, translation policy, Control Rig pins, and manifest alignment offline (env: SPACEGAME_OFFLINE_VALIDATE=1).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run pipeline discovery and validation without writing retargeted clips (env: SPACEGAME_DRY_RUN=1).",
    )
    parser.add_argument(
        "--max-clips",
        type=int,
        default=None,
        help="Optional cap on total AnimSequence clips to retarget (0 = unlimited; env: SPACEGAME_MAX_RETARGET_CLIPS).",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=None,
        help=f"Clips per duplicate_and_retarget batch (default: {DEFAULT_RETARGET_BATCH_SIZE}; env: SPACEGAME_RETARGET_BATCH_SIZE).",
    )
    parser.add_argument(
        "--json-out",
        "--out",
        dest="json_out",
        type=Path,
        default=None,
        help="Optional path to write structured JSON validation/build report (env: SPACEGAME_JSON_OUT).",
    )
    args, _unknown = parser.parse_known_args(argv)

    offline_validate = bool(args.offline_validate or _env_bool("SPACEGAME_OFFLINE_VALIDATE", False))
    dry_run = bool(args.dry_run or _env_bool("SPACEGAME_DRY_RUN", False))
    env_json_out = os.environ.get("SPACEGAME_JSON_OUT", "").strip()
    source_root = os.environ.get("SPACEGAME_GASP_SOURCE_ROOT", "").strip() or GASP_SCAN_ROOT
    output_root = os.environ.get("SPACEGAME_RETARGET_OUTPUT_ROOT", "").strip() or RETARGETED_OUTPUT_ROOT
    max_clips = args.max_clips if args.max_clips is not None else _env_int("SPACEGAME_MAX_RETARGET_CLIPS", 0)
    batch_size = (
        args.batch_size
        if args.batch_size is not None
        else _env_int("SPACEGAME_RETARGET_BATCH_SIZE", DEFAULT_RETARGET_BATCH_SIZE)
    )

    validation = validate_pipeline_spec(MANIFEST_PATH)
    _log("=== SpaceGame Phase B MetaHuman IK Rig, Retargeter & Control Rig Pipeline ===")
    _log(
        f"[Spec Validation] {'PASS' if validation['passed'] else 'FAIL'} | "
        f"chains={validation['chain_count']} (goals={validation['ik_goal_count']}) | "
        f"bones={validation['canonical_bone_count']} | "
        f"CR pins={validation['control_rig_pin_count']} | "
        f"manifest: {validation['manifest_alignment']['slot_kind_recipes']} recipes, "
        f"{validation['manifest_alignment']['overlays']} overlays, "
        f"{validation['manifest_alignment']['moods']} moods"
    )
    if validation["errors"]:
        for err in validation["errors"]:
            _warn(f"  ERROR: {err}")

    output_doc: dict[str, Any] = {"validation": validation}
    if not offline_validate:
        retarget_report = retarget_gasp_library(
            source_root=source_root,
            output_root=output_root,
            dry_run=dry_run,
            max_clips=max_clips,
            batch_size=batch_size,
        )
        output_doc["retarget"] = retarget_report
        _log(
            f"[Retarget ({retarget_report['mode']})] discovered_gasp={retarget_report['discovered_gasp_clips']} "
            f"anim_seqs={retarget_report['discovered_anim_sequences']} "
            f"groups={len(retarget_report['skeleton_groups'])} "
            f"missing_fab_dropins={retarget_report['missing_fab_gasp_dropin_count']} "
            f"fallback_clips={retarget_report['fallback_clips_discovered']} "
            f"retargeted={retarget_report['retargeted_clips']} skipped={retarget_report['skipped_existing']} "
            f"errors={len(retarget_report['retarget_errors'])} "
            f"PoseSearchDBs={retarget_report['pose_search'].get('databases_expected', 0)} "
            f"Choosers={retarget_report['pose_search'].get('choosers_expected', 0)}"
        )

    out_path = args.json_out or (Path(env_json_out) if env_json_out else None)
    if out_path is None and HAS_UNREAL:
        out_path = DEFAULT_REPORT_PATH
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(output_doc, indent=2) + "\n", encoding="utf-8")
        _log(f"[Report] Wrote report to {out_path}")

    if not validation["passed"]:
        return 1
    _log("[script] done")
    return 0


if __name__ == "__main__":
    _rc = main()
    if not HAS_UNREAL:
        sys.exit(_rc)
